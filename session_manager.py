from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from context_builder import ChatBrief
from models import CVData


@dataclass
class SessionState:
    session_id: str
    session_dir: Path

    source_cv_path: Path
    brief: ChatBrief

    extracted_cv_data: CVData | None = None
    mapped_cv_data: CVData | None = None
    revised_cv_data: CVData | None = None

    recruiter_comments_history: list[str] = field(default_factory=list)
    output_docx_paths: list[Path] = field(default_factory=list)

    created_at: datetime = field(default_factory=datetime.utcnow)

    def save_artifacts(self) -> None:
        self.session_dir.mkdir(parents=True, exist_ok=True)
        meta = {
            "session_id": self.session_id,
            "created_at": self.created_at.isoformat(),
            "source_cv_path": str(self.source_cv_path),
            "brief": self.brief.__dict__,
            "recruiter_comments_history": self.recruiter_comments_history,
            "output_docx_paths": [str(p) for p in self.output_docx_paths],
        }
        (self.session_dir / "session_meta.json").write_text(
            json.dumps(meta, indent=2),
            encoding="utf-8",
        )

        if self.extracted_cv_data is not None:
            (self.session_dir / "extracted_cv_data.json").write_text(
                self.extracted_cv_data.model_dump_json(indent=2),
                encoding="utf-8",
            )
        if self.mapped_cv_data is not None:
            (self.session_dir / "mapped_cv_data.json").write_text(
                self.mapped_cv_data.model_dump_json(indent=2),
                encoding="utf-8",
            )
        if self.revised_cv_data is not None:
            (self.session_dir / "revised_cv_data.json").write_text(
                self.revised_cv_data.model_dump_json(indent=2),
                encoding="utf-8",
            )


def create_session(*, source_cv_path: str | Path, brief: ChatBrief, root_dir: str | Path) -> SessionState:
    root_dir = Path(root_dir)
    root_dir.mkdir(parents=True, exist_ok=True)
    session_id = datetime.utcnow().strftime("%Y%m%d-%H%M%S-%f")
    session_dir = root_dir / session_id
    session_dir.mkdir(parents=True, exist_ok=True)

    return SessionState(
        session_id=session_id,
        session_dir=session_dir,
        source_cv_path=Path(source_cv_path),
        brief=brief,
        recruiter_comments_history=(
            [brief.recruiter_comments] if brief.recruiter_comments else []
        ),
    )

