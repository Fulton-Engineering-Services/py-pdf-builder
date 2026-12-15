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

"""Matplotlib chart helpers that return ReportLab :class:`Image` flowables.

The helpers below cover the chart shapes needed for structured PDF reports:

* :func:`bar_chart` — single-series bar (e.g. tokens/sec per kv level for
  one model on one instance).
* :func:`grouped_bar_chart` — multi-series bars
  (instance × kv-level / quantization comparison).
* :func:`line_chart` — multi-series line (throughput vs. context length).
* :func:`heatmap` — matrix view (instance × model fits/perf grid).

All helpers honour the brand palette, default to ``layout.frame_width``,
and return either an :class:`reportlab.platypus.Image` (when matplotlib is
available) or a small text-fallback :class:`reportlab.platypus.Paragraph`
(when it is not). This keeps reports importable on minimal environments.

Each chart is also paired with :func:`register_chart_anchor` for callers
that want a TOC "Figures" entry — it returns a
:class:`reporting.flowables.FigureAnchor` flowable that can be prepended
to the chart in the story.
"""

from __future__ import annotations

from ._internals import register_chart_anchor
from .bar import bar_chart, grouped_bar_chart
from .gantt import gantt_chart
from .heatmap import heatmap
from .line import line_chart
from .timeline import multi_panel_timeline

__all__ = [
    "bar_chart",
    "gantt_chart",
    "grouped_bar_chart",
    "heatmap",
    "line_chart",
    "multi_panel_timeline",
    "register_chart_anchor",
]
