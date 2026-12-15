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
conversion, style-aware figure rasterization (PNG raster or vector
SVG→svglib), series-color/marker resolution, datetime-x normalization,
save_to sidecar writing, TOC anchor helper, and the phase Gantt status
color map.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date, datetime
from io import BytesIO
from pathlib import Path

from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph

from ..branding import Layout, Palette
from ..flowables import FigureAnchor
from ..toc import FigureRegistry
from .style import ChartStyle, chart_color_cycle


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


def _series_colors(style: ChartStyle | None, default_cycle: Sequence[str]) -> list[str]:
    """Resolve the per-series color cycle for a chart call.

    Precedence: explicit ``style.series_colors`` > named ``style.cycle`` >
    the palette-derived ``default_cycle`` (what the chart would use with
    ``style=None`` or ``cycle="brand"``).
    """
    if style is None:
        return list(default_cycle)
    if style.series_colors is not None:
        return [str(c) for c in style.series_colors]
    if style.cycle == "brand":
        return list(default_cycle)
    return chart_color_cycle(style.cycle)


def _marker_for(style: ChartStyle | None, index: int, marker_cycle: Sequence[str]) -> str:
    """Resolve the marker for series ``index``.

    ``None`` style or ``style.marker=None`` keeps the historical per-series
    marker cycle; ``style.marker="none"`` draws bare lines; any other value
    is used for every series.
    """
    if style is None or style.marker is None:
        return marker_cycle[index % len(marker_cycle)]
    if style.marker == "none":
        return ""
    return style.marker


def _is_datetime_sequence(x: Sequence[object]) -> bool:
    """True when ``x`` starts with a ``datetime``/``date`` (datetime axis)."""
    return len(x) > 0 and isinstance(x[0], (datetime, date))


def _resolve_x(x: Sequence[float] | Sequence[datetime]) -> tuple[list[float], bool]:
    """Convert chart x values to the numeric axis.

    Datetime sequences become ``date2num`` floats (the datetime-axis path);
    anything else is returned as a plain list — the historical float path,
    untouched.
    """
    if _is_datetime_sequence(x):
        import matplotlib.dates as mdates

        return [float(v) for v in mdates.date2num(list(x))], True
    return list(x), False


def _write_sidecar(path: Path, data: bytes) -> None:
    """Write rendered chart bytes to the ``save_to`` sidecar path."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _try_vector_drawing(
    fig,
    *,
    target_w: float,
    style: ChartStyle,
    save_to: Path | None,
):
    """Render ``fig`` as a vector ReportLab ``Drawing`` via SVG + svglib.

    Returns ``None`` when svglib is unavailable or the SVG cannot be
    converted; in that case the figure is left open so the raster fallback
    can still render it. On success the figure is closed, and ``save_to``
    receives the SVG bytes. Text is drawn as SVG paths
    (``svg.fonttype="path"``, forced via ``rc_context`` for determinism) so
    svglib never resolves fonts and no ``<symbol>``/``<use>`` indirection
    can appear.
    """
    try:
        from svglib.svglib import svg2rlg
    except Exception:
        return None
    try:
        import matplotlib as mpl

        buf = BytesIO()
        with mpl.rc_context({"svg.fonttype": "path"}):
            fig.savefig(buf, format="svg", bbox_inches="tight", facecolor=style.facecolor)
        if save_to is not None:
            _write_sidecar(save_to, buf.getvalue())
        # savefig leaves the buffer cursor at EOF; svg2rlg would read an
        # empty document from there and silently degrade to the PNG path.
        buf.seek(0)
        drawing = svg2rlg(buf)
        buf.close()
        if drawing is None:
            return None
        import matplotlib.pyplot as plt

        plt.close(fig)
        # SVG user units are 96-dpi CSS pixels; ReportLab points are 72-dpi.
        w0 = float(drawing.width) or 1.0
        h0 = float(drawing.height)
        s = target_w / w0
        drawing.scale(s, s)
        drawing.width = target_w
        drawing.height = h0 * s
        return drawing
    except Exception:
        return None


def _figure_to_rl_image(
    fig,
    *,
    width_pts: float,
    layout: Layout,
    style: ChartStyle | None = None,
    save_to: Path | None = None,
):
    """Render a matplotlib :class:`Figure` and wrap it in a ReportLab flowable.

    With ``style.vector`` set (and svglib installed) the figure embeds as a
    vector :class:`reportlab.graphics.shapes.Drawing` scaled to the target
    width; otherwise (or on any vector failure) it embeds as a raster
    :class:`RLImage` at ``style.dpi`` with ``style.facecolor``. ``save_to``
    writes the rendered artifact (SVG when vector, PNG otherwise) beside
    the PDF before the flowable is wrapped. The fallback chain is
    vector → PNG → the caller's text fallback: a missing svglib never
    raises here.
    """
    st = style if style is not None else ChartStyle()
    target_w = min(width_pts, layout.frame_width)

    if st.vector:
        drawing = _try_vector_drawing(fig, target_w=target_w, style=st, save_to=save_to)
        if drawing is not None:
            return drawing

    buf = BytesIO()
    fig.savefig(
        buf,
        format="png",
        dpi=st.dpi,
        bbox_inches="tight",
        pad_inches=0.15,
        facecolor=st.facecolor,
    )
    import matplotlib.pyplot as plt

    plt.close(fig)
    if save_to is not None:
        _write_sidecar(save_to, buf.getvalue())
    buf.seek(0)

    from reportlab.lib.utils import ImageReader

    ir = ImageReader(buf)
    w_px, h_px = ir.getSize()
    w_pts = w_px * 72.0 / st.dpi
    h_pts = h_px * 72.0 / st.dpi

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


def default_status_colors() -> dict[str, str]:
    """Return a mutable copy of the default Gantt/timeline status colors.

    Pass ``default_status_colors() | {"MY_STATUS": "#hex"}`` as a chart's
    ``status_colors`` to extend the defaults rather than replace them.
    """
    return dict(_STATUS_COLORS_HEX)


def _status_color_map(status_colors: Mapping[str, str] | None) -> dict[str, str]:
    """Resolve a caller ``status_colors`` mapping (``None`` → defaults)."""
    return dict(status_colors) if status_colors is not None else dict(_STATUS_COLORS_HEX)
