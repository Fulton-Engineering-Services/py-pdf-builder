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

"""Integration smoke test for :func:`build_single_markdown_pdf`."""

from __future__ import annotations

from pathlib import Path

from fes_pdf_builder.reports.single_markdown import SingleMdConfig, build_single_markdown_pdf

FIXTURES = Path(__file__).parent.parent / "fixtures"


def test_build_single_markdown_writes_pdf(tmp_path: Path) -> None:
    out = build_single_markdown_pdf(
        SingleMdConfig(
            out_path=tmp_path / "sample.pdf",
            source_path=FIXTURES / "sample.md",
            doc_title="Sample Report",
            doc_subject="Test",
            doc_author="FES Test Suite",
            doc_creator="fes-pdf-builder tests",
            brand_line="FULTON ENGINEERING SERVICES LLC",
            title_lines=["Sample Report"],
            subtitle_lines=["Integration test"],
        )
    )
    assert out.exists()
    assert out.stat().st_size > 2048


def test_build_single_markdown_is_pdf_bytes(tmp_path: Path) -> None:
    out = build_single_markdown_pdf(
        SingleMdConfig(
            out_path=tmp_path / "check.pdf",
            source_path=FIXTURES / "minimal.md",
            doc_title="Minimal",
            doc_subject="Test",
            doc_author="FES",
            doc_creator="test",
            brand_line="FES",
            title_lines=["Minimal"],
            subtitle_lines=[],
        )
    )
    assert out.read_bytes()[:4] == b"%PDF"


def test_build_single_markdown_with_cover_footer_line(tmp_path: Path) -> None:
    out = build_single_markdown_pdf(
        SingleMdConfig(
            out_path=tmp_path / "confidential.pdf",
            source_path=FIXTURES / "minimal.md",
            doc_title="Confidential",
            doc_subject="Test",
            doc_author="FES",
            doc_creator="test",
            brand_line="FES",
            title_lines=["Confidential Report"],
            subtitle_lines=[],
            cover_footer_line="Confidential — Internal Use",
        )
    )
    assert out.exists()
    assert out.stat().st_size > 1024


def test_build_single_markdown_empty_cover_footer_line(tmp_path: Path) -> None:
    out = build_single_markdown_pdf(
        SingleMdConfig(
            out_path=tmp_path / "no_footer.pdf",
            source_path=FIXTURES / "minimal.md",
            doc_title="No Footer",
            doc_subject="Test",
            doc_author="FES",
            doc_creator="test",
            brand_line="FES",
            title_lines=["No Footer"],
            subtitle_lines=[],
            cover_footer_line="",  # should not crash
        )
    )
    assert out.exists()


def _resolver_doc(tmp_path: Path) -> Path:
    """A two-chapter document whose body links to a glossary heading."""
    source = tmp_path / "resolver.md"
    source.write_text(
        "\n".join(
            [
                "# Resolver Test",
                "",
                "Lead prose with no links.",
                "",
                "## Chapters",
                "",
                "Jump to [the entry](#the-entry) for details.",
                "",
                "## Glossary",
                "",
                "#### the entry",
                "",
                "The definition text.",
            ]
        ),
        encoding="utf-8",
    )
    return source


def _link_dest_pages(out: Path, marker: str) -> tuple[int, list[int]]:
    """The page containing ``marker`` and the page numbers its /Link
    annotations resolve to.

    ReportLab writes internal-link destinations as resolved indirect
    objects, not name strings, so the behavioral check is where the
    annotation actually points.
    """
    from pypdf import PdfReader
    from pypdf.generic import ArrayObject, IndirectObject

    reader = PdfReader(out)
    source_page: int | None = None
    for i, page in enumerate(reader.pages):
        if marker in (page.extract_text() or ""):
            source_page = i
            break
    assert source_page is not None, f"marker {marker!r} not found on any page"

    def _resolve(dest: object) -> int | None:
        if isinstance(dest, str):
            try:
                return reader.get_destination_page_number(dest)  # type: ignore[arg-type]
            except Exception:
                return None
        if isinstance(dest, ArrayObject) and len(dest) > 0:
            ref = dest[0]
            if isinstance(ref, IndirectObject):
                for i, page in enumerate(reader.pages):
                    ir = page.indirect_reference
                    if ir is not None and ir.idnum == ref.idnum:
                        return i
        return None

    dest_pages: list[int] = []
    annots = reader.pages[source_page].get("/Annots") or []
    for annot in annots:
        obj = annot.get_object()
        if obj.get("/Subtype") != "/Link":
            continue
        dest = obj.get("/Dest")
        if dest is None:
            continue
        page_num = _resolve(dest)
        if page_num is not None:
            dest_pages.append(page_num)
    return source_page, dest_pages


def test_link_resolver_makes_internal_link_navigable(tmp_path: Path) -> None:
    """A resolver mapping ``#fragment`` to a heading key renders a
    clickable internal link annotation targeting that destination."""
    out = build_single_markdown_pdf(
        SingleMdConfig(
            out_path=tmp_path / "resolved.pdf",
            source_path=_resolver_doc(tmp_path),
            doc_title="Resolver Test",
            doc_subject="Test",
            doc_author="FES",
            doc_creator="test",
            brand_line="FES",
            title_lines=["Resolver Test"],
            subtitle_lines=[],
            link_resolver=lambda url: "sec__glossary__the-entry" if url == "#the-entry" else None,
        )
    )
    _, dest_pages = _link_dest_pages(out, "Jump to")
    assert dest_pages, "body link rendered no navigable annotation"
    # The link must land on the glossary page, where the heading lives.
    glossary_page, _ = _link_dest_pages(out, "The definition text")
    assert glossary_page in dest_pages


def test_internal_link_without_resolver_degrades_to_text(tmp_path: Path) -> None:
    """Without a resolver the same ``#fragment`` link renders as display
    text only — no annotation targets the heading destination."""
    out = build_single_markdown_pdf(
        SingleMdConfig(
            out_path=tmp_path / "unresolved.pdf",
            source_path=_resolver_doc(tmp_path),
            doc_title="Resolver Test",
            doc_subject="Test",
            doc_author="FES",
            doc_creator="test",
            brand_line="FES",
            title_lines=["Resolver Test"],
            subtitle_lines=[],
        )
    )
    _, dest_pages = _link_dest_pages(out, "Jump to")
    assert dest_pages == [], "unresolved link leaked a navigable annotation"
