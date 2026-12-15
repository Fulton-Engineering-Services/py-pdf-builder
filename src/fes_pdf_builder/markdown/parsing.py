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

"""Markdown grammar, heading helpers, and the section-line parser."""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence

from reportlab.platypus import HRFlowable, Spacer

from ..blocks import make_code_block, make_md_table
from ..branding import Palette, default_palette
from ..flowables import BookmarkAnchor
from ..text import fmt, safe_para
from ..toc import FigureRegistry

# ─── Helpers (private) ───────────────────────────────────────────────────────


def _heading_to_title(raw: str) -> str:
    """Strip inline markdown markers from a heading so it reads naturally
    in the figure TOC.

    Headings frequently contain backticks (``"## How `llama.cpp` loads ..."``)
    and occasional bold / italic emphasis. The figure-TOC label is rendered
    as plain XML-escaped text, so any leftover markdown syntax shows up
    literally. This helper unwraps the four common inline markers without
    depending on the full :func:`reporting.text.fmt` pipeline (which would
    return XML markup we'd then have to unescape).
    """
    out = raw.strip()
    out = re.sub(r"`([^`]+)`", r"\1", out)
    out = re.sub(r"\*\*\*(.+?)\*\*\*", r"\1", out)
    out = re.sub(r"\*\*(.+?)\*\*", r"\1", out)
    out = re.sub(r"__(.+?)__", r"\1", out)
    out = re.sub(r"(?<!\*)\*(?!\*)([^*\n]+?)\*(?!\*)", r"\1", out)
    out = re.sub(r"(?<![a-zA-Z0-9_])_([^_\n]+?)_(?![a-zA-Z0-9_])", r"\1", out)
    return out


def slugify_heading(raw: str) -> str:
    """Convert a heading to a GitHub-flavoured-markdown style slug.

    Used to produce the trailing component of a heading-level PDF anchor
    key (``<chapter_anchor>__<slug>``). The rules mirror what GitHub
    applies to ``#fragment`` references in rendered markdown: strip
    inline markup, lowercase, drop everything outside ``[a-z0-9 -]``,
    convert whitespace to hyphens, and collapse runs.

    The resulting slug is intentionally lossy and stable — two headings
    with the same prose content collide on purpose, matching the source
    markdown's behaviour. Callers who need uniqueness across an entire
    document should pair the slug with a chapter prefix.
    """
    out = _heading_to_title(raw).lower()
    out = re.sub(r"[^a-z0-9\s-]", "", out)
    out = re.sub(r"\s+", "-", out).strip("-")
    out = re.sub(r"-{2,}", "-", out)
    return out


# ─── Markdown grammar regexes (private) ──────────────────────────────────────


_H1_RE = re.compile(r"^# (.+)$")
_H2_RE = re.compile(r"^## (.+)$")
_H3_RE = re.compile(r"^### (.+)$")
_H4_RE = re.compile(r"^#### (.+)$")
_FENCE_RE = re.compile(r"^```(\w*)$")
_FENCE_CLOSE = re.compile(r"^```\s*$")
_HR_RE = re.compile(r"^[-*_]{3,}\s*$")
_BULLET_RE = re.compile(r"^([-*+]|\d+\.) (.+)$")
_INDENT_BULLET = re.compile(r"^  ([-*+]) (.+)$")
_TABLE_ROW = re.compile(r"^\|(.+)\|$")
_TABLE_SEP = re.compile(r"^\|[\s\-:|]+\|$")
_MATH_OPEN = re.compile(r"^\\\[$")
_MATH_CLOSE = re.compile(r"^\\\]$")
_MATH_CLOSE_DOLLAR = re.compile(r"^\$\$$")
# Latex-mode display-math openers: a line starting with ``\[`` or ``$$``
# opens a display block. Single-line forms (``\[ x \]``, ``$$ x $$``) are
# recognised too, so a one-line equation never swallows the lines after it.
_MATH_DISPLAY_OPEN = re.compile(r"^(\\\[|\$\$)\s*(.*)$")


# ─── Section parser ──────────────────────────────────────────────────────────


def parse_section_lines(
    lines: Sequence[str],
    styles: dict,
    *,
    is_sidebar: bool = False,
    figures: FigureRegistry | None = None,
    chapter_title_for_figures: str = "",
    diagram_renderer: Callable[..., list] | None = None,
    math_renderer: Callable[[str, dict], object] | None = None,
    palette: Palette | None = None,
    chapter_anchor: str = "",
    link_resolver: Callable[[str], str | None] | None = None,
    math_mode: str = "legacy",
) -> list:
    """Parse a list of markdown source lines into a list of flowables.

    Args:
        lines: Raw lines to parse (no trailing newlines required).
        styles: Style dict from :func:`reporting.styles.make_styles`.
        is_sidebar: When ``True``, suppress block-level constructs that
            don't belong inside a sidebar (headings, math, tables) and use
            sidebar-specific paragraph styles.
        figures: Optional :class:`FigureRegistry` for diagram registration.
            Required when ``diagram_renderer`` is provided.
        chapter_title_for_figures: Display name passed to the diagram
            renderer for the TOC's Figures section.
        diagram_renderer: Optional callable
            ``(mermaid_text, styles, *, title="") -> list[Flowable]``. Use
            :func:`reporting.diagrams.mermaid.make_diagram_box` (curried
            with the registry/chapter title/etc.) here. The parser passes
            the most recent ``##``/``###``/``####`` heading text as
            ``title=`` so the figure's TOC entry reads
            ``Figure N \u00b7 Type \u00b7 <heading>``.
        math_renderer: Optional callable
            ``(latex_text, styles) -> Flowable``. Use
            :func:`reporting.diagrams.math.make_math_block` (legacy) or
            :func:`reporting.diagrams.math_latex.make_math_block_latex`
            (latex mode) here.
        palette: Brand palette (only used by the HR rule colour).
        chapter_anchor: PDF anchor key of the surrounding chapter
            (e.g. ``"kv_cache"``). When non-empty (and not in sidebar
            mode) every H2/H3/H4 emits a :class:`BookmarkAnchor` whose
            key is ``"<chapter_anchor>__<slugify_heading(text)>"``, so
            cross-references like ``[X](#some-heading)`` and
            ``[X](kv-cache.md#some-heading)`` resolve to the right
            destination at render time.
        link_resolver: Optional callable forwarded to every :func:`fmt`
            call. Lets the caller turn ``[text](relative.md)`` and
            ``[text](#fragment)`` markdown links into clickable
            internal PDF anchors. See :func:`reporting.text.fmt` for
            the contract.
        math_mode: ``"legacy"`` (default) or ``"latex"``. Latex mode
            enables ``$$...$$`` display blocks, recognises single-line
            ``\\[ ... \\]`` / ``$$ ... $$`` equations, keeps fenced code
            protected from math detection, and passes ``math_mode``
            through to every inline-:func:`fmt` call.
    """
    palette = palette or default_palette()
    latex_mode = math_mode == "latex"
    flowables: list = []
    para_lines: list[str] = []
    bullet_items: list[tuple[int, str]] = []
    in_numbered = False
    last_heading: str = ""
    seen_heading_keys: set[str] = set()

    def emit_heading_anchor(raw_heading: str) -> None:
        """Append a :class:`BookmarkAnchor` for an H2/H3/H4 if one is warranted.

        Skipped inside sidebars (where headings are also suppressed),
        when no ``chapter_anchor`` was supplied, or when the slug
        collapses to empty. Duplicate slugs within the same chapter are
        de-duplicated to avoid two headings binding to the same PDF
        destination key — first occurrence wins, matching how viewers
        typically handle ambiguous ``#fragment`` references.
        """
        if is_sidebar or not chapter_anchor:
            return
        slug = slugify_heading(raw_heading)
        if not slug:
            return
        key = f"{chapter_anchor}__{slug}"
        if key in seen_heading_keys:
            return
        seen_heading_keys.add(key)
        flowables.append(BookmarkAnchor(key))

    def flush_para() -> None:
        if para_lines:
            text = " ".join(para_lines).strip()
            if text:
                st = styles["sidebar_body"] if is_sidebar else styles["body"]
                flowables.append(
                    safe_para(fmt(text, link_resolver=link_resolver, math_mode=math_mode), st)
                )
            para_lines.clear()

    def flush_bullets() -> None:
        if bullet_items:
            for indent, btext in bullet_items:
                marker = "•" if not in_numbered else "·"
                if is_sidebar:
                    st = styles["sidebar_bullet"]
                elif indent > 0:
                    st = styles["bullet2"]
                else:
                    st = styles["bullet"]
                flowables.append(
                    safe_para(
                        f"{marker}  {fmt(btext, link_resolver=link_resolver, math_mode=math_mode)}",
                        st,
                    )
                )
            bullet_items.clear()

    i = 0
    n = len(lines)
    while i < n:
        raw = lines[i]
        line = raw.rstrip()

        if _HR_RE.match(line):
            flush_para()
            flush_bullets()
            if not is_sidebar:
                flowables.append(
                    HRFlowable(
                        width="100%",
                        thickness=0.5,
                        color=palette.slate_mid,
                        spaceBefore=6,
                        spaceAfter=6,
                    )
                )
            i += 1
            continue

        if m := _H2_RE.match(line):
            flush_para()
            flush_bullets()
            if not is_sidebar:
                emit_heading_anchor(m.group(1))
                flowables.append(
                    safe_para(
                        fmt(m.group(1), link_resolver=link_resolver, math_mode=math_mode),
                        styles["h2"],
                    )
                )
                last_heading = _heading_to_title(m.group(1))
            i += 1
            continue

        if m := _H3_RE.match(line):
            flush_para()
            flush_bullets()
            if not is_sidebar:
                emit_heading_anchor(m.group(1))
                flowables.append(
                    safe_para(
                        fmt(m.group(1), link_resolver=link_resolver, math_mode=math_mode),
                        styles["h3"],
                    )
                )
                last_heading = _heading_to_title(m.group(1))
            i += 1
            continue

        if m := _H4_RE.match(line):
            flush_para()
            flush_bullets()
            if not is_sidebar:
                emit_heading_anchor(m.group(1))
                flowables.append(
                    safe_para(
                        fmt(m.group(1), link_resolver=link_resolver, math_mode=math_mode),
                        styles["h4"],
                    )
                )
                last_heading = _heading_to_title(m.group(1))
            i += 1
            continue

        # Math display block \[ ... \]  (and $$ ... $$ in latex mode)
        latex_open = _MATH_DISPLAY_OPEN.match(line) if latex_mode else None
        legacy_open = _MATH_OPEN.match(line) if not latex_mode else None
        if legacy_open:
            # Legacy behaviour, preserved exactly: a line that is exactly
            # ``\[`` opens a block; everything until a line that is exactly
            # ``\]`` becomes the formula.
            flush_para()
            flush_bullets()
            math_lines: list[str] = []
            i += 1
            while i < n and not _MATH_CLOSE.match(lines[i].rstrip()):
                math_lines.append(lines[i])
                i += 1
            if not is_sidebar and math_renderer is not None:
                flowables.append(math_renderer("\n".join(math_lines), styles))
            i += 1
            continue
        if latex_open:
            open_delim = latex_open.group(1)
            rest = latex_open.group(2).strip()
            if open_delim.startswith("\\"):
                close_re = _MATH_CLOSE
                closer = "\\]"
            else:
                close_re = _MATH_CLOSE_DOLLAR
                closer = "$$"

            # Single-line form: $$ x $$ or \[ x \]
            single = ""
            if rest.endswith(closer) and rest[: -len(closer)].strip():
                single = rest[: -len(closer)].strip()

            flush_para()
            flush_bullets()
            if single:
                if not is_sidebar and math_renderer is not None:
                    flowables.append(math_renderer(single, styles))
                i += 1
                continue

            math_lines = [rest] if rest else []
            i += 1
            while i < n and not close_re.match(lines[i].rstrip()):
                math_lines.append(lines[i])
                i += 1
            if not is_sidebar and math_renderer is not None:
                flowables.append(math_renderer("\n".join(math_lines), styles))
            i += 1
            continue

        # Code fence
        if m := _FENCE_RE.match(line):
            flush_para()
            flush_bullets()
            lang = m.group(1).lower()
            code_lines: list[str] = []
            i += 1
            while i < n and not (
                _FENCE_CLOSE.match(lines[i].rstrip()) or lines[i].strip() == "```"
            ):
                code_lines.append(lines[i])
                i += 1
            code_text = "\n".join(code_lines)
            if lang == "mermaid" and diagram_renderer is not None:
                flowables.extend(diagram_renderer(code_text, styles, title=last_heading))
            elif code_text.strip():
                flowables.append(make_code_block(code_text, lang, styles))
            i += 1
            continue

        # Markdown table
        if _TABLE_ROW.match(line) and i + 1 < n and _TABLE_SEP.match(lines[i + 1].strip()):
            flush_para()
            flush_bullets()
            rows: list[list[str]] = []
            hdr_parts = [c.strip() for c in line.strip("|").split("|")]
            rows.append(hdr_parts)
            i += 2
            while i < n and _TABLE_ROW.match(lines[i].rstrip()):
                parts = [c.strip() for c in lines[i].strip("|").split("|")]
                rows.append(parts)
                i += 1
            if not is_sidebar:
                tbl = make_md_table(rows, styles)
                if tbl:
                    flowables.append(Spacer(1, 4))
                    flowables.append(tbl)
                    flowables.append(Spacer(1, 4))
            continue

        # Bullet / numbered list
        if m := _BULLET_RE.match(line):
            flush_para()
            marker = m.group(1)
            in_numbered = bool(re.match(r"\d+\.", marker))
            btext = m.group(2)
            bullet_items.append((0, btext))
            i += 1
            while i < n:
                next_raw = lines[i]
                if m2 := _INDENT_BULLET.match(next_raw):
                    bullet_items.append((1, m2.group(2)))
                    i += 1
                elif re.match(r"^  \S", next_raw) and bullet_items:
                    idx, prev = bullet_items[-1]
                    bullet_items[-1] = (idx, prev + " " + next_raw.strip())
                    i += 1
                elif m3 := _BULLET_RE.match(next_raw):
                    in_numbered = bool(re.match(r"\d+\.", m3.group(1)))
                    bullet_items.append((0, m3.group(2)))
                    i += 1
                else:
                    break
            flush_bullets()
            continue

        if m := _INDENT_BULLET.match(line):
            flush_para()
            bullet_items.append((1, m.group(2)))
            i += 1
            continue

        if not line.strip():
            flush_para()
            flush_bullets()
            i += 1
            continue

        if _H1_RE.match(line):
            # H1 is consumed as the chapter title; the body never repeats it.
            flush_para()
            flush_bullets()
            i += 1
            continue

        para_lines.append(line.strip())
        i += 1

    flush_para()
    flush_bullets()
    return flowables
