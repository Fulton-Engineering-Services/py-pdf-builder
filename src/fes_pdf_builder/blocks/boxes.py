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

"""Callout boxes: sidebar, code block, verdict, and see-also footer."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Protocol, runtime_checkable

from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import KeepTogether, Paragraph, Spacer, Table, TableStyle

from ..branding import Layout, Palette, default_layout, default_palette
from ..text import esc

# ─── VerdictLike protocol ────────────────────────────────────────────────────


@runtime_checkable
class VerdictLike(Protocol):
    """Structural protocol for objects accepted by :func:`interpretation_box`.

    Any object with ``label``, ``evidence``, and ``severity`` attributes
    satisfies this protocol. The canonical implementation is
    ``reporting.data.interpretation.Verdict`` in the consuming project, but
    the library itself carries no data-layer dependency.
    """

    @property
    def label(self) -> str: ...

    @property
    def evidence(self) -> str: ...

    @property
    def severity(self) -> str: ...


# ─── Verdict severity palette ────────────────────────────────────────────────

# Hex strings for the four severity levels. Aligned with the status
# palette used elsewhere so the report uses one visual vocabulary for both
# phase statuses and verdict severities.
SEVERITY_HEX = {
    "ok": "#16A34A",  # green-600
    "info": "#1D4ED8",  # blue-700
    "warn": "#D97706",  # amber-600
    "alert": "#B91C1C",  # red-700
}


def severity_color_hex(severity: str) -> str:
    """Look up a hex string for a verdict severity, with a slate fallback."""
    return SEVERITY_HEX.get(str(severity).lower(), "#475569")


# ─── Sidebar ─────────────────────────────────────────────────────────────────


def make_sidebar(
    title_text: str,
    content_items: Iterable,
    styles: dict,
    *,
    layout: Layout | None = None,
    palette: Palette | None = None,
    title_prefix: str = "▸  PRACTICAL APPLICATION",
) -> Table:
    """Blue-left-bordered sidebar — multi-row so ReportLab can split across pages.

    Args:
        title_text: Sidebar title (will be uppercased and prefixed).
        content_items: Iterable of pre-built flowables (Paragraphs, Tables, …)
            to stack inside the sidebar body.
        styles: Style dict from :func:`fes_pdf_builder.styles.make_styles`.
        layout: Page geometry; defaults to :func:`default_layout`.
        palette: Brand palette; defaults to :func:`default_palette`.
        title_prefix: Override the default "PRACTICAL APPLICATION" lead-in
            (e.g. ``"▸  RECOMMENDED RUNTIME"`` for spec-renderer sidebars).
    """
    layout = layout or default_layout()
    palette = palette or default_palette()

    title_para = Paragraph(
        f"{title_prefix} — {title_text.upper()}",
        styles["sidebar_title"],
    )
    rows: list[list] = [[title_para]]
    for item in content_items:
        rows.append([item])

    t = Table(rows, colWidths=[layout.frame_width], splitByRow=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), palette.blue_xlight),
                ("LINEBEFORE", (0, 0), (0, -1), 3, palette.blue),
                ("BOX", (0, 0), (-1, -1), 0.5, palette.blue_light),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (0, 0), 10),
                ("BOTTOMPADDING", (0, 0), (0, 0), 6),
                ("BOTTOMPADDING", (0, -1), (0, -1), 10),
            ]
        )
    )
    return t


# ─── Code block ──────────────────────────────────────────────────────────────


def make_code_block(
    code_text: str,
    lang: str,
    styles: dict,
    *,
    layout: Layout | None = None,
    palette: Palette | None = None,
    max_lines_per_chunk: int = 8,
) -> Table:
    """Dark-background code block using ``<br/>`` line breaks.

    Long inputs are split into multiple ~``max_lines_per_chunk``-line
    paragraphs (one per row of the wrapping :class:`Table`) so that
    ReportLab can split the block across pages without raising a
    ``LayoutError``.

    Args:
        code_text: Raw source text.
        lang: Optional language label (rendered uppercased above the block).
            Empty string suppresses the label.
        styles: Style dict from :func:`fes_pdf_builder.styles.make_styles`.
        layout: Page geometry.
        palette: Brand palette.
        max_lines_per_chunk: Maximum number of source lines per paragraph chunk.
    """
    layout = layout or default_layout()
    palette = palette or default_palette()

    raw_lines = code_text.split("\n")
    formatted: list[str] = []
    for ln in raw_lines:
        if len(ln) > 110:
            ln = ln[:107] + "..."
        stripped = ln.lstrip(" ")
        n_spaces = len(ln) - len(stripped)
        formatted.append("&nbsp;" * n_spaces + esc(stripped))

    rows: list[list] = []
    if lang:
        rows.append([Paragraph(lang.upper(), styles["code_label"])])

    for start in range(0, len(formatted), max_lines_per_chunk):
        chunk = formatted[start : start + max_lines_per_chunk]
        br_text = "<br/>".join(chunk) if chunk else ""
        try:
            chunk_para = Paragraph(br_text, styles["code"])
        except Exception:
            chunk_para = Paragraph(
                esc("\n".join(raw_lines[start : start + max_lines_per_chunk])), styles["code"]
            )
        rows.append([chunk_para])

    if not rows:
        rows = [[Paragraph("", styles["code"])]]

    t = Table(rows, colWidths=[layout.frame_width], splitByRow=1)
    t.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), palette.code_bg),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("BOX", (0, 0), (-1, -1), 0.5, palette.slate),
            ]
        )
    )
    return t


# ─── Verdict / see-also callouts ─────────────────────────────────────────────


def interpretation_box(
    verdict: VerdictLike,
    *,
    layout: Layout | None = None,
    palette: Palette | None = None,
    styles: dict | None = None,
    spacer_before: int = 6,
) -> KeepTogether:
    """Render a "verdict + evidence" callout box.

    Visually distinct from both the yellow failure callout and the blue
    "Practical Application" sidebar:

    * Slate-light background.
    * Severity-coloured 3-point left border (green / blue / amber / red).
    * First line: bold uppercase ``"VERDICT — {label}"``.
    * Second line: italic evidence with the supporting numbers explicit.

    The whole box is wrapped in :class:`KeepTogether` so the verdict and
    its evidence can never be split across a page boundary.

    Accepts any object satisfying the :class:`VerdictLike` protocol
    (``label``, ``evidence``, ``severity`` attributes).
    """
    layout = layout or default_layout()
    palette = palette or default_palette()
    del styles  # accepted for forward-compat; not used here

    from reportlab.lib.colors import HexColor

    border = HexColor(severity_color_hex(getattr(verdict, "severity", "info")))

    label_style = ParagraphStyle(
        "verdict_label",
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=12,
        textColor=palette.text_dark,
        spaceBefore=0,
        spaceAfter=2,
    )
    evidence_style = ParagraphStyle(
        "verdict_evidence",
        fontName="Helvetica-Oblique",
        fontSize=9,
        leading=12.5,
        textColor=palette.text_mid,
        spaceBefore=0,
        spaceAfter=0,
    )

    label_html = f"VERDICT &mdash; {getattr(verdict, 'label', '')}"
    evidence_html = getattr(verdict, "evidence", "") or ""
    inner = [
        Paragraph(label_html, label_style),
        Paragraph(evidence_html, evidence_style),
    ]
    box = Table([[inner]], colWidths=[layout.frame_width])
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), palette.slate_light),
                ("LINEBEFORE", (0, 0), (0, -1), 3, border),
                ("BOX", (0, 0), (-1, -1), 0.4, palette.slate_mid),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    items: list = []
    if spacer_before:
        items.append(Spacer(1, spacer_before))
    items.append(box)
    return KeepTogether(items)


def see_also_block(
    pointers: Sequence[str],
    *,
    palette: Palette | None = None,
    styles: dict | None = None,
    spacer_before: int = 8,
) -> KeepTogether | None:
    """Render a small italic "See also:" footer for cross-chapter pointers."""
    if not pointers:
        return None
    palette = palette or default_palette()
    del styles  # accepted for forward-compat; not used here

    italic = ParagraphStyle(
        "see_also",
        fontName="Helvetica-Oblique",
        fontSize=8.5,
        leading=12,
        textColor=palette.slate,
        spaceBefore=0,
        spaceAfter=0,
    )
    items: list = [Spacer(1, spacer_before)]
    items.append(Paragraph("<b>See also:</b>", italic))
    for p in pointers:
        items.append(Paragraph(f"&bull; {p}", italic))
    return KeepTogether(items)
