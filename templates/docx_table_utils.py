"""Helpers for resizing python-docx tables while preserving row styling."""

from __future__ import annotations

from copy import deepcopy

from docx.table import Table


def resize_table_data_rows(table: Table, header_rows: int, data_count: int) -> None:
    """Set table to exactly ``header_rows + data_count`` rows.

    Removes excess rows from the bottom, or clones the first data row to add rows.
    ``header_rows`` is the number of leading rows to keep (typically 1 header row).

    Clone source is captured **before** any removal so expansion always inherits
    template styling from the first data row.
    """
    target = header_rows + data_count
    tbl = table._tbl
    if len(table.rows) > header_rows:
        clone_src = deepcopy(table.rows[header_rows]._tr)
    else:
        clone_src = deepcopy(table.rows[header_rows - 1]._tr)

    while len(table.rows) > target:
        tbl.remove(table.rows[len(table.rows) - 1]._tr)

    while len(table.rows) < target:
        tbl.append(deepcopy(clone_src))
