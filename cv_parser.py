"""Hybrid CV parser: lossless .docx extraction + OpenAI structured output."""

from __future__ import annotations

import json
from pathlib import Path

from docx import Document
from openai import OpenAI

from models import CVData


# ---------------------------------------------------------------------------
# Step 1 – Lossless text extraction with structural metadata
# ---------------------------------------------------------------------------

def _is_bold_paragraph(paragraph) -> bool:
    """Return True if the majority of non-whitespace runs are bold."""
    bold_chars = 0
    total_chars = 0
    for run in paragraph.runs:
        text = run.text.strip()
        if not text:
            continue
        length = len(text)
        total_chars += length
        if run.font.bold:
            bold_chars += length
    return total_chars > 0 and bold_chars / total_chars > 0.5


def _format_tag(paragraph) -> str:
    # Some .docx paragraphs have no associated style (style is None).
    st = paragraph.style
    style_name = ((st.name if st is not None else "") or "").lower()
    if "heading" in style_name:
        return "HEADING"
    if "list" in style_name or "bullet" in style_name:
        return "BULLET"
    if _is_bold_paragraph(paragraph):
        return "BOLD"
    return "NORMAL"


def extract_text_from_docx(file_path: str | Path) -> str:
    """Extract all text from a .docx with structural formatting cues.

    Produces a plain-text representation that preserves enough layout
    information for the LLM to accurately identify CV sections.
    """
    doc = Document(str(file_path))
    lines: list[str] = []

    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if not text:
            continue
        tag = _format_tag(paragraph)
        lines.append(f"[{tag}] {text}")

    for table_idx, table in enumerate(doc.tables):
        lines.append(f"[TABLE {table_idx + 1}]")
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            lines.append("  | ".join(cells))
        lines.append("[END TABLE]")

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Step 2 – LLM structuring via OpenAI Structured Outputs
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """\
You are an expert CV/resume parser. You will receive the text content of a CV \
document with structural formatting cues (e.g. [BOLD], [HEADING], [TABLE]).

Your task is to extract ALL information from the CV into the provided JSON schema.

Critical rules:
1. ONLY extract information that is explicitly present in the source text.
2. NEVER invent, infer, or hallucinate any data.
3. If a field is not found in the CV, leave it as an empty string or empty list.
4. Preserve exact dates, names, and numbers as they appear in the source.
5. For employment records, list in reverse chronological order (most recent first).
6. For education, list in reverse chronological order.
7. When extracting countries of experience, derive them from employment/project \
locations mentioned in the CV.
8. For languages, map proficiency descriptions to Good/Fair/Poor as best as \
possible. If a proficiency level like "fluent" or "native" is found, map it to "Good". \
If "intermediate" or "working knowledge", map to "Fair". If "basic" or "beginner", map to "Poor".
9. The 'detailed_tasks' field should remain empty — it will be populated separately.
10. For 'relevant_projects', extract distinct projects/assignments from the work \
experience, capturing project name, year, location, client, features, position, \
and activities. Extract as many distinct projects as you can find.
11. For 'publications', extract journal articles, books, book chapters, conference papers, \
working papers, and other published outputs listed under headings such as \
Publications, Selected publications, Papers, Research, or similar. One string per \
publication; keep author/title/venue/year text as in the source. Do not duplicate \
items already captured as generic employment bullets unless they are clearly listed \
as publications.
"""


def parse_cv(file_path: str | Path, client: OpenAI) -> CVData:
    """Parse a .docx CV into structured CVData using the hybrid approach."""
    structured_text = extract_text_from_docx(file_path)

    completion = client.beta.chat.completions.parse(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": structured_text},
        ],
        response_format=CVData,
    )

    parsed: CVData | None = completion.choices[0].message.parsed
    if parsed is None:
        refusal = completion.choices[0].message.refusal
        raise RuntimeError(f"OpenAI refused to parse the CV: {refusal}")

    return parsed
