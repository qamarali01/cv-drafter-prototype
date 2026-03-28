"""Pydantic schemas for the REST API."""

from __future__ import annotations

from pydantic import BaseModel, Field


class SessionCreateResponse(BaseModel):
    session_id: str
    message: str = "Session created. Call generate-initial to produce the first draft."


class GenerateInitialResponse(BaseModel):
    output_filename: str
    output_path: str
    revision_summary: str = ""
    condensation_summary: str = ""


class CommentRequest(BaseModel):
    comment: str = Field(..., min_length=1, description="Recruiter feedback to apply")


class CommentResponse(BaseModel):
    output_filename: str
    output_path: str
    revision_summary: str = ""
    condensation_summary: str = ""


class SessionDetailResponse(BaseModel):
    session_id: str
    session_dir: str
    target_format: str
    terms_of_reference: str = ""
    job_description: str = ""
    page_limit: int | None = None
    recruiter_comments_history: list[str] = []
    output_files: list[str] = []
    created_at: str | None = None
