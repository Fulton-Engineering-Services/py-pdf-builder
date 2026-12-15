# Copyright 2026 Fulton Engineering Services LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Markdown, simple, and key/value table builders."""

from __future__ import annotations

from collections.abc import Sequence

from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle

from ..branding import Layout, Palette, default_layout, default_palette
from ..text import esc, fmt

# ─── Markdown table ──────────────────────────────────────────────────────────


def make_md_table(
    rows: Sequence[Sequence[str]],
    styles: dict,
    *,
    layout: Layout | None = None,
    palette: Palette | None = None,
) -> Table | None:
    """Convert markdown table rows into a ReportLab table.

    The first row becomes the header. Cells are passed through
    :func:`fes_pdf_builder.text.fmt` so inline markdown survives.
    """
    if not rows:
        return None
    layout = layout or default_layout()
    palette = palette or default_palette()

    col_count = max(len(r) for r in rows)
    col_w = layout.frame_width / col_count

    th_style = ParagraphStyle(
        "th",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=palette.white,
    )
    td_style = ParagraphStyle(
        "td",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=palette.text_dark,
    )

    data: list[list[Paragraph]] = []
    for ri, row in enumerate(rows):
        padded = list(row) + [""] * (col_count - len(row))
        cell_style = th_style if ri == 0 else td_style
        data.append([Paragraph(fmt(c.strip()), cell_style) for c in padded])

    t = Table(data, colWidths=[col_w] * col_count)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), palette.navy),
                ("BACKGROUND", (0, 1), (-1, -1), palette.white),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [palette.white, palette.slate_light]),
                ("GRID", (0, 0), (-1, -1), 0.5, palette.slate_mid),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    )
    return t


def make_simple_table(
    rows: Sequence[Sequence[str]],
    *,
    has_header: bool = True,
    col_widths: Sequence[float] | None = None,
    styles: dict | None = None,
    layout: Layout | None = None,
    palette: Palette | None = None,
    escape_cells: bool = True,
) -> Table | None:
    """Plain-text version of :func:`make_md_table` for data-driven reports.

    Behaves identically to :func:`make_md_table` but skips ``fmt()`` so
    callers can pass already-formatted strings (or plain numbers).

    Args:
        rows: List of row tuples (first row is the header iff ``has_header``).
        has_header: Treat the first row as a header (navy background, white text).
        col_widths: Optional explicit column widths in points. Defaults to
            equal-width columns summing to ``layout.frame_width``.
        escape_cells: When ``True`` (default), each cell value is XML-escaped
            via :func:`esc` so plain strings render literally. Set to
            ``False`` when callers have already built ReportLab-safe
            markup (e.g. ``<a href="#anchor">…</a>`` internal-PDF links
            or ``<font color="…">…</font>`` colored spans) and want it
            passed through verbatim. Header cells are still escaped.
    """
    if not rows:
        return None
    layout = layout or default_layout()
    palette = palette or default_palette()

    col_count = max(len(r) for r in rows)
    if col_widths is None:
        col_widths = [layout.frame_width / col_count] * col_count

    th_style = ParagraphStyle(
        "th_simple",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=palette.white,
    )
    td_style = ParagraphStyle(
        "td_simple",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=palette.text_dark,
    )

    data: list[list[Paragraph]] = []
    for ri, row in enumerate(rows):
        padded = list(row) + [""] * (col_count - len(row))
        is_header_row = has_header and ri == 0
        cell_style = th_style if is_header_row else td_style
        cells: list[Paragraph] = []
        for c in padded:
            text = str(c)
            if escape_cells or is_header_row:
                text = esc(text)
            cells.append(Paragraph(text, cell_style))
        data.append(cells)

    style_cmds: list = [
        ("GRID", (0, 0), (-1, -1), 0.5, palette.slate_mid),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    if has_header:
        style_cmds.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), palette.navy),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [palette.white, palette.slate_light]),
            ]
        )
    else:
        style_cmds.append(
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [palette.white, palette.slate_light])
        )

    t = Table(list(data), colWidths=list(col_widths))
    t.setStyle(TableStyle(style_cmds))
    return t


def make_kv_table(
    pairs: Sequence[tuple[str, str] | tuple[str, str, str]],
    *,
    label_width_ratio: float = 0.32,
    value_width_ratio: float | None = None,
    has_context_column: bool | None = None,
    show_header: bool | None = None,
    layout: Layout | None = None,
    palette: Palette | None = None,
) -> Table | None:
    """Two- or three-column key/value table with bold labels and zebra rows.

    The ``pairs`` argument accepts either:

    * 2-tuples ``(label, value)`` — classic 2-column layout (default
      32 / 68 split, no header row).
    * 3-tuples ``(label, value, context)`` — 3-column layout with a
      bold "Field / Value / Context" navy header row.

    When ``has_context_column`` is ``None`` (the default), it is
    auto-detected: any 3-tuple in ``pairs`` switches the table to
    3-column mode.

    Args:
        pairs: Iterable of 2- or 3-tuples; mixing is allowed.
        label_width_ratio: Fraction of the frame width allocated to the label column.
        value_width_ratio: Fraction allocated to the value column.
        has_context_column: Force 2- or 3-column mode. ``None`` to auto-detect.
        show_header: Render a navy "Field / Value / Context" header row.
    """
    if not pairs:
        return None
    layout = layout or default_layout()
    palette = palette or default_palette()

    normalized: list[tuple[str, str, str]] = []
    for row in pairs:
        if len(row) == 2:
            k, v = row
            normalized.append((str(k), str(v), ""))
        elif len(row) == 3:
            k, v, c = row
            normalized.append((str(k), str(v), str(c)))
        else:  # pragma: no cover
            raise ValueError(f"make_kv_table rows must be 2- or 3-tuples; got {row!r}")

    if has_context_column is None:
        has_context_column = any(c for _, _, c in normalized)
    if show_header is None:
        show_header = has_context_column

    total = layout.frame_width
    if has_context_column:
        if value_width_ratio is None:
            value_width_ratio = 0.30
        ctx_ratio = max(0.0, 1.0 - label_width_ratio - value_width_ratio)
        col_widths = [
            total * label_width_ratio,
            total * value_width_ratio,
            total * ctx_ratio,
        ]
    else:
        if value_width_ratio is None:
            value_width_ratio = 1 - label_width_ratio
        col_widths = [total * label_width_ratio, total * value_width_ratio]

    label_style = ParagraphStyle(
        "kv_label",
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=palette.navy,
    )
    value_style = ParagraphStyle(
        "kv_value",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=palette.text_dark,
    )
    ctx_style = ParagraphStyle(
        "kv_context",
        fontName="Helvetica",
        fontSize=8.5,
        leading=11,
        textColor=palette.text_mid,
    )
    th_style = ParagraphStyle(
        "kv_th",
        fontName="Helvetica-Bold",
        fontSize=8.5,
        leading=11,
        textColor=palette.white,
    )

    data: list[list[Paragraph]] = []
    if show_header:
        if has_context_column:
            data.append(
                [
                    Paragraph("Field", th_style),
                    Paragraph("Value", th_style),
                    Paragraph("Context", th_style),
                ]
            )
        else:
            data.append(
                [
                    Paragraph("Field", th_style),
                    Paragraph("Value", th_style),
                ]
            )

    for k, v, c in normalized:
        cells = [
            Paragraph(esc(k), label_style),
            Paragraph(esc(v), value_style),
        ]
        if has_context_column:
            cells.append(Paragraph(fmt(c) if c else "", ctx_style))
        data.append(cells)

    style_cmds: list = [
        ("GRID", (0, 0), (-1, -1), 0.25, palette.slate_mid),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]
    if show_header:
        style_cmds.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), palette.navy),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [palette.white, palette.slate_light]),
            ]
        )
    else:
        style_cmds.append(
            ("ROWBACKGROUNDS", (0, 0), (-1, -1), [palette.white, palette.slate_light])
        )

    t = Table(data, colWidths=col_widths, splitByRow=1, repeatRows=1 if show_header else 0)
    t.setStyle(TableStyle(style_cmds))
    return t
