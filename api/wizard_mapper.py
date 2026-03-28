"""
Deterministic mapping from fixed MCQ wizard answers to ChatBrief.

The React wizard sends boolean flags and optional text fields; this module
normalizes them into ChatBrief without LLM involvement.
"""

from __future__ import annotations

from context_builder import ChatBrief


def wizard_to_chat_brief(
    *,
    target_format: str,
    tor_provided: bool,
    terms_of_reference: str | None,
    jd_provided: bool,
    job_description: str | None,
    page_limit_enabled: bool,
    page_limit: int | None,
    recruiter_comments: str | None,
) -> ChatBrief:
    tor = (terms_of_reference or "").strip() if tor_provided else ""
    jd = (job_description or "").strip() if jd_provided else ""
    pl = page_limit if page_limit_enabled and page_limit is not None and page_limit > 0 else None
    rc = (recruiter_comments or "").strip() or None

    return ChatBrief.from_inputs(
        target_format=target_format,
        terms_of_reference=tor or None,
        job_description=jd or None,
        page_limit=pl,
        recruiter_comments=rc,
    )
