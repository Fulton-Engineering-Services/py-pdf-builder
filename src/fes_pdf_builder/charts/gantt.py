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

"""Horizontal-bar Gantt chart of phase timing."""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from ..branding import Layout, Palette, default_layout, default_palette
from ._internals import (
    _STATUS_COLORS_HEX,
    _fallback,
    _figure_to_rl_image,
    _hex,
    _try_matplotlib,
)


def gantt_chart(
    phases: Sequence[Mapping[str, object]],
    *,
    title: str = "",
    width_pts: float | None = None,
    figure_height_in: float | None = None,
    log_x: bool = False,
    layout: Layout | None = None,
    palette: Palette | None = None,
):
    """Horizontal-bar Gantt chart of phase timing.

    Args:
        phases: Sequence of dicts with at least ``name`` (str), ``status``
            (str), and ``elapsed_s`` (float). Bars are stacked in source
            order, drawn left-to-right with the cumulative offset on the
            x-axis (``0..total_elapsed``). Bar colors are picked from a
            small status palette.
        title: Optional chart title.
        log_x: Render the x-axis on a log scale (handy when one phase
            dwarfs the others, e.g. perplexity at 10000+ s vs dataset_pull
            at 0.4 s).
    """
    layout = layout or default_layout()
    palette = palette or default_palette()
    width_pts = width_pts or layout.frame_width

    mpl = _try_matplotlib()
    if mpl is None:
        return _fallback("matplotlib not installed", palette=palette)
    plt, _ = mpl

    if not phases:
        return _fallback("no phases", palette=palette)

    n = len(phases)
    if figure_height_in is None:
        figure_height_in = max(2.0, 0.32 * n + 1.0)

    fig, ax = plt.subplots(figsize=(width_pts / 72.0, figure_height_in))
    text_color = _hex(palette.text_dark)
    grid_color = _hex(palette.slate_mid)

    names = [str(p.get("name", "")) for p in phases]
    durations = []
    for p in phases:
        try:
            durations.append(max(0.0, float(p.get("elapsed_s", 0.0) or 0.0)))
        except (TypeError, ValueError):
            durations.append(0.0)

    # If we're log-scale, give zero-duration phases a tiny non-zero so the
    # patch is at least visible.
    if log_x:
        durations = [d if d > 0 else 0.05 for d in durations]

    # Cumulative starts.
    starts: list[float] = []
    acc = 0.0
    for d in durations:
        starts.append(acc)
        acc += d

    statuses = [str(p.get("status", "")).upper() for p in phases]

    # Bottom-up bar positions so phases read top→bottom in source order.
    y_positions = list(range(n - 1, -1, -1))

    for i, (start, dur, status) in enumerate(zip(starts, durations, statuses)):
        color = _STATUS_COLORS_HEX.get(status, _hex(palette.blue))
        ax.barh(
            y_positions[i],
            dur,
            left=start,
            height=0.7,
            color=color,
            edgecolor=text_color,
            linewidth=0.4,
        )

    if log_x:
        ax.set_xscale("symlog", linthresh=0.1)

    ax.set_yticks(y_positions)
    ax.set_yticklabels(names, fontsize=9, color=text_color)
    ax.tick_params(axis="x", colors=text_color, labelsize=9)
    ax.set_xlabel("Cumulative wall-clock (seconds)", color=text_color, fontsize=9)
    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=11, fontweight="bold", pad=10)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="x", color=grid_color, alpha=0.4, linestyle="--", linewidth=0.5)

    # Build a status legend (only for statuses we actually drew).
    seen = []
    for s in statuses:
        if s not in seen:
            seen.append(s)
    handles = []
    try:
        from matplotlib.patches import Patch

        for s in seen:
            handles.append(
                Patch(
                    facecolor=_STATUS_COLORS_HEX.get(s, _hex(palette.blue)),
                    edgecolor=text_color,
                    linewidth=0.4,
                    label=s.title() if s else "—",
                )
            )
        ax.legend(handles=handles, loc="lower right", fontsize=8, frameon=False)
    except Exception:
        pass

    return _figure_to_rl_image(fig, width_pts=width_pts, layout=layout)
