from __future__ import annotations

from openai import OpenAI

from context_builder import ChatBrief, build_revision_instructions
from models import CVData


def revise_cv_with_recruiter_comments(
    *,
    client: OpenAI,
    input_cv_data: CVData,
    brief: ChatBrief,
) -> tuple[CVData, str]:
    """
    Apply recruiter comments to an existing CVData draft and return:
      - revised CVData
      - a short deterministic-ish summary of what changed (for chat display)

    Note: the "summary" is generated in a second call because CVData schema
    does not include a summary field.
    """
    system_instructions = build_revision_instructions(brief)

    completion = client.beta.chat.completions.parse(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_instructions},
            {
                "role": "user",
                "content": (
                    "Here is the current CVData draft as JSON.\n"
                    "Apply the recruiter comments according to the rules.\n\n"
                    f"input_cv_data={input_cv_data.model_dump_json()}\n"
                ),
            },
        ],
        response_format=CVData,
        temperature=0,
        seed=42,
    )

    revised = completion.choices[0].message.parsed
    if revised is None:
        refusal = completion.choices[0].message.refusal
        raise RuntimeError(f"OpenAI refused to revise CV with comments: {refusal}")

    summary_completion = client.chat.completions.create(
        model="gpt-4o",
        temperature=0,
        seed=42,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are a strict reviewer assistant. "
                    "Given input and output CVData JSON, provide a concise bullet list "
                    "of the fields that changed. Do not invent changes."
                ),
            },
            {
                "role": "user",
                "content": (
                    "Input CVData:\n"
                    f"{input_cv_data.model_dump_json()}\n\n"
                    "Revised CVData:\n"
                    f"{revised.model_dump_json()}\n"
                ),
            },
        ],
    )

    summary_text = summary_completion.choices[0].message.content or ""
    summary_text = summary_text.strip()

    return revised, summary_text

