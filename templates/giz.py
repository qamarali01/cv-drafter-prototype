"""GIZ CV generation using `templates/GIZ-Template.docx` as the skeleton.

Same approach as World Bank: load the template, resize data rows to match CVData,
fill cells and paragraphs. Preserves layout, fonts, and colors from the file.
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.table import _Cell

from models import CVData
from template_engine import BaseTemplate, registry

from templates.docx_table_utils import resize_table_data_rows
from templates.docx_text_utils import bullet_join, nonempty_lines

TEMPLATE_PATH = Path(__file__).resolve().parent / "GIZ-Template.docx"
_HEADER_ROWS = 1


def _set_cell_text(cell: _Cell, text: str) -> None:
    cell.text = text or ""


def _split_name(full_name: str) -> tuple[str, str]:
    parts = full_name.strip().split()
    if not parts:
        return "", ""
    if len(parts) == 1:
        return "", parts[0]
    return " ".join(parts[:-1]), parts[-1]


def _employment_period(emp) -> str:
    return f"{emp.from_year} – {emp.to_year}".strip()


class GizTemplate(BaseTemplate):
    format_name = "giz"
    format_description = "GIZ consultant CV format"

    def mandatory_fields_check(self, cv_data: CVData) -> list[str]:
        errors: list[str] = []
        if not cv_data.personal_info.full_name:
            errors.append("Full name is required (personal_info.full_name)")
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
        first_names, family_name = _split_name(pi.full_name)

        # --- Table 0: identity (proposed role, title, names, DOB, nationality, residence) ---
        t0 = doc.tables[0]
        _set_cell_text(t0.rows[0].cells[1], cv_data.proposed_position)
        _set_cell_text(t0.rows[1].cells[1], "")
        _set_cell_text(t0.rows[2].cells[1], first_names)
        _set_cell_text(t0.rows[3].cells[1], family_name)
        _set_cell_text(t0.rows[4].cells[1], pi.date_of_birth)
        _set_cell_text(t0.rows[5].cells[1], pi.nationality)
        _set_cell_text(t0.rows[6].cells[1], pi.address)

        # --- Table 1: education ---
        edu_table = doc.tables[1]
        resize_table_data_rows(edu_table, _HEADER_ROWS, len(cv_data.education))
        for idx, edu in enumerate(cv_data.education, start=1):
            row = edu_table.rows[idx]
            left = edu.institution.strip()
            if edu.date_obtained:
                left = f"{left} | {edu.date_obtained}" if left else edu.date_obtained
            _set_cell_text(row.cells[0], left)
            _set_cell_text(row.cells[1], edu.degree)

        # --- Table 2: languages (LANGUAGE | READING | SPEAKING | WRITING) ---
        lang_table = doc.tables[2]
        resize_table_data_rows(lang_table, _HEADER_ROWS, len(cv_data.languages))
        for idx, lang in enumerate(cv_data.languages, start=1):
            row = lang_table.rows[idx]
            # GIZ expects A1–C2; map Good/Fair/Poor to a reasonable default if needed
            _set_cell_text(row.cells[0], lang.language)
            _set_cell_text(row.cells[1], lang.reading)
            _set_cell_text(row.cells[2], lang.speaking)
            _set_cell_text(row.cells[3], lang.writing)

        # --- Table 3: professional bodies, other skills, present position, years in firm ---
        t3 = doc.tables[3]
        _set_cell_text(t3.rows[0].cells[1], "\n".join(cv_data.certifications))
        _set_cell_text(t3.rows[1].cells[1], "\n".join(cv_data.training))
        present = ""
        if cv_data.employment_record:
            present = cv_data.employment_record[0].positions_held
        _set_cell_text(t3.rows[2].cells[1], present or cv_data.proposed_position)
        _set_cell_text(t3.rows[3].cells[1], cv_data.employer)

        # --- Table 4: specific experience in the region (country | dates) ---
        countries = nonempty_lines(cv_data.countries_of_experience)
        region_table = doc.tables[4]
        resize_table_data_rows(region_table, _HEADER_ROWS, len(countries))
        for idx, country in enumerate(countries, start=1):
            _set_cell_text(region_table.rows[idx].cells[0], country)
            _set_cell_text(region_table.rows[idx].cells[1], "")

        # --- Table 5: professional experience grid ---
        exp_table = doc.tables[5]
        resize_table_data_rows(exp_table, _HEADER_ROWS, len(cv_data.employment_record))
        for idx, emp in enumerate(cv_data.employment_record, start=1):
            row = exp_table.rows[idx]
            _set_cell_text(row.cells[0], str(idx))
            _set_cell_text(row.cells[1], _employment_period(emp))
            _set_cell_text(row.cells[2], "")
            _set_cell_text(row.cells[3], emp.employer)
            _set_cell_text(row.cells[4], emp.positions_held)
            _set_cell_text(row.cells[5], "")

        # --- Free-text paragraphs ---
        task_lines = nonempty_lines(cv_data.detailed_tasks)
        paragraphs[8].text = "\n".join(task_lines) if task_lines else ""

        paragraphs[11].text = ", ".join(countries)

        paragraphs[13].text = ""

        other_parts: list[str] = []
        pub_block = bullet_join(cv_data.publications)
        if pub_block:
            other_parts.append(pub_block)
        if cv_data.world_bank_affiliation:
            other_parts.append(cv_data.world_bank_affiliation)
        for proj in cv_data.relevant_projects:
            block = "\n".join(
                filter(
                    None,
                    [
                        proj.project_name,
                        proj.year,
                        proj.location,
                        proj.client,
                        proj.main_project_features,
                        proj.activities_performed,
                    ],
                )
            )
            if block.strip():
                other_parts.append(block)
        paragraphs[15].text = "\n\n".join(other_parts)

        doc.save(str(output_path))
        return output_path


registry.register(GizTemplate())
