from __future__ import annotations

import math
from openai import OpenAI

from context_builder import ChatBrief, build_condense_instructions
from models import CVData


def estimate_pages_heuristic(cv_data: CVData) -> int:
    """
    Very rough deterministic heuristic for "fit into N pages".
    It is intentionally simple and stable (not for perfect pagination).
    """
    # Weighted by section importance to better correlate with document length.
    text = (
        cv_data.personal_info.model_dump_json()
        + str(cv_data.proposed_position)
        + str(cv_data.employer)
        + "".join(e.institution + e.degree + e.date_obtained for e in cv_data.education)
        + "".join(cv_data.certifications)
        + "".join(cv_data.training)
        + "".join(cv_data.publications)
        + "".join(cv_data.countries_of_experience)
        + "".join(
            l.language + l.speaking + l.reading + l.writing
            for l in cv_data.languages
        )
        + "".join(
            e.from_year + e.to_year + e.employer + e.positions_held
            for e in cv_data.employment_record
        )
        + "".join(cv_data.detailed_tasks)
        + "".join(
            p.project_name + p.year + p.location + p.client
            + p.main_project_features + p.positions_held + p.activities_performed
            for p in cv_data.relevant_projects
        )
        + str(cv_data.world_bank_affiliation)
    )

    # Empirical constants for a Times New Roman 12-ish Word document.
    # 1 page ~= 3200 characters of "meaningful" text in this simplified model.
    chars = len(text)
    return max(1, math.ceil(chars / 3200.0))


def condense_cv_for_page_limit(
    *,
    client: OpenAI,
    input_cv_data: CVData,
    brief: ChatBrief,
    max_iterations: int = 2,
) -> tuple[CVData, str]:
    """
    Condense deterministically to try to meet the requested page_limit.
    Returns (condensed_cv_data, condensation_summary).
    """
    if brief.page_limit is None:
        return input_cv_data, "page_limit not provided; no condensation applied."

    limit = brief.page_limit
    est_in = estimate_pages_heuristic(input_cv_data)
    if est_in <= limit:
        return (
            input_cv_data,
            f"Estimated pages ({est_in}) already at or below page_limit={limit}; no condensation applied.",
        )

    system_instructions = build_condense_instructions(brief)
    working = input_cv_data

    for _ in range(max_iterations):
        completion = client.beta.chat.completions.parse(
            model="gpt-4o",
            messages=[
                {"role": "system", "content": system_instructions},
                {
                    "role": "user",
                    "content": (
                        "Adjust this CVData so a typical Word export stays **at or under** the page ceiling.\n"
                        "If already under the ceiling, return the same content with no material cuts.\n"
                        "If over the ceiling, trim minimally; prefer keeping breadth (jobs, projects) up to the limit.\n\n"
                        f"estimated_pages_heuristic={estimate_pages_heuristic(working)}\n"
                        f"page_limit_ceiling={brief.page_limit}\n\n"
                        f"input_cv_data={working.model_dump_json()}\n"
                    ),
                },
            ],
            response_format=CVData,
            temperature=0,
            seed=42,
        )
        parsed = completion.choices[0].message.parsed
        if parsed is None:
            refusal = completion.choices[0].message.refusal
            raise RuntimeError(f"OpenAI refused to condense for page limit: {refusal}")

        working = parsed
        est = estimate_pages_heuristic(working)
        if est <= limit:
            break

    condensation_summary = (
        f"Adjusted draft for page_limit_ceiling={limit}. "
        f"Estimated pages (heuristic) after: {estimate_pages_heuristic(working)}."
    )
    return working, condensation_summary