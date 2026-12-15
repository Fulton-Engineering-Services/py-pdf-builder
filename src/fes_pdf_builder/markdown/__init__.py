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

"""Markdown → ReportLab flowable parser package.

Re-exports the full public surface of the former single-module parser:
:class:`MarkdownConfig`, :class:`MdH2Section`, :func:`parse_md_file`,
:func:`parse_section_lines`, :func:`slugify_heading`,
:func:`split_md_by_h2`.
"""

from __future__ import annotations

from .config import MarkdownConfig
from .parsing import parse_section_lines, slugify_heading
from .sections import MdH2Section, parse_md_file, split_md_by_h2

__all__ = [
    "MarkdownConfig",
    "MdH2Section",
    "parse_md_file",
    "parse_section_lines",
    "slugify_heading",
    "split_md_by_h2",
]
