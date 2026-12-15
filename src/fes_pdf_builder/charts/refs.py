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

"""Reference-line and event-span overlays for chart axes.

Three small dataclasses describe the overlays the chart helpers accept:

* :class:`HLine` — horizontal reference line (e.g. a window mean).
* :class:`VLine` — vertical treatment/event anchor (e.g. a cutover).
* :class:`VSpan` — shaded vertical window (e.g. a pre/post event study).

:func:`draw_reference_lines` renders any combination onto one matplotlib
axes; the line, area, scatter, and timeline chart helpers call it for their
``hlines`` / ``vlines`` / ``spans`` kwargs.

Coordinates are in the chart's **data space**. On a ``datetime`` x-axis
the chart converts x to ``date2num`` floats before drawing; raw
``datetime`` reference values are normalized to that space automatically
by :func:`draw_reference_lines`, but pre-converting with
``matplotlib.dates.date2num`` is equally valid and keeps caller intent
explicit.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

__all__ = ["HLine", "VLine", "VSpan", "draw_reference_lines"]


@dataclass(frozen=True)
class HLine:
    """Horizontal reference line at ``value`` on the y-axis.

    ``color=None`` uses the chart's reference-line color; ``label`` is
    drawn at the right end of the line.
    """

    value: float | datetime | date
    label: str = ""
    color: str | None = None
    linestyle: str = "--"
    width: float = 1.0


@dataclass(frozen=True)
class VLine:
    """Vertical reference line at ``x`` (data coordinates).

    ``color=None`` uses the chart's reference-line color; ``label`` is
    drawn at the top of the line.
    """

    x: float | datetime | date
    label: str = ""
    color: str | None = None
    linestyle: str = "--"
    width: float = 1.0


@dataclass(frozen=True)
class VSpan:
    """Shaded vertical window from ``start`` to ``end`` (data coordinates).

    ``color=None`` uses the chart's span color; ``label`` is drawn at the
    top center of the span.
    """

    start: float | datetime | date
    end: float | datetime | date
    color: str | None = None
    alpha: float = 0.08
    label: str = ""


def _x_num(ax, value):
    """Normalize a reference x coordinate to the axes' numeric space.

    Charts with a ``datetime`` x-axis convert to ``date2num`` floats before
    drawing, so a raw ``datetime`` reference would sit on the wrong space.
    On date axes matplotlib converts back; on plain numeric axes the value
    passes through untouched.
    """
    if isinstance(value, (datetime, date)):
        import matplotlib.dates as mdates

        try:
            return float(mdates.date2num(value))
        except ValueError:
            return value
    return value


def draw_reference_lines(
    ax,
    *,
    hlines: Sequence[HLine] | None = None,
    vlines: Sequence[VLine] | None = None,
    spans: Sequence[VSpan] | None = None,
    line_color: str,
    span_color: str,
    label_color: str,
    label_size: float,
    label_spans: bool = True,
) -> None:
    """Draw hlines, vlines, and spans on ``ax`` (span shading first).

    Labels use the axes' current data limits, so call this after the data
    artists are drawn. ``label_spans=False`` draws span shading without
    labels (multi-panel charts label their spans once).
    """
    for sp in spans or ():
        ax.axvspan(
            _x_num(ax, sp.start), _x_num(ax, sp.end), color=sp.color or span_color, alpha=sp.alpha
        )
    if label_spans:
        ylim = ax.get_ylim()
        for sp in spans or ():
            if sp.label:
                ax.text(
                    (_x_num(ax, sp.start) + _x_num(ax, sp.end)) / 2.0,
                    ylim[1],
                    sp.label,
                    ha="center",
                    va="top",
                    fontsize=label_size,
                    color=label_color,
                )
    for hl in hlines or ():
        color = hl.color or line_color
        ax.axhline(hl.value, color=color, linestyle=hl.linestyle, linewidth=hl.width)
        if hl.label:
            xlim = ax.get_xlim()
            ax.text(
                xlim[1],
                hl.value,
                hl.label,
                ha="right",
                va="bottom",
                fontsize=label_size,
                color=color,
            )
    for vl in vlines or ():
        color = vl.color or line_color
        ax.axvline(
            _x_num(ax, vl.x), color=color, linestyle=vl.linestyle, linewidth=vl.width
        )
        if vl.label:
            ylim = ax.get_ylim()
            ax.text(
                _x_num(ax, vl.x),
                ylim[1],
                vl.label,
                ha="left",
                va="top",
                fontsize=label_size,
                color=color,
            )
