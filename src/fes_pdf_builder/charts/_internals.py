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

"""Shared chart internals: matplotlib bootstrap, fallback note, color
conversion, figure rasterization, TOC anchor helper, and the phase
Gantt status color map.
"""

from __future__ import annotations

from io import BytesIO

from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph

from ..branding import Layout, Palette
from ..flowables import FigureAnchor
from ..toc import FigureRegistry


def _try_matplotlib() -> tuple[object, object] | None:
    """Return ``(plt, mpatches)`` if matplotlib imports successfully."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.patches as mpatches
        import matplotlib.pyplot as plt

        return plt, mpatches
    except Exception:
        return None


def _fallback(message: str, *, palette: Palette) -> Paragraph:
    """Render a small italic note when matplotlib is unavailable."""
    style = ParagraphStyle(
        "chart_fallback",
        fontName="Helvetica-Oblique",
        fontSize=9,
        leading=12,
        textColor=palette.slate,
    )
    return Paragraph(f"[chart unavailable — {message}]", style)


def _hex(color) -> str:
    """Convert a ReportLab :class:`Color` to a ``#RRGGBB`` string for matplotlib."""
    return f"#{int(color.red * 255):02X}{int(color.green * 255):02X}{int(color.blue * 255):02X}"


def _figure_to_rl_image(
    fig,
    *,
    width_pts: float,
    layout: Layout,
) -> RLImage:
    """Render a matplotlib :class:`Figure` and wrap it in :class:`RLImage`."""
    buf = BytesIO()
    fig.savefig(
        buf,
        format="png",
        dpi=150,
        bbox_inches="tight",
        pad_inches=0.15,
        facecolor="white",
    )
    import matplotlib.pyplot as plt

    plt.close(fig)
    buf.seek(0)

    from reportlab.lib.utils import ImageReader

    ir = ImageReader(buf)
    w_px, h_px = ir.getSize()
    w_pts = w_px * 72.0 / 150
    h_pts = h_px * 72.0 / 150

    target_w = min(width_pts, layout.frame_width)
    if w_pts > target_w:
        scale = target_w / w_pts
        w_pts *= scale
        h_pts *= scale

    buf.seek(0)
    return RLImage(buf, width=w_pts, height=h_pts)


# ─── Anchor helper ───────────────────────────────────────────────────────────


def register_chart_anchor(
    figures: FigureRegistry,
    *,
    chapter_title: str,
    chart_type: str,
    title: str = "",
) -> FigureAnchor:
    """Register a TOC entry for a chart and return its anchor flowable.

    Args:
        figures: Registry to extend.
        chapter_title: Display name for the figure's chapter group.
        chart_type: Short label rendered after the figure number
            (e.g. ``"Bar chart"``, ``"Heatmap"``, ``"Phase Gantt"``).
        title: Optional per-chart caption appended after the type.
    """
    key = figures.register(
        chapter_title=chapter_title,
        diagram_type=chart_type,
        title=title,
    )
    return FigureAnchor(key)


# Brand-aligned color used for each manifest status; reports build the
# Gantt chart from the phases list which already carries ``status``.
_STATUS_COLORS_HEX = {
    "SUCCESS": "#2563EB",  # palette.blue
    "RUNNING": "#1D4ED8",  # palette.accent_blue_dark
    "PARTIAL": "#D97706",  # palette.amber
    "COMPLETE_WITH_ERRORS": "#D97706",
    "FAILED": "#B91C1C",  # red-700
    "TIMEOUT": "#B91C1C",
    "OOM": "#B91C1C",
    "SKIPPED": "#94A3B8",  # slate-400
    "CACHED": "#475569",  # slate
}
