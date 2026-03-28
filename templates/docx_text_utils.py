"""Helpers for multiline / list-like text in DOCX templates."""

from __future__ import annotations


def nonempty_lines(items: list[str] | None) -> list[str]:
    """Strip strings and drop empties so joined output does not show blank bullets."""
    if not items:
        return []
    out: list[str] = []
    for s in items:
        if s is None:
            continue
        t = str(s).strip()
        if t:
            out.append(t)
    return out


def bullet_join(lines: list[str] | None, bullet: str = "• ") -> str:
    """One bullet per line; empty items are skipped."""
    items = nonempty_lines(lines)
    if not items:
        return ""
    return "\n".join(f"{bullet}{item}" for item in items)
