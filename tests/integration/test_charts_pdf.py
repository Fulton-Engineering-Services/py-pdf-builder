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

"""Integration tests: real PDFs built from every Phase-2 chart capability."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest
from pypdf import PdfReader
from reportlab.platypus import SimpleDocTemplate

from fes_pdf_builder.charts import (
    ChartStyle,
    HLine,
    VLine,
    VSpan,
    area_chart,
    bar_chart,
    gantt_chart,
    grouped_bar_chart,
    heatmap,
    horizontal_bar_chart,
    line_chart,
    multi_panel_timeline,
    scatter_chart,
    stacked_bar_chart,
)

pytest.importorskip("matplotlib")


def _build_pdf(flowables: list, path: Path) -> PdfReader:
    doc = SimpleDocTemplate(str(path))
    doc.build(flowables)
    return PdfReader(str(path))


def test_every_chart_type_builds_real_pdf(tmp_path: Path) -> None:
    out = tmp_path / "all-charts.pdf"
    story = [
        bar_chart(["a", "b"], [1.0, 2.0], title="bar"),
        grouped_bar_chart(["g1", "g2"], {"s1": [1.0, 2.0], "s2": [3.0, 1.0]}, title="grouped"),
        horizontal_bar_chart(["p50", "p95"], [12.0, 40.0], title="hbar"),
        stacked_bar_chart(["g1"], {"s1": [1.0], "s2": [2.0]}, title="stacked"),
        line_chart([0.0, 1.0, 2.0], {"a": [1.0, 2.0, 1.5]}, title="line"),
        area_chart([0.0, 1.0, 2.0], {"a": [1.0, 2.0, 1.0]}, title="area"),
        area_chart([0.0, 1.0, 2.0], {"a": [1.0, 2.0, 1.0]}, stacked=True, title="stacked area"),
        scatter_chart([0.0, 1.0, 2.0], {"a": [1.0, 3.0, 2.0]}, title="scatter"),
        heatmap(["r1"], ["c1", "c2"], [[1.0, 2.0]], title="heat"),
        gantt_chart(
            [
                {"name": "pull", "status": "SUCCESS", "elapsed_s": 10.0},
                {"name": "run", "status": "RUNNING", "elapsed_s": 30.0},
            ],
            title="gantt",
        ),
        multi_panel_timeline(
            [0.0, 1.0, 2.0],
            [{"label": "kv", "y": [1.0, 2.0, 3.0]}],
            title="timeline",
        ),
    ]
    reader = _build_pdf(story, out)
    assert out.stat().st_size > 0
    assert len(reader.pages) >= 1
    # The chart images/drawings are embedded as XObject content.
    page = reader.pages[0]
    assert page.get_contents() is not None


def test_vector_mode_embeds_drawing_in_pdf(tmp_path: Path) -> None:
    out = tmp_path / "vector.pdf"
    ts = [
        datetime(2026, 12, 14, 6, 0, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 14, 7, 0, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc),
    ]
    f = line_chart(
        ts,
        {"tokens / second": [5.0, 6.0, 4.5]},
        title="vector",
        hlines=[HLine(5.5, "window mean")],
        vlines=[VLine(1.0, "cutover")],
        spans=[VSpan(0.0, 1.0, label="pre")],
        style=ChartStyle(vector=True),
    )
    assert type(f).__name__ == "Drawing"
    reader = _build_pdf([f], out)
    assert len(reader.pages) == 1
    assert out.stat().st_size > 0


def test_save_to_sidecars_written_beside_pdf(tmp_path: Path) -> None:
    out = tmp_path / "sidecars.pdf"
    png = tmp_path / "charts" / "line.png"
    svg = tmp_path / "charts" / "line.svg"
    f_png = line_chart([0.0, 1.0], {"a": [1.0, 2.0]}, save_to=png)
    f_svg = line_chart(
        [0.0, 1.0], {"a": [1.0, 2.0]}, style=ChartStyle(vector=True), save_to=svg
    )
    assert type(f_png).__name__ == "Image"
    assert type(f_svg).__name__ == "Drawing"
    assert png.is_file() and png.stat().st_size > 0
    assert svg.is_file() and b"<svg" in svg.read_bytes()[:200]
    _build_pdf([f_png, f_svg], out)
    assert out.stat().st_size > 0


def test_observability_recipe_builds_pdf(tmp_path: Path) -> None:
    """The design-for-both shape: datetime series + treatment vline + span."""
    out = tmp_path / "observability.pdf"
    base = datetime(2026, 12, 14, 0, 0, 0, tzinfo=timezone.utc)
    ts = [base.replace(hour=h) for h in range(12)]
    before = [100.0 + 5.0 * i for i in range(6)]
    after = [130.0 + 8.0 * i for i in range(6)]
    import matplotlib.dates as mdates

    num = [mdates.date2num(t) for t in ts]
    f = line_chart(
        ts,
        {"decode tok/s": before + after},
        title="cutover study",
        ylabel="tokens / second",
        vlines=[VLine(num[6], "k7 cutover")],
        spans=[VSpan(num[6], num[11], label="post")],
        style=ChartStyle(cycle="colorblind"),
    )
    assert type(f).__name__ == "Image"
    reader = _build_pdf([f], out)
    assert len(reader.pages) >= 1
