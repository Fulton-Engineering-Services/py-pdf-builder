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

"""Chart style system: the :class:`ChartStyle` knob bundle and color cycles.

A :class:`ChartStyle` bundles every rendering knob a chart function accepts:
raster resolution (:attr:`~ChartStyle.dpi`), vector embedding
(:attr:`~ChartStyle.vector`), per-series colors, font sizes, grid, legend,
markers, and line weight. Every chart helper takes
``style: ChartStyle | None = None``; ``None`` reproduces the historical
hardcoded rendering exactly, so existing callers never change behavior.

Color precedence when a style is supplied:

1. explicit ``series_colors`` (hex strings, applied per series index),
2. the named :func:`chart_color_cycle`,
3. the brand palette accents derived from the chart's active ``Palette``
   (the ``"brand"`` cycle).
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

__all__ = ["ChartStyle", "chart_color_cycle", "highres_style"]

# The default brand accent cycle: the six palette accents in the order the
# line chart has always cycled them.
_BRAND_CYCLE = [
    "#2563EB",  # palette.blue
    "#D97706",  # palette.amber
    "#1B2A4A",  # palette.navy
    "#475569",  # palette.slate
    "#1D4ED8",  # palette.accent_blue_dark
    "#334155",  # palette.text_mid
]

# Okabe-Ito colorblind-safe qualitative palette.
_COLORBLIND_CYCLE = [
    "#E69F00",  # orange
    "#56B4E9",  # sky blue
    "#009E73",  # bluish green
    "#F0E442",  # yellow
    "#0072B2",  # blue
    "#D55E00",  # vermillion
    "#CC79A7",  # reddish purple
    "#000000",  # black
]

# Slate ramp, dark to light.
_MONO_CYCLE = ["#0F172A", "#334155", "#475569", "#64748B", "#94A3B8", "#CBD5E1"]

# Amber / red family for warm-toned reports.
_WARM_CYCLE = ["#D97706", "#B91C1C", "#F59E0B", "#EA580C", "#DC2626", "#92400E"]

_CYCLES: dict[str, list[str]] = {
    "brand": _BRAND_CYCLE,
    "colorblind": _COLORBLIND_CYCLE,
    "mono": _MONO_CYCLE,
    "warm": _WARM_CYCLE,
}


@dataclass(frozen=True, kw_only=True)
class ChartStyle:
    """Rendering knobs for a chart function.

    Field defaults equal the library's historical hardcoded rendering, so
    ``ChartStyle()`` and ``style=None`` agree wherever a chart has a single
    hardcoded value. All fields are keyword-only.

    * ``dpi`` — raster resolution for PNG embedding and ``save_to`` output.
    * ``series_colors`` — explicit hex colors, applied per series index;
      overrides ``cycle``.
    * ``cycle`` — named :func:`chart_color_cycle`; ``"brand"`` resolves
      against the chart's active palette.
    * ``title`` / ``label`` / ``tick`` / ``annotation`` — font sizes (pt).
    * ``grid`` / ``grid_style`` / ``grid_alpha`` — background grid.
    * ``legend`` / ``legend_position`` — legend visibility and ``loc``.
    * ``marker`` — ``None`` keeps the per-series marker cycle; ``"none"``
      draws bare lines; any other value is used for every series.
    * ``line_width`` — line weight for series lines.
    * ``bar_edge`` — bar outlines (``False`` drops the edge color).
    * ``vector`` — embed a vector
      :class:`reportlab.graphics.shapes.Drawing` (SVG → svglib) instead of
      a PNG raster; degrades to PNG when svglib is unavailable.
    * ``facecolor`` — figure background color.
    """

    dpi: int = 150
    series_colors: Sequence[str] | None = None
    cycle: str = "brand"
    title: float = 11
    label: float = 9
    tick: float = 9
    annotation: float = 7.5
    grid: bool = True
    grid_style: str = "--"
    grid_alpha: float = 0.4
    legend: bool = True
    legend_position: str = "best"
    marker: str | None = None
    line_width: float = 1.5
    bar_edge: bool = True
    vector: bool = False
    facecolor: str = "white"


def chart_color_cycle(name: str) -> list[str]:
    """Return the named chart color cycle as hex strings.

    Names: ``"brand"`` (the default palette's six accents), ``"colorblind"``
    (Okabe-Ito), ``"mono"`` (slate ramp), ``"warm"`` (amber/red family).
    Raises :class:`ValueError` for an unknown name.
    """
    try:
        return list(_CYCLES[name])
    except KeyError:
        valid = ", ".join(sorted(_CYCLES))
        raise ValueError(
            f"unknown chart color cycle {name!r}; expected one of: {valid}"
        ) from None


def highres_style(dpi: int = 300) -> ChartStyle:
    """Return a :class:`ChartStyle` at higher raster resolution.

    Convenience preset for print-quality charts; every other knob keeps its
    default. (Vector output is a flag on :class:`ChartStyle`, not a preset.)
    """
    return ChartStyle(dpi=dpi)
