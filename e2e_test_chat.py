from __future__ import annotations

import sys
from pathlib import Path

from openai import OpenAI
from dotenv import load_dotenv

from assignment_mapper import map_cv_to_assignment
from chat_workflow import generate_initial_draft, apply_new_recruiter_comments_and_regenerate
from context_builder import ChatBrief
from session_manager import create_session
from template_engine import get_registry
from templates.world_bank import WorldBankTemplate

from cv_parser import parse_cv


def assert_no_brackets_in_docx(docx_path: Path) -> None:
    from docx import Document

    doc = Document(str(docx_path))
    for p in doc.paragraphs:
        t = p.text.strip()
        if "[" in t and "]" in t:
            raise AssertionError(f"Found instruction-like bracket text in {docx_path}: {t}")

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    t = p.text.strip()
                    if "[" in t and "]" in t:
                        raise AssertionError(
                            f"Found instruction-like bracket text in {docx_path}: {t}"
                        )


def main() -> None:
    load_dotenv()
    reg = get_registry()
    template = reg.get("world_bank")
    if template is None:
        raise SystemExit("world_bank template not registered")

    client = OpenAI()

    # Scenario A2: missing ToR/JD -> best-fit mapping still produces output.
    cv_path = Path("sample-testing-cv/solar_engineer_cv.docx")
    brief = ChatBrief.from_inputs(
        target_format="world_bank",
        terms_of_reference=None,
        job_description=None,
        page_limit=None,
        recruiter_comments=None,
    )
    session = create_session(source_cv_path=cv_path, brief=brief, root_dir=Path("runs_e2e"))

    result = generate_initial_draft(client=client, session=session, template=template)
    out1 = result["output_path"]
    out1_path = Path(out1)
    if not out1_path.exists():
        raise AssertionError(f"Output not created: {out1_path}")
    assert_no_brackets_in_docx(out1_path)

    # Scenario B + C: with ToR/JD + recruiter comments + page_limit condensation.
    brief2 = ChatBrief.from_inputs(
        target_format="world_bank",
        terms_of_reference="Deliver renewable energy feasibility support.\nSelect activities aligned to flood and drought resilience in energy/water interfaces.",
        job_description="Consultant will support analysis and design of renewable energy systems with emphasis on climate resilience.",
        page_limit=4,
        recruiter_comments="Emphasize flood management relevance and remove less relevant projects. Keep tasks concise.",
    )
    session2 = create_session(
        source_cv_path=cv_path,
        brief=brief2,
        root_dir=Path("runs_e2e"),
    )

    result2 = generate_initial_draft(client=client, session=session2, template=template)
    out2 = Path(result2["output_path"])
    if not out2.exists():
        raise AssertionError(f"Output not created: {out2}")
    assert_no_brackets_in_docx(out2)

    # Multi-turn: add another recruiter comment and regenerate.
    result3 = apply_new_recruiter_comments_and_regenerate(
        client=client,
        session=session2,
        new_comments="Adjust language section: write Arabic as 'Fair' for speaking and 'Good' for reading.",
        template=template,
    )
    out3 = Path(result3["output_path"])
    if not out3.exists():
        raise AssertionError(f"Output not created: {out3}")
    assert_no_brackets_in_docx(out3)

    print("E2E chat tests: PASS")


if __name__ == "__main__":
    main()

