from __future__ import annotations
from openai import OpenAI
from context_builder import ChatBrief, build_assignment_mapping_instructions
from models import CVData


def map_cv_to_assignment(
    *,
    client: OpenAI,
    input_cv_data: CVData,
    brief: ChatBrief,
) -> CVData:
    """
    Align extracted CV content to ToR/JD and target format.

    Important: we treat `input_cv_data` as the source of truth for what exists.
    The LLM is allowed to reorder/select/trim, but must not invent new facts.
    """

    system_instructions = build_assignment_mapping_instructions(brief)

    # We pass the entire CVData as the "current draft" so the model can revise it.
    completion = client.beta.chat.completions.parse(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_instructions},
            {
                "role": "user",
                "content": (
                    "Here is the currently extracted CVData draft as JSON.\n"
                    "Revise it according to the rules in the system instructions.\n\n"
                    f"target_format={brief.target_format}\n"
                    f"page_limit={brief.page_limit}\n\n"
                    f"input_cv_data={input_cv_data.model_dump_json()}\n"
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
        raise RuntimeError(f"OpenAI refused to map CV to assignment: {refusal}")
    return parsed

