# Changelog

All notable changes to `fes-pdf-builder` are documented here.

Format: [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).
Versioning: [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [0.6.0](https://github.com/Fulton-Engineering-Services/py-pdf-builder/compare/v0.5.0...v0.6.0) (2026-12-15)


### Features

* chart fidelity — style system, vector embedding, new chart types, refs, transforms, fonts, status colors, save_to ([#12](https://github.com/Fulton-Engineering-Services/py-pdf-builder/issues/12)) ([e9ca2fb](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/e9ca2fbf87a203757cdc32ca5153b85f07cf07e7))

## [0.5.0](https://github.com/Fulton-Engineering-Services/py-pdf-builder/compare/v0.4.0...v0.5.0) (2026-12-07)


### Features

* add link_resolver passthrough to SingleMdConfig ([#9](https://github.com/Fulton-Engineering-Services/py-pdf-builder/issues/9)) ([4f0da42](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/4f0da425ad4993db6aa30282a1c85bf7498bdebc))

## [0.4.0](https://github.com/Fulton-Engineering-Services/py-pdf-builder/compare/v0.3.0...v0.4.0) (2026-11-10)


### Features

* add .ckrefs.toml codekeeper index references ([723bb9a](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/723bb9af8a5c8d23748be81019ae7feb49af2c40))

## [0.3.0](https://github.com/Fulton-Engineering-Services/py-pdf-builder/compare/v0.2.0...v0.3.0) (2026-09-14)


### Features

* support high-fidelity LaTeX math rendering ([b7c0f28](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/b7c0f28ea543e2008f7b73335c4091f4144bad2b))


### Bug Fixes

* build inline math images to the mathtext layout box ([274e3cd](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/274e3cda8f156fba8fcc944f89d4f184c4321542))
* crop inline math images to the expression for baseline alignment ([7969790](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/7969790a93efad5ad94e7e8d705db94ee65278d2))
* match inline math default to the 10 pt body size ([cc2b628](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/cc2b628bfec71d03f0aa03d44f06943eb4f1ba5a))
* require svglib&gt;=2.2 so the math extra stays cairo-free ([4bbd959](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/4bbd959297919accab9f7d0b94d8453e9988dda1))

## [0.2.0](https://github.com/Fulton-Engineering-Services/py-pdf-builder/compare/v0.1.0...v0.2.0) (2026-08-17)


### Features

* support image embedding in PDF reports ([8aa8eb7](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/8aa8eb782474ae2cfc86ba49752d4e253bd8ff4b))

## 0.1.0 (2026-05-03)


### Bug Fixes

* move dependencies above [project.urls] to fix TOML parse ordering ([ea0d73b](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/ea0d73b3b0a618d4edae6c0b0abc9953974ef273))
* update contact email to contact@fultonengineeringservices.com ([09edd81](https://github.com/Fulton-Engineering-Services/py-pdf-builder/commit/09edd81ab1c50eeaaa757fb0ed11425c213aa3fd))

## [Unreleased]

### Added

- `blocks.make_image` — embed a raster image (PNG/JPEG/…) as a ReportLab
  flowable, preserving aspect ratio and scaling down to fit the frame.
  Accepts a path, raw `bytes`, or a `BytesIO` buffer.
- `blocks.make_image_block` — centered, boxed image block with an optional
  caption row, styled to match the diagram / math blocks.
- SVG images are detected and rasterized via the optional `svglib`
  dependency; without it a clear `ValueError` suggests installing `svglib`
  or rasterizing to PNG/JPEG first.

## [0.1.0] — 2026-04-29

### Added

- Initial release.
- `branding` — `Palette` + `Layout` dataclasses with FES defaults.
- `styles` — `make_styles(palette)` factory producing ~30 named `ParagraphStyle` objects.
- `flowables` — `ChapterAnchor`, `FigureAnchor`, `BookmarkAnchor`, `HeaderState`.
- `page_templates` — `PageContext`, `make_page_templates`, cover/main/part painters.
- `text` — `esc`, `fmt` (inline-markdown → ReportLab XML), `safe_para`, `clean_latex`,
  `format_inline_math`. `fmt` now accepts an optional `link_color` override.
- `blocks` — `make_sidebar`, `make_code_block`, `make_md_table`, `make_kv_table`,
  `make_simple_table`, `see_also_block`, `interpretation_box` (uses local
  `VerdictLike` protocol; no data-layer coupling).
- `toc` — `FigureRegistry`, `FigureEntry`, `TocEntry`, `TocPart`, `toc_pages`, `anchor_key`.
- `markdown` — `MarkdownConfig`, `parse_section_lines`, `parse_md_file`, `split_md_by_h2`,
  `slugify_heading`, `MdH2Section`. `MarkdownConfig.sidebar_title` default
  genericized to `"Sidebar"`.
- `charts` — `bar_chart`, `grouped_bar_chart`, `line_chart`, `heatmap`, `gantt_chart`,
  `multi_panel_timeline`, `register_chart_anchor`. Requires `[charts]` extra.
- `diagrams.math` — `make_math_block`, `render_latex_png`.
- `diagrams.mermaid` — `make_diagram_box`, `render_mermaid_png`, `mermaid_to_dot`,
  `has_graphviz`. Requires `dot` on PATH for full rendering; falls back to
  structured-text box otherwise.
- `diagrams.sequence` — `parse_sequence`, `render_sequence_png`. Requires `[diagrams]`.
- `reports.base` — `build_doc`, `ReportContext`, `cover_pages`, `preamble_break`,
  `part_divider`, `concept_overview`. `ReportContext.author` and `.creator` are
  now required (no vendor-specific defaults).
- `reports.single_markdown` — `build_single_markdown_pdf`, `SingleMdConfig`. New
  `cover_footer_line` field replaces the hard-coded confidentiality string.
- Curated public API via top-level `fes_pdf_builder.__init__`.
- Full test suite: 11 unit-test modules + 4 integration-test modules.
- 3 runnable examples under `examples/`.
- GitHub Actions CI matrix (Python 3.10 – 3.13).

[0.1.0]: https://github.com/Fulton-Engineering-Services/py-pdf-builder/releases/tag/v0.1.0
