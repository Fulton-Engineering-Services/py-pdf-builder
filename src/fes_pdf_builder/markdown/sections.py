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

"""File-level drivers: chapter assembly and H2 section splitting."""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from reportlab.platypus import HRFlowable, Paragraph, Spacer

from ..blocks import make_sidebar
from ..branding import Palette, default_palette
from ..flowables import ChapterAnchor, HeaderState
from ..text import esc, fmt
from ..toc import FigureRegistry
from .config import MarkdownConfig
from .parsing import _H1_RE, _H2_RE, _heading_to_title, parse_section_lines, slugify_heading

# ─── File-level driver ──────────────────────────────────────────────────────


def parse_md_file(
    filepath: Path,
    styles: dict,
    *,
    chapter_label: str,
    chapter_title: str,
    state: HeaderState,
    config: MarkdownConfig | None = None,
    anchor: str = "",
    outline_level: int = 1,
    figures: FigureRegistry | None = None,
    diagram_renderer: Callable[[str, dict], list] | None = None,
    math_renderer: Callable[[str, dict], object] | None = None,
    palette: Palette | None = None,
    link_resolver: Callable[[str], str | None] | None = None,
    math_mode: str = "legacy",
) -> list:
    """Parse a full markdown file into a chapter's worth of flowables.

    Produces a standard chapter shape:

    1. :class:`ChapterAnchor` (registers TOC destination + outline entry)
    2. Chapter label + title + accent rule + lead paragraph
    3. Body content (parsed via :func:`parse_section_lines`)
    4. Optional sidebar (folded from the configured sidebar heading)
    5. Optional Further Reading numbered list

    The chapter's resolved ``anchor`` (or ``filepath.stem`` if blank)
    is also passed down to :func:`parse_section_lines` as
    ``chapter_anchor`` so every H2/H3/H4 emits a
    :class:`BookmarkAnchor` whose key is
    ``"<chapter_anchor>__<slugify_heading(text)>"`` — the destination
    for ``[X](#fragment)`` and ``[X](other.md#fragment)``
    cross-references resolved by ``link_resolver``.
    """
    config = config or MarkdownConfig()
    palette = palette or default_palette()
    chapter_anchor = anchor or filepath.stem

    text = filepath.read_text(encoding="utf-8")
    lines = text.split("\n")

    normal_lines: list[str] = []
    sidebar_lines: list[str] = []
    fr_lines: list[str] = []
    mode = "normal"

    for line in lines:
        stripped = line.rstrip()
        if config.sidebar_heading_re is not None and config.sidebar_heading_re.match(stripped):
            mode = "sidebar"
            continue
        if (
            config.further_reading_heading_re is not None
            and config.further_reading_heading_re.match(stripped)
        ):
            mode = "fr"
            continue
        if _H2_RE.match(stripped) and mode in ("sidebar", "fr"):
            mode = "normal"
        if mode == "normal":
            normal_lines.append(line)
        elif mode == "sidebar":
            sidebar_lines.append(line)
        elif mode == "fr":
            fr_lines.append(line)

    lead_text = ""
    body_start = 0
    clean = [ln.rstrip() for ln in normal_lines]
    for idx, ln in enumerate(clean):
        if ln.startswith("# "):
            body_start = idx + 1
            continue
        if (
            body_start > 0
            and ln.strip()
            and not ln.startswith("#")
            and not ln.startswith("```")
            and not ln.startswith("---")
        ):
            lead_lines: list[str] = []
            j = idx
            while j < len(clean) and clean[j].strip() and not clean[j].startswith("#"):
                lead_lines.append(clean[j])
                j += 1
            lead_text = " ".join(lead_lines)
            body_start = j
            break

    flowables: list = [
        ChapterAnchor(chapter_anchor, chapter_title, state=state, level=outline_level),
        Paragraph(esc(chapter_label), styles["chap_label"]),
        Paragraph(esc(chapter_title), styles["chap_title"]),
        HRFlowable(
            width="100%",
            thickness=2,
            color=palette.blue,
            spaceBefore=2,
            spaceAfter=10,
        ),
    ]
    if lead_text.strip():
        flowables.append(
            Paragraph(
                fmt(lead_text, link_resolver=link_resolver, math_mode=math_mode),
                styles["chap_lead"],
            )
        )

    body_lines = normal_lines[body_start:]
    flowables.extend(
        parse_section_lines(
            body_lines,
            styles,
            figures=figures,
            chapter_title_for_figures=chapter_title,
            diagram_renderer=diagram_renderer,
            math_renderer=math_renderer,
            palette=palette,
            chapter_anchor=chapter_anchor,
            link_resolver=link_resolver,
            math_mode=math_mode,
        )
    )

    if sidebar_lines:
        sb_flowables = parse_section_lines(
            sidebar_lines,
            styles,
            is_sidebar=True,
            figures=figures,
            chapter_title_for_figures=chapter_title,
            diagram_renderer=diagram_renderer,
            math_renderer=math_renderer,
            palette=palette,
            chapter_anchor=chapter_anchor,
            link_resolver=link_resolver,
            math_mode=math_mode,
        )
        if sb_flowables:
            flowables.append(Spacer(1, 10))
            flowables.append(
                make_sidebar(
                    config.sidebar_title,
                    sb_flowables,
                    styles,
                    title_prefix=config.sidebar_prefix,
                    palette=palette,
                )
            )

    if fr_lines:
        flowables.append(Paragraph("Further Reading", styles["fr_title"]))
        items: list[str] = []
        current: str | None = None
        for ln in fr_lines:
            ln = ln.rstrip()
            if not ln.strip():
                continue
            if m := re.match(r"^\d+\. (.+)$", ln):
                if current is not None:
                    items.append(current)
                current = m.group(1)
            elif current is not None and re.match(r"^\s+", ln):
                current += " " + ln.strip()
            elif ln.startswith("- ") or ln.startswith("* "):
                if current is not None:
                    items.append(current)
                current = ln[2:].strip()
        if current:
            items.append(current)
        for idx, item in enumerate(items, 1):
            flowables.append(
                Paragraph(
                    f"{idx}.  {fmt(item, link_resolver=link_resolver, math_mode=math_mode)}",
                    styles["fr_item"],
                )
            )

    return flowables


# ─── H2-section splitter ─────────────────────────────────────────────────────


@dataclass(frozen=True)
class MdH2Section:
    """One H2-delimited section of a markdown document.

    Attributes:
        title: Display title (inline markers stripped via
            :func:`_heading_to_title`).
        raw_title: Original H2 text after stripping the ``## `` prefix.
        lines: Body lines that follow the H2 heading, up to (but not
            including) the next H2 or end-of-file.
        anchor_slug: URL / PDF anchor slug derived from ``raw_title``
            via :func:`slugify_heading`.
    """

    title: str
    raw_title: str
    lines: list[str] = field(default_factory=list)
    anchor_slug: str = ""


def split_md_by_h2(
    filepath: Path,
) -> tuple[str, list[str], list[MdH2Section]]:
    """Split a markdown file into its H1 title, lead prose, and H2 sections.

    Reads ``filepath`` and returns a 3-tuple:

    * ``h1_title`` — the text of the first ``# Heading`` line (or ``""``
      if none is found).
    * ``lead_lines`` — raw lines between the H1 and the first H2 (or all
      lines when there are no H2 headings).
    * ``sections`` — one :class:`MdH2Section` per ``## Heading`` found in
      the document, in source order.  Each section's ``lines`` list
      contains the raw body lines that follow the heading up to (but not
      including) the next ``## Heading`` or end-of-file.

    The function preserves every line as-is (no stripping beyond what is
    needed to detect heading markers) so that
    :func:`parse_section_lines` can process the body lines without loss.
    """
    text = filepath.read_text(encoding="utf-8")
    raw_lines: list[str] = text.split("\n")

    h1_title: str = ""
    lead_lines: list[str] = []
    sections: list[MdH2Section] = []

    # State: "pre_h1" → "lead" (after H1 seen) → "section" (inside an H2)
    state = "pre_h1"
    current_raw_title: str = ""
    current_body: list[str] = []

    for line in raw_lines:
        stripped = line.rstrip()

        # H1 — capture title, switch to lead collection
        if m := _H1_RE.match(stripped):
            if state == "pre_h1":
                h1_title = _heading_to_title(m.group(1))
                state = "lead"
            # Extra H1s fall through to the active bucket.
            elif state == "lead":
                lead_lines.append(line)
            else:
                current_body.append(line)
            continue

        # H2 — start a new section; flush the previous one if any
        if m := _H2_RE.match(stripped):
            if state == "section":
                sections.append(
                    MdH2Section(
                        title=_heading_to_title(current_raw_title),
                        raw_title=current_raw_title,
                        lines=current_body,
                        anchor_slug=slugify_heading(current_raw_title),
                    )
                )
            current_raw_title = m.group(1)
            current_body = []
            state = "section"
            continue

        # Body line — route to the active bucket
        if state == "pre_h1":
            pass  # lines before the H1 are discarded
        elif state == "lead":
            lead_lines.append(line)
        else:
            current_body.append(line)

    # Flush the last open section
    if state == "section":
        sections.append(
            MdH2Section(
                title=_heading_to_title(current_raw_title),
                raw_title=current_raw_title,
                lines=current_body,
                anchor_slug=slugify_heading(current_raw_title),
            )
        )

    return h1_title, lead_lines, sections
