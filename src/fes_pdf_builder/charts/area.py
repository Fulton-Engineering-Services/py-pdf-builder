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

"""Filled area chart."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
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


def area_chart(
    x: Sequence[float] | Sequence[datetime],
    series: Mapping[str, Sequence[float]],
    *,
    stacked: bool = False,
    title: str = "",
    xlabel: str = "",
    ylabel: str = "",
    log_y: bool = False,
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
    """Multi-series area chart (:func:`fill_between` per series, or ``stackplot``).

    Args:
        x: Shared x-axis values; ``datetime`` sequences are accepted and
            converted with ``date2num`` (date ticks auto-formatted with the
            ``autofmt_xdate`` equivalent).
        series: ``{label: y_values}``; each list must align with ``x``.
        stacked: Stack the series (:func:`matplotlib.pyplot.stackplot`)
            instead of overlaying independent fills.
        log_y: Use a log scale on the y-axis.
        width_pts: Rendered width in points (default ``layout.frame_width``).
        figure_height_in: Figure height in inches.
        layout: Layout or ``default_layout()``.
        palette: Palette or ``default_palette()``.
        style: Optional :class:`~fes_pdf_builder.charts.style.ChartStyle`
            rendering knobs. Area charts draw bare fills by default;
            markers appear only when ``style.marker`` is set.
        hlines / vlines / spans: Reference-line and event-span overlays
            (:class:`~fes_pdf_builder.charts.refs.HLine` and friends).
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
    line_width = style.line_width if style is not None else 1.5
    stacked_has_data = False

    if stacked:
        if series_items:
            ax.stackplot(
                x_list,
                *[list(ys) for _, ys in series_items],
                labels=[name for name, _ in series_items],
                colors=[accent_colors[i % len(accent_colors)] for i in range(len(series_items))],
                alpha=0.8,
            )
            stacked_has_data = True
    else:
        for si, (name, ys) in enumerate(series_items):
            color = accent_colors[si % len(accent_colors)]
            ax.plot(
                x_list,
                list(ys),
                color=color,
                label=name,
                linewidth=line_width,
                # Bare fills by default; markers only when the style asks.
                marker="" if style is None else _marker_for(style, si, markers),
                markersize=5,
            )
            ax.fill_between(x_list, list(ys), color=color, alpha=0.3)

    if log_y:
        ax.set_yscale("log")
    if x_is_datetime:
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
    # A stacked chart with no series draws no labeled artists — skip the
    # legend call entirely (matplotlib warns on empty legends).
    if (style is None or style.legend) and (not stacked or stacked_has_data):
        ax.legend(
            loc=style.legend_position if style is not None else "best", fontsize=8, frameon=False
        )

    return _figure_to_rl_image(
        fig, width_pts=width_pts, layout=layout, style=style, save_to=save_to
    )
