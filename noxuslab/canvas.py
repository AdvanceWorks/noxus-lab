"""Canvas layout helpers for Noxus workflows.

Two small primitives that any workflow author can reuse to lay nodes
out on a grid instead of dragging them by hand in the UI:

- ``place(node, palette, stage, row=0)`` — set ``node.display`` from a
  stage name in a palette.
- ``add_sticky(wf, palette, stage, title, body)`` — drop a
  ``StickyNoteNode`` legend above a column.

A *palette* is a plain ``dict[str, tuple[int, str]]`` mapping a stage
name to ``(column_index, hex_colour)``. The palette is provided by the
caller — every workspace has its own taxonomy of stages.

Standard pale colours are exported for convenience:

- ``BLUE``  — I/O boundaries (inputs, outputs, external integrations)
- ``GREY``  — deterministic Python code
- ``AMBER`` — LLM calls (non-deterministic, audit carefully)

These match the workflow archetype used in the AdvanceWorks demos and
keep canvases visually consistent across workspaces.
"""

from __future__ import annotations

from typing import Any

#: I/O boundary nodes (inputs, outputs, external integrations).
BLUE = "#dbeafe"

#: Deterministic Python code nodes.
GREY = "#e5e7eb"

#: LLM call nodes (non-deterministic).
AMBER = "#fef3c7"

#: Default horizontal spacing between columns, in pixels.
COL_W = 620

#: Default vertical spacing between rows, in pixels.
ROW_H = 260

#: Default y-coordinate for sticky note legends (above the main flow).
STICKY_Y = -240


Palette = dict[str, tuple[int, str]]


def place(
    node: Any,
    palette: Palette,
    stage: str,
    row: int = 0,
    *,
    col_w: int = COL_W,
    row_h: int = ROW_H,
) -> Any:
    """Set ``node.display`` (position + color + stage) from a palette.

    Returns the node so calls can be chained.
    """
    col, color = palette[stage]
    node.display = {
        "position": {"x": col * col_w, "y": row * row_h},
        "color": color,
        "stage": stage,
    }
    return node


def add_sticky(
    wf: Any,
    palette: Palette,
    stage: str,
    title: str,
    body: str,
    *,
    col_w: int = COL_W,
    sticky_y: int = STICKY_Y,
    width: int = 380,
    height: int = 260,
) -> Any:
    """Drop a ``StickyNoteNode`` legend above the column of ``stage``.

    The visible text is driven entirely by ``node_config.text`` because the
    platform resets ``node.name`` to "Sticky Note" on every GET. The title
    appears as the first uppercase line so the note is self-explanatory.
    """
    col, color = palette[stage]
    separator = "-" * min(len(title), 28)
    visible_text = f"{title.upper()}\n{separator}\n\n{body}"
    note = wf.node("StickyNoteNode").config(text=visible_text, color=color)
    note.name = title  # best-effort; platform may reset to "Sticky Note"
    note.display = {
        "position": {"x": col * col_w, "y": sticky_y},
        "size": {"width": width, "height": height},
        "stage": f"legend:{stage}",
    }
    return note
