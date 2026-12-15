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

"""Example: the full chart-fidelity surface in one PDF.

Demonstrates every Phase-2 capability: the ``ChartStyle`` knob bundle,
named color cycles, vector embedding, the new chart types (area, stacked
area, horizontal bar, stacked bar, scatter), reference overlays (hlines,
vlines, spans), datetime x-axes, parameterized status colors, the counter
transforms, and ``save_to`` sidecars — closing with an observability-
flavored recipe (treatment ``vline`` + shaded post window + custom status
colors) that proves the design-for-both claim.

Requires the [charts] (and ideally [math] for svglib vector output) extras:

    uv run pip install -e ".[all]"

Run from the repo root:

    uv run python examples/charts_fidelity_showcase.py
    # Writes: examples/output/charts-fidelity-showcase.pdf
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import matplotlib.dates as mdates
from reportlab.platypus import HRFlowable, NextPageTemplate, PageBreak, Paragraph, Spacer

from fes_pdf_builder import (
    ChapterAnchor,
    FigureRegistry,
    HeaderState,
    Layout,
    Palette,
    ReportContext,
    build_doc,
    cover_pages,
    preamble_break,
)
from fes_pdf_builder.charts import (
    ChartStyle,
    HLine,
    VLine,
    VSpan,
    area_chart,
    bar_chart,
    chart_color_cycle,
    counter_delta_rate,
    default_status_colors,
    gantt_chart,
    grouped_bar_chart,
    heatmap,
    highres_style,
    horizontal_bar_chart,
    line_chart,
    multi_panel_timeline,
    register_chart_anchor,
    register_unicode_fonts,
    scatter_chart,
    stacked_bar_chart,
)

# A synthetic counter series: cumulative tokens over 12 hours, with a
# treatment cutover at hour 6 (the shape the observability capstone uses).
CUTOVER = datetime(2026, 12, 14, 6, 0, 0, tzinfo=timezone.utc)
TIMES = [datetime(2026, 12, 14, h, 0, 0, tzinfo=timezone.utc) for h in range(12)]
COUNTER = [100.0 * i for i in range(12)]


def build_story(styles: dict, state: HeaderState, palette: Palette, layout: Layout) -> list:
    story: list = []
    figs = FigureRegistry()
    out_dir = Path(__file__).parent / "output"
    out_dir.mkdir(exist_ok=True)

    story.extend(
        cover_pages(
            styles,
            brand_line="FULTON ENGINEERING SERVICES",
            title_lines=["Chart Fidelity Showcase"],
        )
    )
    story.extend(preamble_break())

    # Root anchor: reportlab outline entries need a level-0 before level-1.
    story.append(NextPageTemplate("main"))
    story.append(PageBreak())
    story.append(ChapterAnchor("ch-root", "Chart Fidelity Showcase", state=state, level=0))
    story.append(Paragraph("CHAPTER", styles["chap_label"]))
    story.append(Paragraph("Chart Fidelity Showcase", styles["chap_title"]))
    story.append(
        HRFlowable(width="100%", thickness=2, color=palette.blue, spaceBefore=2, spaceAfter=10)
    )

    # ── 1. Style system ──────────────────────────────────────────────────
    story.append(Paragraph("1 · ChartStyle & color cycles", styles["h3"]))
    story.append(
        Paragraph(
            "Every chart takes an optional <b>ChartStyle</b>. "
            "<font face='Courier'>style=None</font> reproduces the historical "
            "hardcoded rendering exactly; a style overrides dpi, colors, cycles, "
            "font sizes, grid, legend, markers, line width, bar edges, vector "
            "embedding, and facecolor.",
            styles["body"],
        )
    )
    story.append(
        register_chart_anchor(
            figs, chapter_title="Style system", chart_type="Bar chart", title="mono cycle"
        )
    )
    story.append(
        bar_chart(
            ["alpha", "beta", "gamma", "delta"],
            [12.0, 31.0, 24.0, 45.0],
            title="Named color cycles",
            ylabel="score",
            style=ChartStyle(cycle="mono", dpi=200),
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            f"Cycles: brand, colorblind (Okabe-Ito), mono (slate ramp), warm. "
            f"colorblind = {', '.join(chart_color_cycle('colorblind')[:4])}, …",
            styles["body"],
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        register_chart_anchor(
            figs,
            chapter_title="Style system",
            chart_type="Line chart",
            title="warm cycle + highres",
        )
    )
    story.append(
        line_chart(
            [0.0, 1.0, 2.0, 3.0, 4.0],
            {"warm": [1.0, 2.5, 2.0, 3.5, 3.0]},
            title="highres_style(dpi=300) + warm cycle",
            ylabel="value",
            style=highres_style(),
        )
    )

    story.append(PageBreak())

    # ── 2. New chart types ───────────────────────────────────────────────
    story.append(Paragraph("2 · New chart types", styles["h3"]))
    story.append(
        register_chart_anchor(
            figs, chapter_title="New types", chart_type="Area chart", title="stacked"
        )
    )
    story.append(
        area_chart(
            [0.0, 1.0, 2.0, 3.0, 4.0],
            {"prefill": [10.0, 14.0, 12.0, 18.0, 16.0], "decode": [6.0, 8.0, 12.0, 10.0, 14.0]},
            title="Stacked area",
            ylabel="tokens",
            stacked=True,
            style=ChartStyle(cycle="colorblind"),
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        register_chart_anchor(
            figs, chapter_title="New types", chart_type="Horizontal bar", title="percentiles"
        )
    )
    story.append(
        horizontal_bar_chart(
            ["p50", "p95", "p99", "max"],
            [12.0, 40.0, 78.0, 145.0],
            title="Latency percentiles (ms)",
            xlabel="milliseconds",
            style=ChartStyle(series_colors=["#2563EB", "#D97706", "#B91C1C", "#475569"]),
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        register_chart_anchor(
            figs, chapter_title="New types", chart_type="Stacked bar", title="composition"
        )
    )
    story.append(
        stacked_bar_chart(
            ["node1", "node2", "node3"],
            {
                "cached": [40.0, 30.0, 55.0],
                "prefill": [25.0, 35.0, 20.0],
                "decode": [35.0, 35.0, 25.0],
            },
            title="Token composition by node",
            ylabel="tokens",
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        register_chart_anchor(
            figs, chapter_title="New types", chart_type="Scatter", title="load vs latency"
        )
    )
    story.append(
        scatter_chart(
            [1.0, 2.0, 4.0, 8.0, 16.0, 32.0],
            {
                "p95 ms": [12.0, 15.0, 22.0, 40.0, 85.0, 170.0],
                "p50 ms": [8.0, 9.0, 12.0, 20.0, 42.0, 90.0],
            },
            title="Concurrency vs latency (log-x)",
            xlabel="concurrent streams",
            ylabel="ms",
            log_x=True,
        )
    )

    story.append(PageBreak())

    # ── 3. Reference overlays + datetime axis ────────────────────────────
    story.append(Paragraph("3 · Reference lines & datetime axis", styles["h3"]))
    story.append(
        Paragraph(
            "<b>HLine</b>/<b>VLine</b>/<b>VSpan</b> overlays mark reference values, "
            "treatment anchors, and shaded event windows. x-axes accept "
            "<font face='Courier'>datetime</font> sequences (converted via "
            "<font face='Courier'>date2num</font>, auto-formatted ticks).",
            styles["body"],
        )
    )
    story.append(
        register_chart_anchor(
            figs, chapter_title="Overlays", chart_type="Line chart", title="event study"
        )
    )
    # counter_delta_rate takes (t, v) numeric samples; datetime callers
    # convert to date2num floats first (the transform stays domain-free).
    time_nums = [mdates.date2num(t) for t in TIMES]
    rates_xs, rates = counter_delta_rate(list(zip(time_nums, COUNTER, strict=True)))
    story.append(
        line_chart(
            # y aligns with rates_xs (interval-end times), not the raw TIMES.
            [mdates.num2date(t) for t in rates_xs],
            {"tokens / second": rates},
            title="Throughput around the k7 cutover",
            ylabel="tokens / second",
            hlines=[HLine(100.0, "baseline")],
            vlines=[VLine(CUTOVER, "cutover")],
            # rates_xs are date2num floats — exactly the axis data space.
            # (Raw datetime refs would also auto-normalize; see refs.py.)
            spans=[VSpan(rates_xs[6], rates_xs[10], label="post window")],
            style=ChartStyle(cycle="colorblind", line_width=2.0),
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            "counter_delta_rate is <b>per second</b> by default — carry the units "
            "in the ylabel (above: “tokens / second”). A per-minute *60 units bug "
            "cost this study hours before the API made per-second the obvious "
            "contract.",
            styles["body"],
        )
    )

    story.append(PageBreak())

    # ── 4. Vector embedding + save_to sidecars ───────────────────────────
    story.append(Paragraph("4 · Vector embedding & save_to", styles["h3"]))
    story.append(
        Paragraph(
            "<font face='Courier'>style.vector=True</font> embeds the chart as a "
            "vector ReportLab Drawing (matplotlib SVG → svglib), crisp at any "
            "zoom; the fallback chain is vector → PNG → text and never raises. "
            "<font face='Courier'>save_to</font> writes the rendered artifact "
            "(PNG at <font face='Courier'>style.dpi</font>, or SVG when vector) "
            "beside the PDF before the flowable is wrapped.",
            styles["body"],
        )
    )
    story.append(
        register_chart_anchor(
            figs, chapter_title="Vector", chart_type="Line chart", title="vector embed"
        )
    )
    vec_svg = out_dir / "showcase-line.svg"
    story.append(
        line_chart(
            [0.0, 1.0, 2.0, 3.0],
            {"a": [1.0, 3.0, 2.0, 4.0]},
            title="Vector embedding (SVG → svglib → Drawing)",
            style=ChartStyle(vector=True),
            save_to=vec_svg,
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        Paragraph(
            f"Sidecar written: <font face='Courier'>{vec_svg.name}</font> "
            "(SVG because vector=True).",
            styles["body"],
        )
    )

    story.append(PageBreak())

    # ── 5. Status colors + legacy charts with style ──────────────────────
    story.append(Paragraph("5 · Parameterized status colors", styles["h3"]))
    story.append(
        Paragraph(
            "gantt_chart and multi_panel_timeline accept "
            "<font face='Courier'>status_colors</font>; pass "
            "<font face='Courier'>default_status_colors() | {{…}}</font> to extend "
            "the defaults. Unknown statuses fall back to palette blue.",
            styles["body"],
        )
    )
    story.append(
        register_chart_anchor(
            figs, chapter_title="Status colors", chart_type="Phase Gantt", title="custom statuses"
        )
    )
    story.append(
        gantt_chart(
            [
                {"name": "weights pull", "status": "SUCCESS", "elapsed_s": 300.0},
                {"name": "cache warm", "status": "CUSTOM_WARM", "elapsed_s": 120.0},
                {"name": "serve", "status": "RUNNING", "elapsed_s": 1800.0},
                {"name": "checkpoint", "status": "FAILED", "elapsed_s": 45.0},
            ],
            title="Cutover gantt with custom statuses",
            status_colors=default_status_colors() | {"CUSTOM_WARM": "#0D9488"},
            style=ChartStyle(),
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        register_chart_anchor(
            figs, chapter_title="Status colors", chart_type="Timeline", title="styled panels"
        )
    )
    story.append(
        multi_panel_timeline(
            [float(i) for i in range(12)],
            [
                {"label": "GPU temp °C", "y": [62.0 + 3.0 * (i % 5) for i in range(12)]},
                {"label": "VRAM GiB", "y": [40.0 + 2.0 * (i % 4) for i in range(12)]},
            ],
            title="Styled timeline panels",
            phase_boundaries=[
                {"x": 0.0, "name": "pre", "duration": 6.0, "status": "SUCCESS"},
                {"x": 6.0, "name": "post", "duration": 6.0, "status": "CUSTOM_WARM"},
            ],
            status_colors=default_status_colors() | {"CUSTOM_WARM": "#0D9488"},
            spans=[VSpan(6.0, 12.0, label="post")],
            style=ChartStyle(cycle="warm"),
        )
    )

    story.append(PageBreak())

    # ── 6. Unicode fonts + grouped/heatmap with style ────────────────────
    story.append(Paragraph("6 · Fonts, grouped bars, heatmap", styles["h3"]))
    fonts_ok = register_unicode_fonts()
    story.append(
        Paragraph(
            f"register_unicode_fonts() → <b>{fonts_ok}</b> — DejaVu registered under "
            "the Helvetica family names so glyphs WinAnsi lacks (≫ ≈ → − ≥ ▸) "
            "render instead of silently boxing. This paragraph uses ≫ ≈ → − ≥ ▸.",
            styles["body"],
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        register_chart_anchor(
            figs, chapter_title="Misc", chart_type="Grouped bar", title="colorblind"
        )
    )
    story.append(
        grouped_bar_chart(
            ["node1", "node2", "node3", "node4"],
            {"before": [100.0, 110.0, 95.0, 105.0], "after": [130.0, 125.0, 140.0, 135.0]},
            title="Fleet before/after (colorblind-safe)",
            ylabel="tok/s",
            style=ChartStyle(cycle="colorblind", bar_edge=False),
        )
    )
    story.append(Spacer(1, 12))
    story.append(
        register_chart_anchor(figs, chapter_title="Misc", chart_type="Heatmap", title="styled")
    )
    story.append(
        heatmap(
            ["node1", "node2", "node3"],
            ["00:00", "04:00", "08:00", "12:00"],
            [[92.0, 88.0, 75.0, 81.0], [70.0, 95.0, 60.0, 84.0], [85.0, 78.0, 90.0, 66.0]],
            title="Fleet heat (styled ticks)",
            style=ChartStyle(tick=10, annotation=8),
        )
    )

    story.append(Spacer(1, 18))
    story.append(HRFlowable(width="100%", thickness=1, color=palette.slate_mid))
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "All charts above render through the same library API; consumers own "
            "file layout (save_to) and embedding. The observability recipe in "
            "section 3 — treatment vline, shaded post window, per-second units — "
            "is the shape the system-observability capstone is built on.",
            styles["body"],
        )
    )
    return story


if __name__ == "__main__":
    out_dir = Path(__file__).parent / "output"
    out_dir.mkdir(exist_ok=True)

    out = build_doc(
        ReportContext(
            out_path=out_dir / "charts-fidelity-showcase.pdf",
            title="Chart Fidelity Showcase",
            subject="fes-pdf-builder chart fidelity example",
            author="Fulton Engineering Services LLC",
            creator="fes-pdf-builder examples",
        ),
        build_story,
    )
    print(out)
