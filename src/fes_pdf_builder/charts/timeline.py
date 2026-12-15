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

"""Multi-panel timeline chart."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path

from ..branding import Layout, Palette, default_layout, default_palette
from ._internals import (
    _fallback,
    _figure_to_rl_image,
    _hex,
    _series_colors,
    _status_color_map,
    _try_matplotlib,
)
from .refs import VSpan, draw_reference_lines
from .style import ChartStyle


def multi_panel_timeline(
    x: Sequence[float],
    panels: Sequence[Mapping[str, object]],
    *,
    title: str = "",
    xlabel: str = "elapsed (seconds)",
    phase_boundaries: Sequence[Mapping[str, object]] | None = None,
    status_colors: Mapping[str, str] | None = None,
    spans: Sequence[VSpan] | None = None,
    width_pts: float | None = None,
    figure_height_in: float | None = None,
    layout: Layout | None = None,
    palette: Palette | None = None,
    style: ChartStyle | None = None,
    save_to: Path | None = None,
):
    """Stacked line-chart panels sharing the same x-axis.

    Args:
        x: Shared x values (typically elapsed seconds since run start).
        panels: List of dicts, one per panel, each with:

            * ``label`` (str): y-axis label.
            * ``y`` (Sequence[float]): values aligned with ``x``.
            * ``color`` (str, optional): hex string. Defaults to the
              brand blue / amber / navy / slate cycle by panel index.

        phase_boundaries: Optional list of dicts. Each dict may carry:

            * ``x`` (float): start time in seconds.
            * ``name`` (str): phase name.
            * ``duration`` (float, optional): phase duration in seconds.
              When provided, the chart renders a thin ``phase strip``
              axis ABOVE the panels with one status-coloured horizontal
              bar per phase. Phase names are rendered inside the bar
              when wide enough, or above the strip with a white bbox
              when too narrow. Vertical guide lines at each phase start
              are still drawn through every panel.
            * ``status`` (str, optional): manifest status used to colour
              the strip bar.

            When ``duration`` is missing on every entry, falls back to
            the legacy rotated-label-on-first-panel layout.
        status_colors: Optional ``{STATUS: hex}`` mapping for the phase
            strip; ``None`` uses :func:`default_status_colors`. Extend
            rather than replace with
            ``default_status_colors() | {...}``.
        spans: Optional event-window shadings drawn as ``axvspan`` on
            every panel (label drawn once, on the top panel).
        width_pts: Rendered width in points (default ``layout.frame_width``).
        figure_height_in: Figure height in inches; defaults to the panel
            count (+ strip track when phase boundaries carry durations).
        layout: Layout or ``default_layout()``.
        palette: Palette or ``default_palette()``.
        style: Optional :class:`~fes_pdf_builder.charts.style.ChartStyle`
            rendering knobs; ``None`` reproduces the historical hardcoded
            rendering exactly.
        save_to: Optional path; the rendered chart is written here (PNG at
            ``style.dpi``, or SVG when ``style.vector``) before the
            flowable is wrapped. Nothing is written on the text-fallback
            paths.

    Returns a single ReportLab flowable (raster :class:`Image`, vector
    ``Drawing`` when ``style.vector``).
    """
    layout = layout or default_layout()
    palette = palette or default_palette()
    width_pts = width_pts or layout.frame_width

    mpl = _try_matplotlib()
    if mpl is None:
        return _fallback("matplotlib not installed", palette=palette)
    plt, _ = mpl

    if not panels or not x:
        return _fallback("no data", palette=palette)

    title_fs = style.title if style is not None else 11
    label_fs = style.label if style is not None else 9
    tick_fs = style.tick if style is not None else 8
    annot_fs = style.annotation if style is not None else 7
    panel_lw = style.line_width if style is not None else 1.2
    grid_alpha = style.grid_alpha if style is not None else 0.35
    grid_ls = style.grid_style if style is not None else "--"
    grid_lw = 0.5 if style is not None else 0.4
    status_map = _status_color_map(status_colors)

    has_strip = bool(phase_boundaries) and any(b.get("duration") for b in (phase_boundaries or []))

    n_panels = len(panels)
    if figure_height_in is None:
        figure_height_in = max(3.5, 1.6 * n_panels + 0.6)
        if has_strip:
            figure_height_in += 0.55

    if has_strip:
        # Reserve a slim top track for the phase strip (~0.55 in / panel
        # ratios are relative; using 0.4 against panel rows of 1.0 keeps
        # the strip narrow but readable).
        height_ratios = [0.4] + [1.0] * n_panels
        fig, all_axes = plt.subplots(
            n_panels + 1,
            1,
            sharex=True,
            figsize=(width_pts / 72.0, figure_height_in),
            gridspec_kw={"height_ratios": height_ratios, "hspace": 0.18},
        )
        strip_ax = all_axes[0]
        axes = list(all_axes[1:])
    else:
        fig, axes = plt.subplots(
            n_panels,
            1,
            sharex=True,
            figsize=(width_pts / 72.0, figure_height_in),
        )
        if n_panels == 1:
            axes = [axes]
        strip_ax = None

    text_color = _hex(palette.text_dark)
    grid_color = _hex(palette.slate_mid)

    accent_colors = _series_colors(
        style,
        [
            _hex(palette.blue),
            _hex(palette.amber),
            _hex(palette.navy),
            _hex(palette.slate),
            _hex(palette.accent_blue_dark),
        ],
    )

    # ── Phase strip ──────────────────────────────────────────────────────
    if has_strip and strip_ax is not None:
        strip_ax.set_ylim(0, 1)
        strip_ax.set_yticks([])
        strip_ax.tick_params(axis="x", colors=text_color, labelsize=tick_fs)
        for spine in ("top", "right", "left"):
            strip_ax.spines[spine].set_visible(False)
        strip_ax.spines["bottom"].set_color(grid_color)
        # Track the right-most x so we can size the strip's xlim.
        max_x = 0.0
        # Pre-compute text widths so we can decide "fits inside the bar"
        # vs "label above with bbox". We use the axes-data transform.
        for b in phase_boundaries or []:
            try:
                bx = float(b.get("x", 0.0))
                dur = float(b.get("duration", 0.0) or 0.0)
            except (TypeError, ValueError):
                continue
            max_x = max(max_x, bx + dur)

        # Threshold for narrow-phase labels: skip phases that are
        # < 1% of the total run AND < 30 seconds — they add visual
        # noise without conveying useful information. Their bar (and
        # the vertical guide lines through every panel) remain visible
        # for context.
        label_min_dur = max(30.0, max_x * 0.01)

        # Stagger rotated above-bar labels at three alternating heights
        # so adjacent narrow-phase labels don't collide.
        stagger_levels = [1.05, 1.55, 2.05]

        narrow_label_idx = 0
        for b in phase_boundaries or []:
            try:
                bx = float(b.get("x", 0.0))
                dur = float(b.get("duration", 0.0) or 0.0)
            except (TypeError, ValueError):
                continue
            name = str(b.get("name", ""))
            status = str(b.get("status", "")).upper()
            color = status_map.get(status, _hex(palette.blue))
            # Floor very-thin bars to a tiny minimum so they're visible.
            visible_dur = dur if dur > 0 else max_x * 0.001 if max_x else 0.0
            strip_ax.barh(
                0.5,
                visible_dur,
                left=bx,
                height=0.7,
                color=color,
                edgecolor=text_color,
                linewidth=0.4,
            )
            if not name:
                continue

            # Estimate label width vs bar width to decide where to draw.
            # Heuristic: ~5.5 axes-data points per character at fontsize 7.
            chars_that_fit = int(dur / max(1.0, max_x * 0.012)) if max_x else 0
            if chars_that_fit >= len(name) and dur >= max_x * 0.04:
                # Label fits inside the bar.
                strip_ax.text(
                    bx + dur / 2.0,
                    0.5,
                    name,
                    ha="center",
                    va="center",
                    fontsize=annot_fs,
                    color="white",
                    fontweight="bold",
                    clip_on=True,
                )
            elif dur >= label_min_dur:
                # Stagger above the bar with a white bbox.
                y = stagger_levels[narrow_label_idx % len(stagger_levels)]
                narrow_label_idx += 1
                strip_ax.annotate(
                    name,
                    xy=(bx, 1.0),
                    xytext=(bx, y),
                    textcoords="data",
                    rotation=30,
                    ha="left",
                    va="bottom",
                    fontsize=annot_fs - 0.5,
                    color=text_color,
                    bbox=dict(
                        boxstyle="round,pad=0.15",
                        facecolor="white",
                        edgecolor=grid_color,
                        linewidth=0.4,
                        alpha=0.95,
                    ),
                    arrowprops=dict(
                        arrowstyle="-",
                        color=grid_color,
                        linewidth=0.4,
                    ),
                )
            # else: phase is too short to bother labelling — its
            # status-coloured tick remains in the strip and its
            # vertical guide line still threads every panel below.
        # Allow the staggered labels to extend above the strip top.
        strip_ax.set_ylim(0, 2.5)

    # ── Data panels ──────────────────────────────────────────────────────
    for i, panel in enumerate(panels):
        ax = axes[i]
        ys = list(panel.get("y", []))
        label = str(panel.get("label", ""))
        color = str(panel.get("color", "") or accent_colors[i % len(accent_colors)])
        ax.plot(list(x), ys, color=color, linewidth=panel_lw)
        if spans:
            # Label each span once, on the top panel.
            draw_reference_lines(
                ax,
                spans=spans,
                line_color=text_color,
                span_color=_hex(palette.blue),
                label_color=text_color,
                label_size=annot_fs,
                label_spans=(i == 0),
            )
        ax.set_ylabel(label, color=text_color, fontsize=label_fs)
        ax.tick_params(axis="both", colors=text_color, labelsize=tick_fs)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        if style is None or style.grid:
            ax.grid(color=grid_color, alpha=grid_alpha, linestyle=grid_ls, linewidth=grid_lw)

        if phase_boundaries:
            for b in phase_boundaries:
                try:
                    bx = float(b.get("x", 0.0))
                except (TypeError, ValueError):
                    continue
                ax.axvline(bx, color=grid_color, linewidth=0.6, alpha=0.7)

        # Legacy fallback: when the caller only supplied {x, name} with no
        # duration, render the old rotated-label-on-first-panel scheme.
        if i == 0 and phase_boundaries and not has_strip:
            top = ax.get_ylim()[1]
            for b in phase_boundaries:
                try:
                    bx = float(b.get("x", 0.0))
                except (TypeError, ValueError):
                    continue
                name = str(b.get("name", ""))
                if not name:
                    continue
                ax.text(
                    bx,
                    top,
                    name,
                    rotation=45,
                    ha="left",
                    va="bottom",
                    fontsize=annot_fs - 1.0,
                    color=_hex(palette.slate),
                    bbox=dict(
                        boxstyle="round,pad=0.15",
                        facecolor="white",
                        edgecolor="none",
                        alpha=0.85,
                    ),
                )

    axes[-1].set_xlabel(xlabel, color=text_color, fontsize=label_fs)
    if title:
        # Title goes above the phase strip when present, otherwise above
        # the topmost panel.
        fig.suptitle(title, color=_hex(palette.navy), fontsize=title_fs, fontweight="bold")
        fig.subplots_adjust(top=0.93 if has_strip else 0.95)

    return _figure_to_rl_image(
        fig, width_pts=width_pts, layout=layout, style=style, save_to=save_to
    )
