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

"""Bar charts: single-series, grouped, horizontal, and stacked."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from ..branding import Layout, Palette, default_layout, default_palette
from ._internals import (
    _fallback,
    _figure_to_rl_image,
    _hex,
    _series_colors,
    _try_matplotlib,
)
from .style import ChartStyle


def _edge_color(palette: Palette, style: ChartStyle | None) -> str:
    """Bar outline color: text_dark, or ``"none"`` when style drops edges."""
    return _hex(palette.text_dark) if style is None or style.bar_edge else "none"


def _bar_colors(
    palette: Palette,
    style: ChartStyle | None,
    n: int,
    default_cycle: Sequence[str],
) -> list[str]:
    """Per-bar colors: explicit ``series_colors`` by index, else single fill."""
    if style is not None and style.series_colors is not None:
        colors = [str(c) for c in style.series_colors]
        return [colors[i % len(colors)] for i in range(n)]
    return [_hex(palette.blue)] * n


def bar_chart(
    labels: Sequence[str],
    values: Sequence[float],
    *,
    title: str = "",
    xlabel: str = "",
    ylabel: str = "",
    width_pts: float | None = None,
    figure_height_in: float = 3.5,
    fmt_fn: Callable[[float], str] = lambda v: f"{v:.1f}",
    layout: Layout | None = None,
    palette: Palette | None = None,
    style: ChartStyle | None = None,
    save_to: Path | None = None,
):
    """Single-series bar chart.

    Args:
        labels: Category labels.
        values: One value per label.
        fmt_fn: Value-label formatter drawn above each bar.
        style: Optional :class:`~fes_pdf_builder.charts.style.ChartStyle`
            rendering knobs; ``None`` reproduces the historical hardcoded
            rendering exactly. ``style.series_colors`` colors the bars
            per index.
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
    annot_fs = style.annotation if style is not None else 8

    bars = ax.bar(
        list(range(len(labels))),
        list(values),
        color=_bar_colors(palette, style, len(values), []),
        edgecolor=_edge_color(palette, style),
        linewidth=0.5,
    )
    ax.set_xticks(list(range(len(labels))))
    ax.set_xticklabels(list(labels), rotation=30, ha="right", color=text_color, fontsize=tick_fs)
    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=title_fs, fontweight="bold", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=text_color, fontsize=label_fs)
    if ylabel:
        ax.set_ylabel(ylabel, color=text_color, fontsize=label_fs)
    ax.tick_params(axis="y", colors=text_color, labelsize=tick_fs)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if style is None or style.grid:
        ax.grid(
            axis="y",
            color=grid_color,
            alpha=style.grid_alpha if style is not None else 0.4,
            linestyle=style.grid_style if style is not None else "--",
            linewidth=0.5,
        )

    # Value labels on top of each bar
    for rect, v in zip(bars, values):
        ax.text(
            rect.get_x() + rect.get_width() / 2,
            rect.get_height(),
            fmt_fn(v),
            ha="center",
            va="bottom",
            fontsize=annot_fs,
            color=text_color,
        )

    return _figure_to_rl_image(
        fig, width_pts=width_pts, layout=layout, style=style, save_to=save_to
    )


def grouped_bar_chart(
    groups: Sequence[str],
    series: Mapping[str, Sequence[float]],
    *,
    title: str = "",
    xlabel: str = "",
    ylabel: str = "",
    width_pts: float | None = None,
    figure_height_in: float = 3.8,
    layout: Layout | None = None,
    palette: Palette | None = None,
    style: ChartStyle | None = None,
    save_to: Path | None = None,
):
    """Grouped bar chart: one bar group per ``groups`` label, one bar per ``series`` key.

    Args:
        groups: Outer category labels (e.g. instance types).
        series: ``{series_name: [value_per_group]}`` dict (e.g. one entry
            per kv level). Every value list must have the same length as
            ``groups``.
        style: Optional :class:`~fes_pdf_builder.charts.style.ChartStyle`
            rendering knobs; ``None`` reproduces the historical hardcoded
            rendering exactly.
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

    series_names = list(series.keys())
    n_series = len(series_names)
    n_groups = len(groups)
    if n_series == 0 or n_groups == 0:
        plt.close(fig)
        return _fallback("no data", palette=palette)

    # Brand-derived palette of up to 6 distinct accents.
    accent_colors = _series_colors(
        style,
        [
            _hex(palette.blue),
            _hex(palette.navy),
            _hex(palette.amber),
            _hex(palette.slate),
            _hex(palette.accent_blue_dark),
            _hex(palette.text_mid),
        ],
    )

    width = 0.8 / n_series
    x_base = list(range(n_groups))
    for si, name in enumerate(series_names):
        offset = (si - (n_series - 1) / 2) * width
        xs = [x + offset for x in x_base]
        ys = list(series[name])
        ax.bar(
            xs,
            ys,
            width=width,
            label=name,
            color=accent_colors[si % len(accent_colors)],
            edgecolor=_edge_color(palette, style),
            linewidth=0.4,
        )

    ax.set_xticks(x_base)
    ax.set_xticklabels(list(groups), rotation=30, ha="right", color=text_color, fontsize=tick_fs)
    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=title_fs, fontweight="bold", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=text_color, fontsize=label_fs)
    if ylabel:
        ax.set_ylabel(ylabel, color=text_color, fontsize=label_fs)
    ax.tick_params(axis="y", colors=text_color, labelsize=tick_fs)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if style is None or style.grid:
        ax.grid(
            axis="y",
            color=grid_color,
            alpha=style.grid_alpha if style is not None else 0.4,
            linestyle=style.grid_style if style is not None else "--",
            linewidth=0.5,
        )
    if style is None or style.legend:
        ax.legend(
            loc=style.legend_position if style is not None else "best", fontsize=8, frameon=False
        )

    return _figure_to_rl_image(
        fig, width_pts=width_pts, layout=layout, style=style, save_to=save_to
    )


def horizontal_bar_chart(
    labels: Sequence[str],
    values: Sequence[float],
    *,
    title: str = "",
    xlabel: str = "",
    ylabel: str = "",
    width_pts: float | None = None,
    figure_height_in: float | None = None,
    fmt_fn: Callable[[float], str] = lambda v: f"{v:.1f}",
    layout: Layout | None = None,
    palette: Palette | None = None,
    style: ChartStyle | None = None,
    save_to: Path | None = None,
):
    """Horizontal bar chart — :func:`bar_chart` transposed, reading top-to-bottom.

    Args:
        labels: Category labels; the first label renders at the top.
        values: One value per label.
        fmt_fn: Value-label formatter drawn at each bar's end.
        figure_height_in: Figure height in inches; defaults to
            ``max(2.0, 0.32 * n + 1.0)``.
        style: Optional :class:`~fes_pdf_builder.charts.style.ChartStyle`
            rendering knobs; ``None`` reproduces the single-color brand-blue
            rendering. ``style.series_colors`` colors the bars per index.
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

    n = len(labels)
    if n == 0:
        return _fallback("no data", palette=palette)
    if figure_height_in is None:
        figure_height_in = max(2.0, 0.32 * n + 1.0)

    fig, ax = plt.subplots(figsize=(width_pts / 72.0, figure_height_in))
    text_color = _hex(palette.text_dark)
    grid_color = _hex(palette.slate_mid)

    title_fs = style.title if style is not None else 11
    label_fs = style.label if style is not None else 9
    tick_fs = style.tick if style is not None else 9
    annot_fs = style.annotation if style is not None else 8

    # Top-to-bottom reading order: first label at the top.
    y_positions = list(range(n - 1, -1, -1))

    bars = ax.barh(
        y_positions,
        list(values),
        color=_bar_colors(palette, style, n, []),
        edgecolor=_edge_color(palette, style),
        height=0.7,
        linewidth=0.5,
    )
    ax.set_yticks(y_positions)
    ax.set_yticklabels(list(labels), fontsize=tick_fs, color=text_color)

    # Value labels at each bar's end (left of the end for negative bars).
    for rect, v in zip(bars, values):
        ax.text(
            rect.get_width(),
            rect.get_y() + rect.get_height() / 2,
            fmt_fn(v),
            ha="left" if v >= 0 else "right",
            va="center",
            fontsize=annot_fs,
            color=text_color,
        )

    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=title_fs, fontweight="bold", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=text_color, fontsize=label_fs)
    if ylabel:
        ax.set_ylabel(ylabel, color=text_color, fontsize=label_fs)
    ax.tick_params(axis="x", colors=text_color, labelsize=tick_fs)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if style is None or style.grid:
        ax.grid(
            axis="x",
            color=grid_color,
            alpha=style.grid_alpha if style is not None else 0.4,
            linestyle=style.grid_style if style is not None else "--",
            linewidth=0.5,
        )

    return _figure_to_rl_image(
        fig, width_pts=width_pts, layout=layout, style=style, save_to=save_to
    )


def stacked_bar_chart(
    groups: Sequence[str],
    series: Mapping[str, Sequence[float]],
    *,
    title: str = "",
    xlabel: str = "",
    ylabel: str = "",
    width_pts: float | None = None,
    figure_height_in: float = 3.8,
    layout: Layout | None = None,
    palette: Palette | None = None,
    style: ChartStyle | None = None,
    save_to: Path | None = None,
):
    """Stacked bar chart: one stacked column per ``groups`` label.

    Args:
        groups: Outer category labels.
        series: ``{segment_name: [value_per_group]}``; segments stack in
            mapping order. Every value list must have the same length as
            ``groups``.
        style: Optional :class:`~fes_pdf_builder.charts.style.ChartStyle`
            rendering knobs; ``None`` uses the brand accent cycle.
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

    series_names = list(series.keys())
    n_groups = len(groups)
    if not series_names or n_groups == 0:
        plt.close(fig)
        return _fallback("no data", palette=palette)

    accent_colors = _series_colors(
        style,
        [
            _hex(palette.blue),
            _hex(palette.navy),
            _hex(palette.amber),
            _hex(palette.slate),
            _hex(palette.accent_blue_dark),
            _hex(palette.text_mid),
        ],
    )

    x_base = list(range(n_groups))
    bottoms = [0.0] * n_groups
    for si, name in enumerate(series_names):
        ys = [float(v) for v in series[name]]
        ax.bar(
            x_base,
            ys,
            width=0.8,
            bottom=bottoms,
            label=name,
            color=accent_colors[si % len(accent_colors)],
            edgecolor=_edge_color(palette, style),
            linewidth=0.4,
        )
        bottoms = [b + v for b, v in zip(bottoms, ys)]

    ax.set_xticks(x_base)
    ax.set_xticklabels(list(groups), rotation=30, ha="right", color=text_color, fontsize=tick_fs)
    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=title_fs, fontweight="bold", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=text_color, fontsize=label_fs)
    if ylabel:
        ax.set_ylabel(ylabel, color=text_color, fontsize=label_fs)
    ax.tick_params(axis="y", colors=text_color, labelsize=tick_fs)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if style is None or style.grid:
        ax.grid(
            axis="y",
            color=grid_color,
            alpha=style.grid_alpha if style is not None else 0.4,
            linestyle=style.grid_style if style is not None else "--",
            linewidth=0.5,
        )
    if style is None or style.legend:
        ax.legend(
            loc=style.legend_position if style is not None else "best", fontsize=8, frameon=False
        )

    return _figure_to_rl_image(
        fig, width_pts=width_pts, layout=layout, style=style, save_to=save_to
    )
