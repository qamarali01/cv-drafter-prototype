#!/usr/bin/env python3
"""CV Format Drafter – convert any CV (.docx) into a donor-specific format.

Usage:
    python main.py <input.docx> --format world_bank [--output output.docx]
    python main.py --list-formats
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from cv_parser import parse_cv
from template_engine import get_registry
from validators import validate, ValidationError

from chat_workflow import generate_initial_draft, apply_new_recruiter_comments_and_regenerate
from context_builder import ChatBrief
from session_manager import create_session


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Convert a standard CV (.docx) into a donor-specific format.",
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Path to the input CV (.docx)",
    )
    parser.add_argument(
        "--format", "-f",
        dest="format_name",
        default="world_bank",
        help="Target format (default: world_bank). Use --list-formats to see options.",
    )
    parser.add_argument(
        "--output", "-o",
        dest="output",
        default=None,
        help="Output .docx path (default: <input_name>_<format>.docx)",
    )
    parser.add_argument(
        "--list-formats",
        action="store_true",
        help="List all available output formats and exit.",
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="Run interactive recruiter-expert chat workflow (multi-turn).",
    )
    parser.add_argument(
        "--page-limit",
        type=int,
        default=None,
        help="Optional deterministic page limit (e.g., 4 for GIZ). Used in chat mode.",
    )
    return parser


def _read_multiline_ended_by(end_token: str = "END") -> str:
    print(f"(Enter/paste text. Type `{end_token}` on a single line to finish.)")
    lines: list[str] = []
    while True:
        line = input()
        if line.strip() == end_token:
            break
        lines.append(line)
    return "\n".join(lines).strip()


def _chat_mode(reg, format_name: str | None, input_path: str | None, page_limit: int | None) -> None:
    if format_name is None:
        format_name = "world_bank"

    if input_path is None:
        input_path = input("Path to source CV (.docx): ").strip()

    if not input_path:
        raise SystemExit("No input CV path provided.")

    if not Path(input_path).exists():
        raise SystemExit(f"Input CV file not found: {input_path}")

    tor_text = input("Terms of Reference (optional). Press Enter for none. Type 'M' to paste multiline: ").strip()
    if tor_text.lower() == "m":
        terms_of_reference = _read_multiline_ended_by("END")
    elif tor_text == "":
        terms_of_reference = ""
    else:
        terms_of_reference = tor_text

    jd_text = input("Job description (optional). Press Enter for none. Type 'M' to paste multiline: ").strip()
    if jd_text.lower() == "m":
        job_description = _read_multiline_ended_by("END")
    elif jd_text == "":
        job_description = ""
    else:
        job_description = jd_text

    comments_text = input("Recruiter comments (optional). Press Enter for none: ").strip()

    brief = ChatBrief.from_inputs(
        target_format=format_name,
        terms_of_reference=terms_of_reference or None,
        job_description=job_description or None,
        page_limit=page_limit,
        recruiter_comments=comments_text or None,
    )

    session = create_session(
        source_cv_path=input_path,
        brief=brief,
        root_dir=Path("runs"),
    )

    template = reg.get(format_name)
    if template is None:
        available = ", ".join(n for n, _ in reg.list_formats())
        raise SystemExit(f"Unknown format '{format_name}'. Available: {available}")

    client = OpenAI()
    print("\n=== Generating initial draft ===")
    result = generate_initial_draft(
        client=client,
        session=session,
        template=template,
    )

    print(f"Draft written to: {result['output_path']}")
    if result.get("revision_summary"):
        print("\nRecruiter revision summary:\n" + result["revision_summary"])
    if result.get("condensation_summary"):
        print("\nCondensation summary:\n" + result["condensation_summary"])

    # Multi-turn: keep applying additional recruiter comments
    while True:
        new_comments = input("\nAdd more recruiter comments? (press Enter to finish): ").strip()
        if not new_comments:
            break
        print("\n=== Applying new comments and regenerating ===")
        result = apply_new_recruiter_comments_and_regenerate(
            client=client,
            session=session,
            new_comments=new_comments,
            template=template,
        )
        print(f"Revised draft written to: {result['output_path']}")
        if result.get("revision_summary"):
            print("\nRevision summary:\n" + result["revision_summary"])
        if result.get("condensation_summary"):
            print("\nCondensation summary:\n" + result["condensation_summary"])

    print(f"\nSession artifacts saved in: {session.session_dir}")


def main() -> None:
    load_dotenv()
    args = _build_parser().parse_args()
    reg = get_registry()

    if args.list_formats:
        formats = reg.list_formats()
        print("Available formats:")
        for name, desc in formats:
            print(f"  {name:20s}  {desc}")
        return

    if args.chat:
        _chat_mode(
            reg=reg,
            format_name=args.format_name,
            input_path=args.input,
            page_limit=args.page_limit,
        )
        return

    if not args.input:
        print("Error: input CV path is required (unless using --list-formats).", file=sys.stderr)
        sys.exit(1)

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Error: file not found – {input_path}", file=sys.stderr)
        sys.exit(1)

    template = reg.get(args.format_name)
    if template is None:
        available = ", ".join(n for n, _ in reg.list_formats())
        print(f"Error: unknown format '{args.format_name}'. Available: {available}", file=sys.stderr)
        sys.exit(1)

    output_path = Path(args.output) if args.output else input_path.with_name(
        f"{input_path.stem}_{args.format_name}.docx"
    )

    print(f"[1/4] Reading input CV: {input_path}")
    client = OpenAI()

    print("[2/4] Parsing CV with OpenAI (hybrid extraction + structured output)...")
    cv_data = parse_cv(input_path, client)

    print(f"[3/4] Validating mandatory fields for '{args.format_name}' format...")
    try:
        validate(cv_data, template)
        print("      Validation passed.")
    except ValidationError as exc:
        print(f"      WARNING: {exc}", file=sys.stderr)
        print("      Proceeding with generation (some fields may be empty).", file=sys.stderr)

    print(f"[4/4] Generating {args.format_name} formatted CV → {output_path}")
    template.generate(cv_data, output_path)
    print(f"Done! Output saved to: {output_path}")


if __name__ == "__main__":
    main()