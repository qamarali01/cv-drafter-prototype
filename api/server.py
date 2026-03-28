"""
FastAPI server for the CV Drafter UI.

Run: uvicorn api.server:app --reload --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from chat_workflow import apply_new_recruiter_comments_and_regenerate, generate_initial_draft
from context_builder import ChatBrief
from session_manager import SessionState
from template_engine import get_registry

from . import schemas
from .services import RUNS_ROOT, get_openai_client, get_session, register_session, save_upload_to_session_dir
from .wizard_mapper import wizard_to_chat_brief

load_dotenv()

app = FastAPI(title="CV Drafter API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _create_session_from_upload(
    *,
    upload: UploadFile,
    brief: ChatBrief,
) -> SessionState:
    session_id = datetime.utcnow().strftime("%Y%m%d-%H%M%S-%f")
    session_dir = RUNS_ROOT / session_id
    session_dir.mkdir(parents=True, exist_ok=True)
    dest = save_upload_to_session_dir(session_dir, upload, "source_cv.docx")
    state = SessionState(
        session_id=session_id,
        session_dir=session_dir,
        source_cv_path=dest,
        brief=brief,
        recruiter_comments_history=[brief.recruiter_comments] if brief.recruiter_comments else [],
    )
    register_session(state)
    return state


@app.post("/sessions", response_model=schemas.SessionCreateResponse)
async def create_session(
    cv: UploadFile = File(..., description="Source CV as .docx"),
    target_format: str = Form("world_bank"),
    tor_provided: bool = Form(False),
    terms_of_reference: str | None = Form(None),
    jd_provided: bool = Form(False),
    job_description: str | None = Form(None),
    page_limit_enabled: bool = Form(False),
    page_limit: str | None = Form(None),
    recruiter_comments: str | None = Form(None),
):
    if not cv.filename or not cv.filename.lower().endswith(".docx"):
        raise HTTPException(400, "CV must be a .docx file")

    pl: int | None = None
    if page_limit_enabled and page_limit and page_limit.strip():
        try:
            pl = int(page_limit.strip())
        except ValueError:
            raise HTTPException(400, "page_limit must be an integer") from None
        if pl < 1:
            raise HTTPException(400, "page_limit must be >= 1")

    brief = wizard_to_chat_brief(
        target_format=target_format,
        tor_provided=tor_provided,
        terms_of_reference=terms_of_reference,
        jd_provided=jd_provided,
        job_description=job_description,
        page_limit_enabled=page_limit_enabled,
        page_limit=pl,
        recruiter_comments=recruiter_comments,
    )

    session = _create_session_from_upload(upload=cv, brief=brief)
    return schemas.SessionCreateResponse(session_id=session.session_id)


@app.post("/sessions/{session_id}/generate-initial", response_model=schemas.GenerateInitialResponse)
async def generate_initial(session_id: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    reg = get_registry()
    template = reg.get(session.brief.target_format)
    if template is None:
        raise HTTPException(400, f"Unknown format: {session.brief.target_format}")

    client = get_openai_client()
    result = generate_initial_draft(client=client, session=session, template=template)
    out = Path(result["output_path"])
    return schemas.GenerateInitialResponse(
        output_filename=out.name,
        output_path=str(out),
        revision_summary=result.get("revision_summary") or "",
        condensation_summary=result.get("condensation_summary") or "",
    )


@app.post("/sessions/{session_id}/comments", response_model=schemas.CommentResponse)
async def post_comments(session_id: str, body: schemas.CommentRequest):
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    reg = get_registry()
    template = reg.get(session.brief.target_format)
    if template is None:
        raise HTTPException(400, f"Unknown format: {session.brief.target_format}")

    client = get_openai_client()
    result = apply_new_recruiter_comments_and_regenerate(
        client=client,
        session=session,
        new_comments=body.comment,
        template=template,
    )
    out = Path(result["output_path"])
    return schemas.CommentResponse(
        output_filename=out.name,
        output_path=str(out),
        revision_summary=result.get("revision_summary") or "",
        condensation_summary=result.get("condensation_summary") or "",
    )


@app.get("/sessions/{session_id}", response_model=schemas.SessionDetailResponse)
async def get_session_detail(session_id: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    output_files = [p.name for p in session.output_docx_paths]
    return schemas.SessionDetailResponse(
        session_id=session.session_id,
        session_dir=str(session.session_dir),
        target_format=session.brief.target_format,
        terms_of_reference=session.brief.terms_of_reference,
        job_description=session.brief.job_description,
        page_limit=session.brief.page_limit,
        recruiter_comments_history=list(session.recruiter_comments_history),
        output_files=output_files,
        created_at=session.created_at.isoformat() if session.created_at else None,
    )


@app.get("/sessions/{session_id}/outputs/{filename}")
async def download_output(session_id: str, filename: str):
    session = get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")

    # Prevent path traversal
    safe_name = Path(filename).name
    file_path = session.session_dir / safe_name
    if not file_path.is_file():
        raise HTTPException(404, "File not found")
    try:
        file_path.resolve().relative_to(session.session_dir.resolve())
    except ValueError:
        raise HTTPException(400, "Invalid path")

    return FileResponse(
        path=str(file_path),
        filename=safe_name,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )


@app.get("/health")
async def health():
    return {"status": "ok"}
