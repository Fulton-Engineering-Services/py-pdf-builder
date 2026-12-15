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

"""Parser tunables (:class:`MarkdownConfig`)."""

from __future__ import annotations

import re
from dataclasses import dataclass

# ─── Configuration ───────────────────────────────────────────────────────────


@dataclass(frozen=True)
class MarkdownConfig:
    """Per-call tunables for the markdown parser.

    Defaults:

    * ``sidebar_heading_re`` matches ``## How it shows up in this repo``
      and folds the section into a "Practical Application" sidebar.
    * ``further_reading_heading_re`` matches ``## Further reading`` and
      folds the section into a numbered list.

    Reports that want plain inline rendering can pass an instance with
    both regexes set to ``None``.
    """

    sidebar_heading_re: re.Pattern[str] | None = re.compile(
        r"^## How it shows up in this repo", re.IGNORECASE
    )
    further_reading_heading_re: re.Pattern[str] | None = re.compile(
        r"^## Further reading", re.IGNORECASE
    )
    sidebar_title: str = "Sidebar"
    sidebar_prefix: str = "▸  PRACTICAL APPLICATION"
