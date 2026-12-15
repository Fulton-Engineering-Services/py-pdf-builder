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

"""Single-series and grouped bar charts."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence

from ..branding import Layout, Palette, default_layout, default_palette
from ._internals import _fallback, _figure_to_rl_image, _hex, _try_matplotlib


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
):
    """Single-series bar chart."""
    layout = layout or default_layout()
    palette = palette or default_palette()
    width_pts = width_pts or layout.frame_width

    mpl = _try_matplotlib()
    if mpl is None:
        return _fallback("matplotlib not installed", palette=palette)
    plt, _ = mpl

    fig, ax = plt.subplots(figsize=(width_pts / 72.0, figure_height_in))
    bar_color = _hex(palette.blue)
    text_color = _hex(palette.text_dark)
    grid_color = _hex(palette.slate_mid)

    bars = ax.bar(
        list(range(len(labels))), list(values), color=bar_color, edgecolor=text_color, linewidth=0.5
    )
    ax.set_xticks(list(range(len(labels))))
    ax.set_xticklabels(list(labels), rotation=30, ha="right", color=text_color, fontsize=9)
    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=11, fontweight="bold", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=text_color, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, color=text_color, fontsize=9)
    ax.tick_params(axis="y", colors=text_color, labelsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=grid_color, alpha=0.4, linestyle="--", linewidth=0.5)

    # Value labels on top of each bar
    for rect, v in zip(bars, values):
        ax.text(
            rect.get_x() + rect.get_width() / 2,
            rect.get_height(),
            fmt_fn(v),
            ha="center",
            va="bottom",
            fontsize=8,
            color=text_color,
        )

    return _figure_to_rl_image(fig, width_pts=width_pts, layout=layout)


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
):
    """Grouped bar chart: one bar group per ``groups`` label, one bar per ``series`` key.

    Args:
        groups: Outer category labels (e.g. instance types).
        series: ``{series_name: [value_per_group]}`` dict (e.g. one entry
            per kv level). Every value list must have the same length as
            ``groups``.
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

    series_names = list(series.keys())
    n_series = len(series_names)
    n_groups = len(groups)
    if n_series == 0 or n_groups == 0:
        plt.close(fig)
        return _fallback("no data", palette=palette)

    # Brand-derived palette of up to 6 distinct accents.
    accent_colors = [
        _hex(palette.blue),
        _hex(palette.navy),
        _hex(palette.amber),
        _hex(palette.slate),
        _hex(palette.accent_blue_dark),
        _hex(palette.text_mid),
    ]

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
            edgecolor=text_color,
            linewidth=0.4,
        )

    ax.set_xticks(x_base)
    ax.set_xticklabels(list(groups), rotation=30, ha="right", color=text_color, fontsize=9)
    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=11, fontweight="bold", pad=10)
    if xlabel:
        ax.set_xlabel(xlabel, color=text_color, fontsize=9)
    if ylabel:
        ax.set_ylabel(ylabel, color=text_color, fontsize=9)
    ax.tick_params(axis="y", colors=text_color, labelsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", color=grid_color, alpha=0.4, linestyle="--", linewidth=0.5)
    ax.legend(loc="best", fontsize=8, frameon=False)

    return _figure_to_rl_image(fig, width_pts=width_pts, layout=layout)
