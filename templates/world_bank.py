"""World Bank CV generation using the provided DOCX template file.

This renderer intentionally uses `templates/WB_FORMAT_TEMPLATE.docx` as the
source document and only injects dynamic content. That preserves the exact
layout, font, colors, spacing, and table structure defined by the template.

Table row counts are resized to match data (no leftover empty placeholder rows).
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import RGBColor
from docx.table import _Cell
from docx.text.paragraph import Paragraph

from models import CVData
from template_engine import BaseTemplate, registry

from templates.docx_table_utils import resize_table_data_rows
from templates.docx_text_utils import bullet_join, nonempty_lines

TEMPLATE_PATH = Path(__file__).resolve().parent / "WB_FORMAT_TEMPLATE.docx"

# WB_FORMAT_TEMPLATE.docx: each of the four tables has exactly one header row (row 0).
_HEADER_ROWS = 1


def _append_value(paragraph: Paragraph, value: str) -> None:
    """Append value to existing label text in the template paragraph."""
    if value:
        paragraph.add_run(value)


def _set_cell_text(cell: _Cell, text: str) -> None:
    """Set cell content with line breaks, preserving table/layout structure."""
    cell.text = text or ""


def _set_cell_text_white(cell: _Cell, text: str) -> None:
    """Set cell text and force white font (for dark-blue header cells in the template)."""
    cell.text = text or ""
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            run.font.color.rgb = RGBColor(255, 255, 255)


def _fill_certifications_paragraph(paragraph: Paragraph, certifications: list[str]) -> None:
    """Replace paragraph body so template placeholder bullets are not left behind."""
    label = "Professional Certification or Membership in Professional Associations:  "
    items = nonempty_lines(certifications)
    if items:
        paragraph.text = label + "\n" + "\n".join(items)
    else:
        paragraph.text = label


def _fill_publications_paragraph(paragraph: Paragraph, publications: list[str]) -> None:
    label = "13.  Publications:"
    body = bullet_join(publications)
    if body:
        paragraph.text = label + "\n" + body
    else:
        paragraph.text = label


def _employment_period(emp) -> str:
    return f"{emp.from_year} - {emp.to_year}".strip()


class WorldBankTemplate(BaseTemplate):
    format_name = "world_bank"
    format_description = "World Bank consultant CV format"

    def mandatory_fields_check(self, cv_data: CVData) -> list[str]:
        errors: list[str] = []
        if not cv_data.personal_info.full_name:
            errors.append("Name of Staff is required (personal_info.full_name)")
        if not cv_data.education:
            errors.append("At least one education entry is required")
        if not cv_data.employment_record:
            errors.append("At least one employment record is required")
        if not cv_data.languages:
            errors.append("At least one language entry is required")
        return errors

    def generate(self, cv_data: CVData, output_path: str | Path) -> Path:
        output_path = Path(output_path)
        doc = Document(str(TEMPLATE_PATH))

        pi = cv_data.personal_info
        paragraphs = doc.paragraphs

        # Header-level lines in the supplied template
        _append_value(paragraphs[1], pi.full_name)
        _append_value(paragraphs[2], cv_data.proposed_position)
        _append_value(paragraphs[3], cv_data.employer)
        _append_value(paragraphs[4], pi.date_of_birth)
        _append_value(paragraphs[5], pi.nationality)
        _fill_certifications_paragraph(paragraphs[7], cv_data.certifications)
        _append_value(
            paragraphs[11],
            ", ".join(nonempty_lines(cv_data.countries_of_experience)),
        )

        # Table 0: Education — header row 0, data rows 1..n
        edu_table = doc.tables[0]
        resize_table_data_rows(edu_table, _HEADER_ROWS, len(cv_data.education))
        for idx, edu in enumerate(cv_data.education, start=1):
            row = edu_table.rows[idx]
            _set_cell_text(row.cells[0], edu.institution)
            _set_cell_text(row.cells[1], edu.degree)
            _set_cell_text(row.cells[2], edu.date_obtained)

        # Table 1: Languages (LANGUAGE | READING | SPEAKING | WRITING)
        lang_table = doc.tables[1]
        resize_table_data_rows(lang_table, _HEADER_ROWS, len(cv_data.languages))
        for idx, lang in enumerate(cv_data.languages, start=1):
            row = lang_table.rows[idx]
            _set_cell_text(row.cells[0], lang.language)
            _set_cell_text(row.cells[1], lang.reading)
            _set_cell_text(row.cells[2], lang.speaking)
            _set_cell_text(row.cells[3], lang.writing)

        # Table 2: Employment (Period | Employing organization and your title/position | Country)
        emp_table = doc.tables[2]
        resize_table_data_rows(emp_table, _HEADER_ROWS, len(cv_data.employment_record))
        for idx, emp in enumerate(cv_data.employment_record, start=1):
            row = emp_table.rows[idx]
            _set_cell_text(row.cells[0], _employment_period(emp))
            _set_cell_text(
                row.cells[1],
                f"Employer: {emp.employer}\nPosition: {emp.positions_held}",
            )
            _set_cell_text(row.cells[2], "")

        # Table 3: Relevant Experience — row 0 is section header; project data in rows 1..n (right column)
        exp_table = doc.tables[3]
        experience_header_left = exp_table.rows[0].cells[0].text.strip()
        resize_table_data_rows(exp_table, _HEADER_ROWS, len(cv_data.relevant_projects))

        # Left column: heading only (no detailed_tasks in output); white text on template blue band.
        _set_cell_text_white(exp_table.rows[0].cells[0], experience_header_left)

        for idx, proj in enumerate(cv_data.relevant_projects, start=1):
            row = exp_table.rows[idx]
            _set_cell_text(row.cells[0], "")
            block = "\n".join(
                [
                    f"Name of assignment or project: {proj.project_name}",
                    f"Year: {proj.year}",
                    f"Location: {proj.location}",
                    f"Client: {proj.client}",
                    f"Project Description: {proj.main_project_features}",
                    f"Position Held: {proj.positions_held}",
                    f"Activities Performed: {proj.activities_performed}",
                ]
            )
            _set_cell_text(row.cells[1], block)

        _fill_publications_paragraph(paragraphs[17], cv_data.publications)

        doc.save(str(output_path))
        return output_path


# Register on import
registry.register(WorldBankTemplate())
