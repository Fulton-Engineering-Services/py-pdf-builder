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

"""Centered, boxed image block with an optional caption row."""

from __future__ import annotations

from io import BytesIO
from os import PathLike

from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, Table, TableStyle

from ..branding import Layout, Palette, default_layout, default_palette
from ..text import esc
from .raster import make_image


def make_image_block(
    image: str | PathLike[str] | bytes | BytesIO,
    *,
    caption: str = "",
    width_pts: float | None = None,
    height_pts: float | None = None,
    max_width_pts: float | None = None,
    max_height_pts: float | None = None,
    layout: Layout | None = None,
    palette: Palette | None = None,
) -> Table:
    """Centered, boxed image block with an optional caption row.

    Wraps :func:`make_image` in a single-column :class:`Table` so the image
    is centered in the body frame and — when ``caption`` is given — followed
    by a small centered caption. The thin slate border matches the diagram
    and math block styling.

    Args:
        image: Image source (see :func:`make_image`).
        caption: Optional plain-text caption rendered beneath the image.
        width_pts / height_pts / max_width_pts / max_height_pts: Sizing
            controls forwarded to :func:`make_image`.
        layout: Page geometry; defaults to :func:`default_layout`.
        palette: Brand palette; defaults to :func:`default_palette`.
    """
    layout = layout or default_layout()
    palette = palette or default_palette()

    img = make_image(
        image,
        width_pts=width_pts,
        height_pts=height_pts,
        max_width_pts=max_width_pts,
        max_height_pts=max_height_pts,
        layout=layout,
    )
    rows: list[list] = [[img]]
    if caption:
        caption_style = ParagraphStyle(
            "figure_caption",
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            leading=11,
            textColor=palette.slate,
            alignment=TA_CENTER,
            spaceBefore=6,
        )
        rows.append([Paragraph(esc(caption), caption_style)])

    t = Table(rows, colWidths=[layout.frame_width])
    t.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("BOX", (0, 0), (-1, -1), 0.5, palette.slate_mid),
            ]
        )
    )
    return t
