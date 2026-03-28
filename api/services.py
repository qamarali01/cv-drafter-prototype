"""In-memory session registry and OpenAI client for the API."""

from __future__ import annotations

import shutil
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from session_manager import SessionState

load_dotenv()

# session_id -> SessionState (process-local; use Redis etc. in production)
SESSIONS: dict[str, SessionState] = {}

RUNS_ROOT = Path(__file__).resolve().parent.parent / "runs"


def get_openai_client() -> OpenAI:
    return OpenAI()


def register_session(session: SessionState) -> None:
    SESSIONS[session.session_id] = session


def get_session(session_id: str) -> SessionState | None:
    return SESSIONS.get(session_id)


def save_upload_to_session_dir(session_dir: Path, upload_file, dest_name: str = "source_cv.docx") -> Path:
    session_dir.mkdir(parents=True, exist_ok=True)
    dest = session_dir / dest_name
    with dest.open("wb") as f:
        shutil.copyfileobj(upload_file.file, f)
    return dest
