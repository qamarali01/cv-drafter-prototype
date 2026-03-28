# CV Drafter — project memory

This file captures **what has been built**, **how it works**, and **decisions** so future work can continue without re-discovering context.

**Detailed flow (steps, flowcharts, sequence diagram):** [flow-diagram.md](./flow-diagram.md)

---

## Purpose

Convert a standard consultant CV (`.docx`) into donor-specific formats. First implemented format: **World Bank** consultant CV. Designed to extend to ADB, GIZ, KfW, etc.

---

## Repository layout

| Path | Role |
|------|------|
| `main.py` | CLI: load env → parse CV → validate → `template.generate()` |
| `chat_workflow.py` | Multi-step recruiter-expert workflow (draft → revision → optional condensation) |
| `session_manager.py` | Stores per-session artifacts and conversation state |
| `context_builder.py` | Deterministic prompt context injection (ToR/JD/comments/format rules) |
| `assignment_mapper.py` | Aligns extracted `CVData` to ToR/JD (fills tasks + selects best projects) |
| `revision_engine.py` | Applies recruiter feedback to an existing `CVData` draft |
| `page_limit_condensor.py` | Optional deterministic page-limit condensation pass |
| `web_adapter.py` | Web-ready adapter scaffold (reuses shared modules) |
| `cv_parser.py` | Hybrid: `python-docx` extracts tagged text → OpenAI GPT-4o structured output → `CVData` |
| `models.py` | Pydantic schema (`CVData` and nested models) — shared contract between parser and templates |
| `template_engine.py` | `BaseTemplate`, `TemplateRegistry`, `get_registry()` |
| `validators.py` | `validate(cv_data, template)` — mandatory fields per format |
| `templates/world_bank.py` | World Bank output: **programmatic** `.docx` build (not loading `WorldBank-CV-Format.docx`) |
| `templates/__init__.py` | Package marker |
| `WorldBank-CV-Format.docx` | **Reference** for layout (official template); not used at runtime for merge |
| `.env` | `OPENAI_API_KEY` |
| `requirements.txt` | `python-docx`, `openai`, `pydantic`, `python-dotenv` |
| `sample-testing-cv/` | Test inputs |
| `sample-output-testing/` | Generated outputs during testing |

---

## Data flow

1. **Input**: path to source CV `.docx`.
2. **Extract**: `extract_text_from_docx()` tags paragraphs (`[HEADING]`, `[BOLD]`, `[BULLET]`, `[NORMAL]`) and dumps tables with `[TABLE]` / `[END TABLE]`.
3. **Parse**: `client.beta.chat.completions.parse(..., response_format=CVData)` — schema-enforced JSON → `CVData`.
4. **Validate**: World Bank requires name, ≥1 education, ≥1 employment, ≥1 language (warnings only; generation still runs).
5. **Generate**: `WorldBankTemplate.generate(cv_data, output_path)` builds a new `Document()` and fills from `cv_data` fields.

**Filling is not mail-merge.** The template is Python: `add_paragraph`, `add_run`, `add_table`, loops over `cv_data.education`, `employment_record`, etc.

### Recruiter-expert chat mode (new)

When running `python main.py --chat ...`, the app performs additional deterministic steps:

1. **Parse** the CV into extracted `CVData` (same `cv_parser.py` as one-shot).
2. **Assignment mapping** (`assignment_mapper.py`) uses the provided **ToR/JD (optional)** + **recruiter comments** to populate `detailed_tasks` and select/condense the best `relevant_projects` while not inventing new CV facts.
3. **Recruiter revision** (`revision_engine.py`) applies additional recruiter comments onto the draft.
4. **Optional page-limit condensation** (`page_limit_condensor.py`) if `--page-limit` is provided.
5. **Validate + generate** the final `.docx` using the selected template.

---

## World Bank template — notable decisions

- **Page**: A4, ~1.8 cm margins, Times New Roman 12 pt.
- **Education**: 3-column table with **visible borders** (single line) and column widths aligned to original twips — earlier version used borderless table and looked like plain text.
- **Underlines**: Removed from populated content (name, countries, languages, employment, project fields). Underlines were misleading; original WB form uses underlines mainly as blank fill-in lines. Signature area uses labeled blanks (`Signature:` / `Date:`) with underline runs for signing.
- **Bracket text = instructions only**: Anything in `[...]` in the official form is **not** rendered in output — it is guidance for humans/LLM only. Removed from sections 8, 9, 10, 11 (left/right table cells), and signature hints.
- **Section 11 vs 12**: “Work Undertaken that Best Illustrates…” is **part of section 11** (right column of the 2-col table). No `12.` prefix on that heading. The following numbered block about World Bank Group employment is **13.** in code (matches user-facing sequence after 11).
- **`detailed_tasks`**: Parser prompt leaves this empty for separate population (e.g. assignment-specific tasks); template still renders section 11 left column with bullets when list is non-empty.

---

## CLI usage

```bash
python main.py <input.docx> --format world_bank [--output out.docx]
python main.py --list-formats
python main.py <input.docx> --chat --format world_bank --page-limit 4
```

Default output: `<input_stem>_world_bank.docx` next to input if `--output` omitted.

---

## Environment / tooling notes

- **`ModuleNotFoundError: docx`**: Install deps in the active env: `pip install -r requirements.txt` (or use project `venv`).
- OpenAI: structured outputs via `beta.chat.completions.parse` + Pydantic `CVData`.

---

## Not done yet (for future memory updates)

- Second LLM pass explicitly for `detailed_tasks` + tighter “relevant projects” selection (plan mentioned it; single parse call currently fills most fields).
- Additional formats: ADB, GIZ, KfW — new files under `templates/`, register in `get_registry()` import chain.
- Optional: load `WorldBank-CV-Format.docx` as base + placeholders (docxtpl) instead of full programmatic build.

---

## Changelog (high level)

| When / theme | What changed |
|--------------|--------------|
| Initial build | Full pipeline: models, parser, WB template, registry, validators, CLI, requirements |
| Formatting fix | No underline on filled values; education table bordered + column widths |
| Instruction strip | Remove all `[...]` instructional text from output; merge “12” into section 11 table; simplify employment `From:`/`To:`; clean signature line |
| This doc | Added `memory/memory.md` for retained context |

---

*Last updated: project memory file created to document cv-drafter state and decisions.*
