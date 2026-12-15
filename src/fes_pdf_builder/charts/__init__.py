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

"""Matplotlib chart helpers that return ReportLab flowables.

The helpers below cover the chart shapes needed for structured PDF reports:

* :func:`bar_chart` — single-series bar (e.g. tokens/sec per kv level for
  one model on one instance).
* :func:`grouped_bar_chart` — multi-series bars
  (instance × kv-level / quantization comparison).
* :func:`horizontal_bar_chart` — bars reading top-to-bottom, value labels
  at each bar's end (percentile comparisons per arm).
* :func:`stacked_bar_chart` — categorical stacking (segment composition).
* :func:`line_chart` — multi-series line (throughput vs. context length);
  accepts ``datetime`` x values.
* :func:`area_chart` — filled areas, overlaid or stacked.
* :func:`scatter_chart` — markers only, per-series color/marker.
* :func:`heatmap` — matrix view (instance × model fits/perf grid).
* :func:`gantt_chart` / :func:`multi_panel_timeline` — phase timing, with
  parameterized ``status_colors``.

All helpers honour the brand palette, default to ``layout.frame_width``,
and return either a ReportLab flowable — :class:`reportlab.platypus.Image`
or, with ``style.vector`` and svglib installed, a vector
:class:`reportlab.graphics.shapes.Drawing` — or a small text-fallback
:class:`reportlab.platypus.Paragraph` when matplotlib is not available.
This keeps reports importable on minimal environments.

Rendering is controlled by :class:`~fes_pdf_builder.charts.style.ChartStyle`
(``style=None`` reproduces the historical hardcoded rendering exactly);
``save_to`` writes the rendered chart (PNG or SVG) beside the PDF.
Reference overlays use :class:`~fes_pdf_builder.charts.refs.HLine`,
:class:`~fes_pdf_builder.charts.refs.VLine`, and
:class:`~fes_pdf_builder.charts.refs.VSpan`. Counter transforms live in
:mod:`~fes_pdf_builder.charts.transforms`; :func:`register_unicode_fonts`
fixes glyph coverage for chassis styles.

Each chart is also paired with :func:`register_chart_anchor` for callers
that want a TOC "Figures" entry — it returns a
:class:`reporting.flowables.FigureAnchor` flowable that can be prepended
to the chart in the story.
"""

from __future__ import annotations

from ._internals import default_status_colors, register_chart_anchor
from .area import area_chart
from .bar import bar_chart, grouped_bar_chart, horizontal_bar_chart, stacked_bar_chart
from .fonts import register_unicode_fonts
from .gantt import gantt_chart
from .heatmap import heatmap
from .line import line_chart
from .refs import HLine, VLine, VSpan
from .scatter import scatter_chart
from .style import ChartStyle, chart_color_cycle, highres_style
from .timeline import multi_panel_timeline
from .transforms import counter_delta_rate, counter_increments

__all__ = [
    "ChartStyle",
    "HLine",
    "VLine",
    "VSpan",
    "area_chart",
    "bar_chart",
    "chart_color_cycle",
    "counter_delta_rate",
    "counter_increments",
    "default_status_colors",
    "gantt_chart",
    "grouped_bar_chart",
    "heatmap",
    "highres_style",
    "horizontal_bar_chart",
    "line_chart",
    "multi_panel_timeline",
    "register_chart_anchor",
    "register_unicode_fonts",
    "scatter_chart",
    "stacked_bar_chart",
]
