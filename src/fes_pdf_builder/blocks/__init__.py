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

"""Reusable visual blocks: sidebar, code, math, markdown table, simple table.

Parametrized on a :class:`Layout` so non-letter-size reports work without a
fork. Every helper returns a single ReportLab flowable that can be appended
to a story.

Public functions:

* :func:`make_sidebar` — blue-left-bordered "Practical Application" box.
* :func:`make_code_block` — dark-background code block with optional
  language label.
* :func:`make_image` — embed a raster image (PNG/JPEG/…) as a ReportLab
  flowable, scaling to preserve aspect ratio.
* :func:`make_image_block` — centered, boxed image block with an optional
  caption row.
* :func:`make_md_table` — header-row + zebra-striped data table from
  pre-split markdown rows.
* :func:`make_simple_table` — one-cell-per-cell key/value or comparison
  table for spec-renderers.
* :func:`make_kv_table` — two- or three-column key/value table.
* :func:`interpretation_box` — severity-coloured verdict callout.
* :func:`see_also_block` — italic "See also" cross-chapter footer.
"""

from __future__ import annotations

from .boxes import (
    SEVERITY_HEX,
    VerdictLike,
    interpretation_box,
    make_code_block,
    make_sidebar,
    see_also_block,
    severity_color_hex,
)
from .image_block import make_image_block
from .raster import make_image
from .tables import make_kv_table, make_md_table, make_simple_table

__all__ = [
    "SEVERITY_HEX",
    "VerdictLike",
    "interpretation_box",
    "make_code_block",
    "make_image",
    "make_image_block",
    "make_kv_table",
    "make_md_table",
    "make_sidebar",
    "make_simple_table",
    "see_also_block",
    "severity_color_hex",
]
