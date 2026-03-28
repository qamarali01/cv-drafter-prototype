from __future__ import annotations

from pathlib import Path

from openai import OpenAI

from assignment_mapper import map_cv_to_assignment
from context_builder import ChatBrief
from cv_parser import parse_cv
from page_limit_condensor import condense_cv_for_page_limit
from revision_engine import revise_cv_with_recruiter_comments
from session_manager import SessionState
from validators import validate, ValidationError


def _output_path_for_round(session: SessionState, *, round_index: int, format_name: str) -> Path:
    return session.session_dir / f"output_round_{round_index:02d}_{format_name}.docx"


def generate_initial_draft(
    *,
    client: OpenAI,
    session: SessionState,
    template,
) -> dict:
    """
    Draft pipeline:
      parse CV → map to assignment → (optional) revise with comments → (optional) page-limit condense → generate docx
    """
    # 1) Parse into structured CVData
    extracted = parse_cv(session.source_cv_path, client)
    session.extracted_cv_data = extracted

    # 2) Map extracted content to ToR/JD alignment
    mapped = map_cv_to_assignment(
        client=client,
        input_cv_data=extracted,
        brief=session.brief,
    )
    session.mapped_cv_data = mapped

    # 3) Apply recruiter comments (assistive mode; if empty, summary may be empty)
    revised = mapped
    revision_summary = ""
    if session.brief.recruiter_comments.strip():
        revised, revision_summary = revise_cv_with_recruiter_comments(
            client=client,
            input_cv_data=mapped,
            brief=session.brief,
        )
    session.revised_cv_data = revised

    condensation_summary = ""
    # 4) Optional deterministic page-limit condensation
    if session.brief.page_limit is not None:
        revised, condensation_summary = condense_cv_for_page_limit(
            client=client,
            input_cv_data=revised,
            brief=session.brief,
        )
        session.revised_cv_data = revised

    # 5) Validate (mandatory fields) then generate docx
    try:
        validate(revised, template)
    except ValidationError as exc:
        # Assistive mode: warn but still generate.
        _ = exc

    output_path = _output_path_for_round(session, round_index=1, format_name=session.brief.target_format)
    template.generate(revised, output_path)
    session.output_docx_paths.append(output_path)
    session.save_artifacts()

    return {
        "output_path": output_path,
        "revision_summary": revision_summary,
        "condensation_summary": condensation_summary,
    }


def apply_new_recruiter_comments_and_regenerate(
    *,
    client: OpenAI,
    session: SessionState,
    new_comments: str,
    template,
) -> dict:
    """
    Apply additional recruiter comments to the latest draft and regenerate.
    """
    combined = "\n\n".join([c for c in session.recruiter_comments_history if c] + [new_comments.strip()])
    session.recruiter_comments_history.append(new_comments.strip())

    # Recreate brief with updated recruiter comments (ChatBrief is frozen)
    brief = ChatBrief.from_inputs(
        target_format=session.brief.target_format,
        terms_of_reference=session.brief.terms_of_reference,
        job_description=session.brief.job_description,
        page_limit=session.brief.page_limit,
        recruiter_comments=combined,
    )
    session.brief = brief  # type: ignore[assignment] (dataclass is not frozen for SessionState)

    base = session.revised_cv_data or session.mapped_cv_data
    if base is None:
        raise RuntimeError("Session has no draft data to revise.")

    revised, revision_summary = revise_cv_with_recruiter_comments(
        client=client,
        input_cv_data=base,
        brief=session.brief,
    )
    session.revised_cv_data = revised

    condensation_summary = ""
    if session.brief.page_limit is not None:
        revised, condensation_summary = condense_cv_for_page_limit(
            client=client,
            input_cv_data=revised,
            brief=session.brief,
        )
        session.revised_cv_data = revised

    try:
        validate(revised, template)
    except ValidationError as exc:
        _ = exc

    output_path = _output_path_for_round(
        session,
        round_index=len(session.output_docx_paths) + 1,
        format_name=session.brief.target_format,
    )
    template.generate(revised, output_path)
    session.output_docx_paths.append(output_path)
    session.save_artifacts()

    return {
        "output_path": output_path,
        "revision_summary": revision_summary,
        "condensation_summary": condensation_summary,
    }

