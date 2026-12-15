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

"""Multi-series line chart."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from datetime import datetime
from pathlib import Path

from ..branding import Layout, Palette, default_layout, default_palette
from ._internals import (
    _fallback,
    _figure_to_rl_image,
    _hex,
    _marker_for,
    _resolve_x,
    _series_colors,
    _try_matplotlib,
)
from .refs import HLine, VLine, VSpan, draw_reference_lines
from .style import ChartStyle


def line_chart(
    x: Sequence[float] | Sequence[datetime],
    series: Mapping[str, Sequence[float]],
    *,
    title: str = "",
    xlabel: str = "",
    ylabel: str = "",
    log_x: bool = False,
    log_y: bool = False,
    x_tick_labels: Sequence[str] | None = None,
    annotate_points: bool = False,
    annotate_fmt: Callable[[float], str] = lambda v: f"{v:.0f}",
    width_pts: float | None = None,
    figure_height_in: float = 3.6,
    layout: Layout | None = None,
    palette: Palette | None = None,
    style: ChartStyle | None = None,
    hlines: Sequence[HLine] | None = None,
    vlines: Sequence[VLine] | None = None,
    spans: Sequence[VSpan] | None = None,
    save_to: Path | None = None,
):
    """Multi-series line chart.

    Args:
        x: Shared x-axis values. ``datetime`` sequences are accepted and
            converted with ``date2num`` (date ticks auto-formatted with the
            ``autofmt_xdate`` equivalent); the float path is untouched.
        series: ``{label: y_values}``; each list must align with ``x``.
        log_x / log_y: Use log scale on the corresponding axis.
        x_tick_labels: Optional explicit labels for each ``x`` value
            (e.g. ``["8K", "32K", "64K", "128K", "256K"]`` for context
            sizes). When supplied, matplotlib's auto-generated log-axis
            decade labels are replaced with these — much easier to read
            than ``10⁴`` / ``10⁵``.
        annotate_points: When ``True``, label every data point with its
            y-value (formatted via ``annotate_fmt``).
        annotate_fmt: Formatter for the per-point labels. Default
            ``f"{v:.0f}"`` (no decimals).
        width_pts: Rendered width in points (default ``layout.frame_width``).
        figure_height_in: Figure height in inches.
        layout: Layout or ``default_layout()``.
        palette: Palette or ``default_palette()``.
        style: Optional :class:`~fes_pdf_builder.charts.style.ChartStyle`
            rendering knobs; ``None`` reproduces the historical hardcoded
            rendering exactly.
        hlines / vlines / spans: Reference-line and event-span overlays
            (:class:`~fes_pdf_builder.charts.refs.HLine` and friends);
            ``spans`` shade pre/post event windows.
        save_to: Optional path; the rendered chart is written here (PNG at
            ``style.dpi``, or SVG when ``style.vector``) before the
            flowable is wrapped. Nothing is written on the text-fallback
            paths.
    """
    layout = layout or default_layout()
    palette = palette or default_palette()
    width_pts = width_pts or layout.frame_width

    mpl = _try_matplotlib()
    if mpl is None:
        return _fallback("matplotlib not installed", palette=palette)
    plt, _ = mpl

    fig, ax = plt.subplots(figsize=(width_pts / 72.0, figure_height_in))
    text_color = _hex(palette.text_dark)
    grid_color = _hex(palette.slate_mid)

    title_fs = style.title if style is not None else 11
    label_fs = style.label if style is not None else 9
    tick_fs = style.tick if style is not None else 9
    annot_fs = style.annotation if style is not None else 7.5

    accent_colors = _series_colors(
        style,
        [
            _hex(palette.blue),
            _hex(palette.amber),
            _hex(palette.navy),
            _hex(palette.slate),
            _hex(palette.accent_blue_dark),
            _hex(palette.text_mid),
        ],
    )
    markers = ["o", "s", "D", "^", "v", ">", "<", "P", "X"]

    x_list, x_is_datetime = _resolve_x(x)
    series_items = list(series.items())
    for si, (name, ys) in enumerate(series_items):
        ax.plot(
            x_list,
            list(ys),
            label=name,
            color=accent_colors[si % len(accent_colors)],
            marker=_marker_for(style, si, markers),
            markersize=5,
            linewidth=style.line_width if style is not None else 1.5,
        )

    if log_x:
        ax.set_xscale("log")
    if log_y:
        ax.set_yscale("log")

    # Explicit x-axis tick labels (e.g. "8K", "32K", ...) — must come
    # AFTER set_xscale, otherwise matplotlib's log-locator clobbers our
    # ticks.
    if x_tick_labels is not None and len(x_tick_labels) == len(x_list):
        ax.set_xticks(x_list)
        ax.set_xticklabels(list(x_tick_labels), rotation=0, fontsize=tick_fs, color=text_color)
        # Remove the minor "decade" ticks that matplotlib adds in log scale
        # so they don't clutter the axis under our explicit major ticks.
        ax.minorticks_off()
    elif x_is_datetime:
        # Datetime axis without explicit labels: rotate and auto-format
        # the date ticks (the autofmt_xdate equivalent).
        fig.autofmt_xdate()

    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=title_fs, fontweight="bold", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=text_color, fontsize=label_fs)
    if ylabel:
        ax.set_ylabel(ylabel, color=text_color, fontsize=label_fs)
    ax.tick_params(axis="both", colors=text_color, labelsize=tick_fs)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if style is None or style.grid:
        ax.grid(
            color=grid_color,
            alpha=style.grid_alpha if style is not None else 0.4,
            linestyle=style.grid_style if style is not None else "--",
            linewidth=0.5,
        )
    if hlines or vlines or spans:
        draw_reference_lines(
            ax,
            hlines=hlines,
            vlines=vlines,
            spans=spans,
            line_color=text_color,
            span_color=_hex(palette.blue),
            label_color=text_color,
            label_size=annot_fs,
        )
    if style is None or style.legend:
        ax.legend(
            loc=style.legend_position if style is not None else "best", fontsize=8, frameon=False
        )

    # Per-point value labels.
    if annotate_points:
        for si, (_, ys) in enumerate(series_items):
            color = accent_colors[si % len(accent_colors)]
            for xv, yv in zip(x_list, ys):
                # Skip NaN / non-finite values.
                if yv != yv or yv in (float("inf"), float("-inf")):
                    continue
                ax.annotate(
                    annotate_fmt(yv),
                    xy=(xv, yv),
                    xytext=(0, 7),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=annot_fs,
                    color=color,
                )

    return _figure_to_rl_image(
        fig, width_pts=width_pts, layout=layout, style=style, save_to=save_to
    )
