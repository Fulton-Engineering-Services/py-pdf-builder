# fes-pdf-builder

An open-source PDF report toolkit (Apache 2.0) from Fulton Engineering Services LLC.

Provides a complete **ReportLab + matplotlib chassis** for building branded PDF deliverables from Python scripts: palette, styles,
flowables, page templates, a markdown → flowable parser, chart helpers, and optional Mermaid / math diagram renderers.

---

## Install

This package is not yet published to PyPI. Install directly from GitHub using a tagged release.

### Via `git+https` (source install — builds on the consumer side)

```bash
# Core only (ReportLab)
pip install "fes-pdf-builder @ git+https://github.com/Fulton-Engineering-Services/py-pdf-builder@v0.1.0"

# With chart support (matplotlib)
pip install "fes-pdf-builder[charts] @ git+https://github.com/Fulton-Engineering-Services/py-pdf-builder@v0.1.0"

# With diagram support
pip install "fes-pdf-builder[diagrams] @ git+https://github.com/Fulton-Engineering-Services/py-pdf-builder@v0.1.0"

# With high-fidelity LaTeX math (ziamath vector equations)
pip install "fes-pdf-builder[math] @ git+https://github.com/Fulton-Engineering-Services/py-pdf-builder@v0.1.0"

# Everything
pip install "fes-pdf-builder[all] @ git+https://github.com/Fulton-Engineering-Services/py-pdf-builder@v0.1.0"
```

### Via pre-built wheel (faster — no build step)

Each GitHub Release has a `.whl` attached. Install it directly:

```bash
pip install "https://github.com/Fulton-Engineering-Services/py-pdf-builder/releases/download/v0.1.0/fes_pdf_builder-0.1.0-py3-none-any.whl"
```

### In `pyproject.toml` (uv / pip)

```toml
dependencies = [
    # Tagged source install (recommended):
    "fes-pdf-builder @ git+https://github.com/Fulton-Engineering-Services/py-pdf-builder@v0.1.0",
    # Or pin to the pre-built wheel from a Release (faster CI):
    # "fes-pdf-builder @ https://github.com/Fulton-Engineering-Services/py-pdf-builder/releases/download/v0.1.0/fes_pdf_builder-0.1.0-py3-none-any.whl",
]
```

For full Mermaid `flowchart` / `graph` rendering you also need the `dot` binary:

```bash
brew install graphviz          # macOS
apt-get install -y graphviz    # Debian / Ubuntu
```

Without `dot`, Mermaid blocks fall back to a structured-text description box — no exception is raised.

---

## Quickstart

### Minimal report — `build_doc`

```python
from pathlib import Path
from reportlab.platypus import Paragraph

from fes_pdf_builder import (
    build_doc, ReportContext,
    ChapterAnchor, HeaderState, Layout, Palette,
    cover_pages, preamble_break,
)

def my_story(styles, state: HeaderState, palette: Palette, layout: Layout):
    story = []
    story.extend(cover_pages(styles,
                              brand_line="ACME CORP",
                              title_lines=["My Report"]))
    story.extend(preamble_break())
    story.append(ChapterAnchor("ch1", "Introduction", state=state, level=1))
    story.append(Paragraph("Hello, world!", styles["body"]))
    return story

build_doc(
    ReportContext(
        out_path=Path("my-report.pdf"),
        title="My Report",
        subject="Demo",
        author="ACME Corp",
        creator="my-tool v1.0",
    ),
    my_story,
)
```

### Markdown-driven report — `build_single_markdown_pdf`

```python
from pathlib import Path
from fes_pdf_builder.reports.single_markdown import SingleMdConfig, build_single_markdown_pdf

build_single_markdown_pdf(
    SingleMdConfig(
        out_path=Path("output.pdf"),
        source_path=Path("docs/my-doc.md"),
        doc_title="My Document",
        doc_subject="Reference",
        doc_author="ACME Corp",
        doc_creator="my-pipeline",
        brand_line="ACME CORP",
        title_lines=["My Document"],
        subtitle_lines=["v1.0"],
        cover_footer_line="Confidential",   # optional
    )
)
```

Each `## Heading` in the markdown file becomes its own chapter, complete with running header, TOC link, and PDF outline entry.

### LaTeX math mode

By default, `\[...\]` display blocks render via matplotlib mathtext and
`\(...\)` inline spans are approximated with Unicode glyphs. Pass
`math_mode="latex"` to enable high-fidelity math (requires the `[math]`
extra):

- Display equations render as **vector graphics** (ziamath → svglib), crisp at any zoom.
- Inline math accepts `$...$`, `$$...$$` and `\(...\)`, rendered as small images that flow inside paragraphs.
- Currency prose like "costs $5 and $10" stays prose (Pandoc-style delimiter heuristics), and `$` inside backtick code or fenced code blocks is never treated as a delimiter.
- Every formula degrades gracefully: vector → mathtext PNG → plain text; a bad formula never aborts the build.

---

## API Overview

| Module | Key exports |
|---|---|
| `fes_pdf_builder.branding` | `Palette`, `Layout`, `default_palette()`, `default_layout()` |
| `fes_pdf_builder.styles` | `make_styles(palette)` → `dict[str, ParagraphStyle]` |
| `fes_pdf_builder.flowables` | `ChapterAnchor`, `FigureAnchor`, `BookmarkAnchor`, `HeaderState` |
| `fes_pdf_builder.page_templates` | `PageContext`, `make_page_templates()` |
| `fes_pdf_builder.text` | `esc()`, `fmt()`, `safe_para()`, `clean_latex()` |
| `fes_pdf_builder.blocks` | `make_sidebar()`, `make_code_block()`, `make_md_table()`, `make_kv_table()`, `interpretation_box()`, `make_image()`, `make_image_block()` |
| `fes_pdf_builder.toc` | `FigureRegistry`, `TocEntry`, `TocPart`, `toc_pages()`, `anchor_key()` |
| `fes_pdf_builder.markdown` | `parse_section_lines()`, `parse_md_file()`, `split_md_by_h2()`, `MarkdownConfig` |
| `fes_pdf_builder.charts` | `bar_chart()`, `grouped_bar_chart()`, `horizontal_bar_chart()`, `stacked_bar_chart()`, `line_chart()`, `area_chart()`, `scatter_chart()`, `heatmap()`, `gantt_chart()`, `multi_panel_timeline()`, `ChartStyle`, `highres_style()`, `chart_color_cycle()`, `HLine`/`VLine`/`VSpan`, `register_unicode_fonts()`, `counter_increments()`/`counter_delta_rate()`, `default_status_colors()` |
| `fes_pdf_builder.diagrams.mermaid` | `make_diagram_box()`, `has_graphviz()` |
| `fes_pdf_builder.diagrams.sequence` | `parse_sequence()`, `render_sequence_png()` |
| `fes_pdf_builder.diagrams.math` | `make_math_block()`, `render_latex_png()` |
| `fes_pdf_builder.diagrams.math_latex` | `make_math_block_latex()`, `render_latex_drawing()`, `render_inline_math_png()`, `make_inline_math_img()` |
| `fes_pdf_builder.reports.base` | `build_doc()`, `ReportContext`, `cover_pages()`, `part_divider()`, `concept_overview()` |
| `fes_pdf_builder.reports.single_markdown` | `build_single_markdown_pdf()`, `SingleMdConfig` |

All of the above are also re-exported from the top-level `fes_pdf_builder` namespace.

---

## Charts

Every chart helper returns a ReportLab flowable (raster `Image`, or a
vector `Drawing` when `style.vector` is set and svglib is installed) or a
small text fallback when matplotlib is unavailable. The fallback chain is
**vector → PNG → text** and never raises.

### ChartStyle

```python
from fes_pdf_builder.charts import ChartStyle, highres_style

line_chart(xs, series, style=ChartStyle(dpi=300, cycle="colorblind", vector=True))
```

`ChartStyle` is a frozen, keyword-only dataclass; **field defaults equal
the historical hardcoded rendering**, and `style=None` reproduces current
behavior exactly (regression-tested invariant).

| Field | Default | Controls |
|---|---|---|
| `dpi` | `150` | raster resolution (PNG embedding + `save_to`) |
| `series_colors` | `None` | explicit hex colors per series index (wins over `cycle`) |
| `cycle` | `"brand"` | named color cycle: `brand`, `colorblind` (Okabe-Ito), `mono`, `warm` |
| `title` / `label` / `tick` / `annotation` | `11` / `9` / `9` / `7.5` | font sizes (pt) |
| `grid` / `grid_style` / `grid_alpha` | `True` / `"--"` / `0.4` | background grid |
| `legend` / `legend_position` | `True` / `"best"` | legend visibility + `loc` |
| `marker` | `None` | `None` → per-series marker cycle; `"none"` → bare lines; else used for all series |
| `line_width` | `1.5` | series line weight |
| `bar_edge` | `True` | bar outlines |
| `vector` | `False` | embed vector `Drawing` (SVG → svglib) instead of PNG |
| `facecolor` | `"white"` | figure background |

Color precedence with a style: explicit `series_colors` > named `cycle` >
palette accents. `highres_style(dpi=300)` is a one-knob preset for
print-quality charts.

### Reference overlays & datetime axes

```python
from fes_pdf_builder.charts import HLine, VLine, VSpan

line_chart(
    timestamps,                      # datetime sequences accepted (date2num)
    {"tokens / second": rates},      # units belong in the ylabel!
    hlines=[HLine(window_mean, "window mean")],
    vlines=[VLine(cutover, "k7 cutover")],
    spans=[VSpan(post_start, post_end, label="post window")],
)
```

`hlines`/`vlines`/`spans` are accepted by `line_chart`, `area_chart`,
`scatter_chart`, and `multi_panel_timeline` (`spans`). `datetime` x-values
are converted with `date2num` and auto-formatted; the float path is
untouched. Reference coordinates live in the chart's **data space**: raw
`datetime` refs are normalized automatically on datetime axes, but
pre-converting with `matplotlib.dates.date2num` is equally valid and keeps
caller intent explicit.

### Counter transforms (units discipline)

```python
from fes_pdf_builder.charts import counter_delta_rate, counter_increments

xs, rates = counter_delta_rate(samples)   # samples: (t, cumulative_value)
line_chart(xs, {"tokens / second": rates})  # ← units in the ylabel
```

Both transforms are **per second** by default: `counter_delta_rate`
divides each positive counter delta by elapsed *seconds*. Carry the units
in the ylabel — a per-minute `*60` units bug has cost hours of debugging.
Zero/negative-delta intervals (counter resets, flat stretches) are dropped
by both, so the two functions stay x-aligned. Ratio-of-increments math
stays caller-side (domain decisions belong to the consumer).

### save_to sidecars

Every chart function accepts `save_to: Path | None`. When set, the
rendered chart is written there (PNG at `style.dpi`, or SVG when
`style.vector`) before the flowable is wrapped — the library owns
rendering, the consumer owns file layout and `make_image_block` embedding.
Nothing is written on the text-fallback paths.

### Unicode glyph coverage

```python
from fes_pdf_builder.charts import register_unicode_fonts

register_unicode_fonts()  # → bool; idempotent; degrades to False, never raises
```

WinAnsi/Helvetica lacks glyphs study docs use (≫ ≈ → − ≥ ▸): ReportLab
renders them as ■ **silently** — the build succeeds and the text is wrong.
This registers matplotlib's DejaVu under the Helvetica family names the
chassis styles use, so every style renders with full coverage. Call it
once before building.

### Status colors

`gantt_chart` and `multi_panel_timeline` accept `status_colors`. Pass
`default_status_colors() | {"MY_STATUS": "#hex"}` to **extend** rather
than replace; unknown statuses fall back to palette blue.

---

## Branding override recipe

```python
from reportlab.lib.colors import HexColor
from fes_pdf_builder.branding import Layout, Palette
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch

my_palette = Palette(
    navy=HexColor("#003366"),
    blue=HexColor("#0055AA"),
)
my_layout = Layout(
    page_width=A4[0],
    page_height=A4[1],
    margin=0.75 * inch,
)

build_doc(context, story_builder, palette=my_palette, layout=my_layout)
```

---

## Examples

| File | Description |
|---|---|
| [`examples/minimal_report.py`](examples/minimal_report.py) | `build_doc` + cover + TOC + two chapters |
| [`examples/single_markdown_report.py`](examples/single_markdown_report.py) | `build_single_markdown_pdf` from `tests/fixtures/sample.md` |
| [`examples/charts_and_diagrams.py`](examples/charts_and_diagrams.py) | Bar, line, heatmap, Gantt + Mermaid flowchart in one PDF |
| [`examples/charts_fidelity_showcase.py`](examples/charts_fidelity_showcase.py) | Full fidelity surface: styles, cycles, vector, new types, overlays, datetime, status colors, save_to + observability recipe |

Run any example:

```bash
uv run python examples/minimal_report.py
# → examples/output/minimal-report.pdf
```

---

## Development

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full developer workflow.

```bash
uv sync --group dev
uv run pytest
uv run ruff check src tests examples
uv run python tools/check_file_length.py
uv run mypy src tests
```

---

## License

Apache License 2.0 — see [LICENSE](LICENSE) and [NOTICE](NOTICE).

Copyright 2026 Fulton Engineering Services LLC.
