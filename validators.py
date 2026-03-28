"""Validation layer: checks mandatory fields before generating output."""

from __future__ import annotations

from models import CVData
from template_engine import BaseTemplate


class ValidationError(Exception):
    """Raised when mandatory fields are missing for the chosen format."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        bullet_list = "\n  - ".join(errors)
        super().__init__(f"Validation failed — missing mandatory fields:\n  - {bullet_list}")


def validate(cv_data: CVData, template: BaseTemplate) -> None:
    """Run the template's mandatory field checks.  Raises ValidationError on failure."""
    errors = template.mandatory_fields_check(cv_data)
    if errors:
        raise ValidationError(errors)