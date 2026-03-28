# CV Drafter

Recruiter-facing CV drafting pipeline with optional **CLI** usage and a **React + FastAPI** web UI (wizard + revision chat).

## Prerequisites

- Python 3.10+
- Node.js 18+ (Vite 5 works; `create-vite@9` may require Node 20+—this repo includes a hand-scaffolded `ui/` so `npm install` / `npm run dev` is enough)
- `OPENAI_API_KEY` in a `.env` file at the project root (required for draft generation and revisions)

## Backend (FastAPI)

From the project root (`cv-drafter/`):

```bash
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Run the API (loads `chat_workflow` and session code from the same tree):

```bash
uvicorn api.server:app --reload --host 127.0.0.1 --port 8000
```

- **Health:** `GET http://127.0.0.1:8000/health`
- **CORS** is enabled for `http://localhost:5173` and `http://127.0.0.1:5173` (Vite default).

## Frontend (React + Vite)

In a second terminal:

```bash
cd ui
npm install
npm run dev
```

Open the URL printed by Vite (usually `http://localhost:5173`).

The dev server proxies `/api/*` to `http://127.0.0.1:8000` (see `ui/vite.config.ts`), so the UI calls `/api/sessions`, etc., without CORS issues in development.

## Typical flow

1. Complete the **fixed MCQ wizard** (CV upload, format, optional ToR/JD, page limit, optional initial comments).
2. The UI creates a session (`POST /sessions`) and runs **Generate initial draft** (`POST /sessions/{id}/generate-initial`).
3. Use the **revision** panel to send further comments (`POST /sessions/{id}/comments`).
4. Download outputs from the history links (`GET /sessions/{id}/outputs/{filename}`).

Artifacts are stored under `runs/<session_id>/`.

## API overview

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/sessions` | Multipart: `cv` (.docx) + wizard fields |
| `POST` | `/sessions/{id}/generate-initial` | First draft |
| `POST` | `/sessions/{id}/comments` | JSON body: `{ "comment": "..." }` |
| `GET` | `/sessions/{id}` | Session metadata and output file list |
| `GET` | `/sessions/{id}/outputs/{filename}` | Download a generated `.docx` |

## CLI

Existing one-shot / CLI entry points (if present) are unchanged; use them from the project root with the same virtualenv and `.env`.
