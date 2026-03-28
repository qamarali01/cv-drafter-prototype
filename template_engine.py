"""Template engine: abstract base class and registry for CV format templates."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from models import CVData


class BaseTemplate(ABC):
    """Every format template must implement generate()."""

    format_name: str = ""
    format_description: str = ""

    @abstractmethod
    def generate(self, cv_data: CVData, output_path: str | Path) -> Path:
        """Build a .docx file from structured CV data and return the output path."""
        ...

    @abstractmethod
    def mandatory_fields_check(self, cv_data: CVData) -> list[str]:
        """Return a list of human-readable error strings for missing mandatory fields.

        An empty list means validation passed.
        """
        ...


class TemplateRegistry:
    """Maps format name strings to template instances."""

    def __init__(self) -> None:
        self._templates: dict[str, BaseTemplate] = {}

    def register(self, template: BaseTemplate) -> None:
        self._templates[template.format_name] = template

    def get(self, format_name: str) -> BaseTemplate | None:
        return self._templates.get(format_name)

    def list_formats(self) -> list[tuple[str, str]]:
        """Return [(name, description), ...] for all registered templates."""
        return [
            (t.format_name, t.format_description)
            for t in self._templates.values()
        ]


registry = TemplateRegistry()


def get_registry() -> TemplateRegistry:
    """Import all template modules to trigger registration, then return the registry."""
    import templates.giz  # noqa: F401 – triggers registration
    import templates.world_bank  # noqa: F401 – triggers registration
    return registry
