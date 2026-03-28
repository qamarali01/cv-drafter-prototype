# CV Drafter — end-to-end flow (detailed)

This document diagrams **what runs in what order**, from CLI invocation to the saved `.docx`.

---

## 1. Linear step list (execution order)

| Step | Where | What happens |
|------|--------|----------------|
| **1** | OS / shell | User runs `python main.py <input.docx> --format world_bank -o out.docx` |
| **2** | `main.py` | `load_dotenv()` reads `.env` → `OPENAI_API_KEY` available to the OpenAI client |
| **3** | `main.py` | `argparse` parses args: `input`, `--format`, `--output` (or default output path) |
| **4** | `main.py` | `get_registry()` runs → imports `templates.world_bank` → `WorldBankTemplate()` registers as `"world_bank"` |
| **5** | `main.py` | `registry.get(format_name)` returns the template instance (e.g. `WorldBankTemplate`) |
| **6** | `main.py` | `OpenAI()` client constructed (uses env key) |
| **7** | `main.py` → `cv_parser.parse_cv()` | **Parse phase** begins (see §3) |
| **8** | `main.py` → `validators.validate()` | **Validate phase**: template’s `mandatory_fields_check(cv_data)`; may print warnings |
| **9** | `main.py` → `template.generate()` | **Generate phase**: build output `.docx` from `CVData` (see §4) |
| **10** | `world_bank.py` | `doc.save(output_path)` writes file to disk |
| **11** | `main.py` | Prints success message |

---

## 2. High-level flowchart (modules)

```mermaid
flowchart TB
    subgraph entry [Entry]
        CLI[User runs main.py]
        Args[argparse: input path format output path]
    end

    subgraph setup [Setup]
        DotEnv[load_dotenv]
        Reg[get_registry imports templates]
        Tpl[registry.get format_name]
        Client[OpenAI client]
    end

    subgraph parsePhase [Parse phase cv_parser.py]
        Read[python-docx opens input.docx]
        Tag[extract_text_from_docx tags paragraphs and tables]
        API[beta.chat.completions.parse GPT-4o]
        CV[CVData Pydantic instance]
    end

    subgraph validatePhase [Validate validators.py]
        V[mandatory_fields_check]
    end

    subgraph genPhase [Generate templates world_bank.py]
        WB[WorldBankTemplate.generate]
        Doc[python-docx Document built section by section]
        Save[doc.save output_path]
    end

    CLI --> Args
    Args --> DotEnv
    DotEnv --> Reg
    Reg --> Tpl
    Tpl --> Client
    Client --> Read
    Read --> Tag
    Tag --> API
    API --> CV
    CV --> V
    V --> WB
    WB --> Doc
    Doc --> Save
```

---

## 3. Parse phase in detail

```mermaid
flowchart LR
    subgraph docxIn [Input file]
        F[input.docx]
    end

    subgraph extract [cv_parser.extract_text_from_docx]
        P[For each paragraph: style bold heading bullet]
        T[For each table: rows as pipe-separated cells]
        S[String: tagged plain text]
    end

    subgraph llm [OpenAI]
        M[messages: system prompt plus user content equals tagged text]
        SO[Structured output schema equals CVData]
        R[Model returns JSON matching schema]
    end

    subgraph out [Output of parse]
        D[CVData object in memory]
    end

    F --> P
    P --> T
    T --> S
    S --> M
    M --> SO
    SO --> R
    R --> D
```

**Sub-steps inside `extract_text_from_docx`:**

1. Open `input.docx` with `Document(path)`.
2. For each **paragraph** with non-empty text: compute tag (`HEADING` if style name contains `heading`, `BULLET` if list/bullet style, `BOLD` if majority of runs bold, else `NORMAL`), append `"[TAG] " + paragraph.text`.
3. For each **table**: append `[TABLE n]`, each row as `cell1 | cell2 | ...`, then `[END TABLE]`.
4. Join lines → single string (no LLM yet).

**Sub-steps inside `parse_cv`:**

5. Pass that string as **user** message; **system** message = CV parsing rules (no hallucination, reverse chrono, language mapping, etc.).
6. Call `client.beta.chat.completions.parse(model="gpt-4o", messages=..., response_format=CVData)`.
7. Read `completion.choices[0].message.parsed` → return `CVData` (or raise if refusal).

---

## 4. Generate phase in detail (World Bank)

`WorldBankTemplate.generate(cv_data, output_path)` runs **sequentially** through the document:

```mermaid
flowchart TD
    Start[Create empty Document set page margins and Normal style]
    S1[Section 1 Name of Staff]
    S2[Section 2 Proposed Position]
    S3[Section 3 Employer]
    S4[Section 4 DOB and Nationality one line]
    S5[Section 5 header then education table 3 cols loop education rows]
    S6[Section 6 certifications loop]
    S7[Section 7 training loop]
    S8[Section 8 countries string]
    S9[Section 9 languages loop]
    S10[Section 10 employment loop from to employer position]
    S11[Two column table: left detailed_tasks right relevant_projects]
    S12[Section 13 World Bank affiliation]
    Cert[Certification block and signature line]
    Save[doc.save]

    Start --> S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8 --> S9 --> S10 --> S11 --> S12 --> Cert --> Save
```

Each box reads **only** from `cv_data` fields (e.g. `cv_data.personal_info`, `cv_data.education`, …). No re-read of the original CV file.

---

## 5. Sequence diagram (actors over time)

```mermaid
sequenceDiagram
    participant User
    participant Main as main.py
    participant Registry as template_engine
    participant Parser as cv_parser
    participant DocxLib as python-docx read
    participant API as OpenAI API
    participant Val as validators
    participant WB as world_bank template
    participant DocxOut as python-docx write

    User->>Main: python main.py input.docx --format world_bank
    Main->>Main: load_dotenv argparse
    Main->>Registry: get_registry
    Registry->>WB: import registers WorldBankTemplate
    Registry-->>Main: registry with world_bank
    Main->>Main: registry.get world_bank
    Main->>Parser: parse_cv path client

    Parser->>DocxLib: Document input.docx
    DocxLib-->>Parser: paragraphs and tables
    Parser->>Parser: extract_text_from_docx tagged string
    Parser->>API: chat.completions.parse CVData
    API-->>Parser: structured JSON as CVData
    Parser-->>Main: cv_data

    Main->>Val: validate cv_data template
    Val->>WB: mandatory_fields_check cv_data
    WB-->>Val: list of errors or empty
    Val-->>Main: ok or ValidationError caught as warning

    Main->>WB: generate cv_data output_path
    WB->>DocxOut: new Document add paragraphs tables
    DocxOut-->>WB: in memory doc
    WB->>DocxOut: save output_path
    WB-->>Main: Path
    Main-->>User: Done message
```

---

## 6. What is *not* in this flow

- **`WorldBank-CV-Format.docx`** is not opened at runtime for filling; it is a human reference. The generator **recreates** layout in code.
- **Second LLM call** for assignment-specific `detailed_tasks` is not implemented; the schema leaves `detailed_tasks` empty unless you extend the parser or add another step.

---

*See also [memory.md](./memory.md) for decisions and repo layout.*

## 7. Recruiter-expert chat mode (multi-turn) - detailed

When running `python main.py --chat ...`, the pipeline extends the one-shot flow:

```mermaid
flowchart TD
    User[User starts chat mode] --> Brief[session inputs: CV + ToR/JD (optional) + comments + optional page_limit]
    Brief --> Parse[cv_parser.parse_cv -> extracted CVData]
    Parse --> Map[assignment_mapper.map_cv_to_assignment -> ToR/JD aligned CVData]
    Map --> Rev[revision_engine.revise_cv_with_recruiter_comments (if comments)]
    Rev --> Cond[page_limit_condensor.condense_cv_for_page_limit (if page_limit)]
    Cond --> Gen[template.generate -> output .docx]
```

**Where ToR/JD/Comments are applied:**

- `assignment_mapper.py` uses ToR/JD to fill `detailed_tasks` and selects the most relevant `relevant_projects`.
- `revision_engine.py` applies recruiter feedback onto the draft CVData.
- `page_limit_condensor.py` trims/rephrases content deterministically to meet the optional `--page-limit` constraint.
