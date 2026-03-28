"""
Web-ready adapter scaffold.

This project currently ships a CLI workflow, but the core business logic is
UI-agnostic (chat_workflow + session_manager + templates).

This module provides a minimal adapter interface so a web server can call
into the same workflow without duplicating LLM/templating code.
"""

from __future__ import annotations

from pathlib import Path

from openai import OpenAI

from chat_workflow import generate_initial_draft, apply_new_recruiter_comments_and_regenerate
from context_builder import ChatBrief
from session_manager import create_session, SessionState
from template_engine import get_registry


def start_chat_session(
    *,
    source_cv_path: str | Path,
    target_format: str,
    terms_of_reference: str | None = None,
    job_description: str | None = None,
    recruiter_comments: str | None = None,
    page_limit: int | None = None,
) -> SessionState:
    """
    Creates a session directory and returns the session state object.
    """
    brief = ChatBrief.from_inputs(
        target_format=target_format,
        terms_of_reference=terms_of_reference,
        job_description=job_description,
        page_limit=page_limit,
        recruiter_comments=recruiter_comments,
    )
    return create_session(
        source_cv_path=source_cv_path,
        brief=brief,
        root_dir=Path("runs"),
    )


def generate_first_draft(
    *,
    session: SessionState,
) -> Path:
    reg = get_registry()
    template = reg.get(session.brief.target_format)
    if template is None:
        raise ValueError(f"Unknown format: {session.brief.target_format}")

    client = OpenAI()
    result = generate_initial_draft(client=client, session=session, template=template)
    return result["output_path"]


def apply_comments_and_regenerate(
    *,
    session: SessionState,
    new_comments: str,
) -> Path:
    reg = get_registry()
    template = reg.get(session.brief.target_format)
    if template is None:
        raise ValueError(f"Unknown format: {session.brief.target_format}")

    client = OpenAI()
    result = apply_new_recruiter_comments_and_regenerate(
        client=client,
        session=session,
        new_comments=new_comments,
        template=template,
    )
    return result["output_path"]

