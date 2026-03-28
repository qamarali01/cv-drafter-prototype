from __future__ import annotations

from dataclasses import dataclass


def _clean_optional(text: str | None) -> str:
    if text is None:
        return ""
    return text.strip()


@dataclass(frozen=True)
class ChatBrief:
    """
    Deterministic inputs provided by the recruiter/expert workflow.

    Terms of Reference (ToR) and Job Description (JD) are optional.
    """

    target_format: str
    terms_of_reference: str = ""
    job_description: str = ""
    page_limit: int | None = None
    recruiter_comments: str = ""

    source_cv_text: str = ""  # not required for v1; kept for future extensibility

    @staticmethod
    def from_inputs(
        *,
        target_format: str,
        terms_of_reference: str | None = None,
        job_description: str | None = None,
        page_limit: int | None = None,
        recruiter_comments: str | None = None,
        source_cv_text: str = "",
    ) -> "ChatBrief":
        return ChatBrief(
            target_format=target_format.strip().lower(),
            terms_of_reference=_clean_optional(terms_of_reference),
            job_description=_clean_optional(job_description),
            page_limit=page_limit,
            recruiter_comments=_clean_optional(recruiter_comments),
            source_cv_text=source_cv_text,
        )


def build_extraction_instructions() -> str:
    """
    Parser instructions should remain strict and only use the CV content.
    ToR/JD come into play later in assignment mapping.
    """

    return (
        "You are extracting CV content into a structured JSON schema. "
        "ONLY use information present in the provided CV text. "
        "Do not incorporate ToR/JD content into this extraction step."
    )


def build_assignment_mapping_instructions(brief: ChatBrief) -> str:
    """
    Mapping instructions: align extracted CV content to ToR/JD and target format.
    """
    tor_part = (
        "Terms of Reference (ToR) is provided and should be used to derive assignment tasks.\n"
        f"ToR:\n{brief.terms_of_reference}\n"
        if brief.terms_of_reference
        else "Terms of Reference (ToR) is NOT provided.\n"
    )
    jd_part = (
        "Job description is provided and should be used to derive assignment tasks.\n"
        f"Job description:\n{brief.job_description}\n"
        if brief.job_description
        else "Job description is NOT provided.\n"
    )
    comments_part = (
        f"Recruiter comments (may include task, relevance, or wording guidance):\n{brief.recruiter_comments}\n"
        if brief.recruiter_comments
        else "No recruiter comments were provided.\n"
    )

    content = (
        "You are an expert consultant CV drafter.\n"
        "Your goal is to produce a CVData object that best fits the target format while respecting the provided schema.\n\n"
        + tor_part
        + "\n"
        + jd_part
        + "\n"
        + comments_part
        + "\n"
        + "Rules (do not break):\n"
        + "1) Do not invent new education/employment/projects/publications not present in the input CVData.\n"
        + "2) You MAY reorder and select from existing employment_record and relevant_projects. "
        + "Preserve `publications` from the input (carry forward each entry; dedupe only exact duplicates).\n"
        + "3) Populate `detailed_tasks` using ToR/JD bullet points when available; if ToR/JD are missing, derive tasks by summarizing existing project activities and employment positions (no invention).\n"
        + "4) Keep personal_info, education, employment_record, languages, certifications, training, and publications consistent with the input CVData.\n"
        + "5) Output must follow the JSON schema exactly.\n"
    )
    if brief.page_limit is not None:
        content += (
            f"\n6) Page limit {brief.page_limit} is a **maximum** (ceiling), not a goal to shrink toward. "
            "When the source CV is long and substantive, retain as many relevant employment entries, projects, "
            "and concrete details as can reasonably fit within that ceiling — do not reduce to a sparse CV "
            "if the input supports a fuller draft under the limit.\n"
        )
    return content


def build_revision_instructions(brief: ChatBrief) -> str:
    comments_part = (
        f"Recruiter comments to incorporate:\n{brief.recruiter_comments}\n"
        if brief.recruiter_comments
        else "No recruiter comments were provided.\n"
    )
    return (
        "You are revising an existing CVData draft.\n"
        "Apply the recruiter comments precisely, but do not invent new facts.\n"
        "Rules:\n"
        "1) Only modify fields that the recruiter comments would plausibly affect.\n"
        "2) Do not invent new education/employment/projects/publications.\n"
        "3) Preserve structure; output must follow the JSON schema exactly.\n\n"
        + comments_part
    )


def build_condense_instructions(brief: ChatBrief) -> str:
    pl = brief.page_limit
    return (
        "You are adjusting a CVData draft so it **does not exceed** a maximum page count in a typical Word export.\n"
        f"The value {pl} is a **hard ceiling** (never exceed), **not** a target length to aim below.\n\n"
        "Intent:\n"
        "- If the draft is already within the ceiling, **keep it substantively unchanged** — do not compress further.\n"
        "- If the draft is over the ceiling, trim **only as much as needed** to fit, in **mild steps**:\n"
        "  prefer tightening wording and removing lowest-priority bullets before dropping whole jobs or projects.\n"
        "- When the source material is rich, **use the available space** up to the ceiling: retain multiple "
        "employment records and relevant_projects where they add value; keep fuller descriptions while still "
        "likely staying under the limit.\n"
        "- **Do not** produce an unnecessarily short CV (e.g. ~1–2 pages of content) when the ceiling allows more "
        f"(e.g. up to ~{pl} pages) and the input still contains relevant, unused detail you can include.\n\n"
        "Rules:\n"
        "1) Never remove mandatory items entirely (at least 1 education, 1 employment record, 1 language).\n"
        "2) Only reduce lists or shorten text when needed for the ceiling; otherwise preserve breadth from the input.\n"
        "3) If trimming: keep the most recent/relevant education, employment, projects, and publications; shorten strings before "
        "dropping entries.\n"
        "4) No hallucination: never add facts not already present in the input CVData.\n"
        "5) Output must follow the JSON schema exactly.\n"
    )