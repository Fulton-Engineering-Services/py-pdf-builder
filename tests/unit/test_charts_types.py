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

"""Unit tests for the Phase-2 chart types and reference overlays."""

from __future__ import annotations

from datetime import date, datetime, timezone

import pytest

from fes_pdf_builder.charts import (
    ChartStyle,
    HLine,
    VLine,
    VSpan,
    area_chart,
    counter_increments,
    default_status_colors,
    gantt_chart,
    horizontal_bar_chart,
    line_chart,
    multi_panel_timeline,
    scatter_chart,
    stacked_bar_chart,
)
from fes_pdf_builder.toc import FigureRegistry


def test_area_chart_unstacked_and_stacked() -> None:
    pytest.importorskip("matplotlib")
    x = [0.0, 1.0, 2.0]
    f = area_chart(x, {"a": [1.0, 2.0, 1.0], "b": [0.5, 1.0, 2.0]}, title="area")
    assert f is not None
    fs = area_chart(x, {"a": [1.0, 2.0, 1.0], "b": [0.5, 1.0, 2.0]}, stacked=True)
    assert fs is not None
    # Empty series degrades to the stacked no-data fallback, never raises.
    assert area_chart(x, {}, stacked=True) is not None


def test_horizontal_bar_chart() -> None:
    pytest.importorskip("matplotlib")
    f = horizontal_bar_chart(
        ["p50", "p95", "max"], [12.0, 40.0, 95.0], title="latency", xlabel="ms"
    )
    assert f is not None
    # Negative values render (value labels flip to the left of the bar end).
    f2 = horizontal_bar_chart(["a", "b"], [-5.0, 10.0])
    assert f2 is not None
    # Explicit per-bar colors.
    f3 = horizontal_bar_chart(
        ["a", "b"], [1.0, 2.0], style=ChartStyle(series_colors=["#111111", "#222222"])
    )
    assert f3 is not None


def test_stacked_bar_chart() -> None:
    pytest.importorskip("matplotlib")
    f = stacked_bar_chart(
        ["g1", "g2"], {"s1": [1.0, 2.0], "s2": [3.0, 1.0]}, title="composition"
    )
    assert f is not None
    assert stacked_bar_chart([], {"s1": []}) is not None  # no-data fallback


def test_scatter_chart() -> None:
    pytest.importorskip("matplotlib")
    f = scatter_chart([0.0, 1.0, 2.0], {"a": [1.0, 4.0, 2.0], "b": [2.0, 1.0, 3.0]})
    assert f is not None
    # marker="none" is ignored by scatter (falls back to the cycle).
    f2 = scatter_chart([0.0, 1.0], {"a": [1.0, 2.0]}, style=ChartStyle(marker="none"))
    assert f2 is not None


def test_hline_vline_spans_on_line_chart() -> None:
    pytest.importorskip("matplotlib")
    f = line_chart(
        [0.0, 1.0, 2.0, 3.0],
        {"throughput": [10.0, 12.0, 11.0, 13.0]},
        hlines=[HLine(11.5, "window mean")],
        vlines=[VLine(2.0, "cutover")],
        spans=[VSpan(2.0, 3.0, label="post")],
    )
    assert f is not None
    # Custom colors/linestyle/width are accepted.
    f2 = line_chart(
        [0.0, 1.0],
        {"a": [1.0, 2.0]},
        hlines=[HLine(1.5, color="#B91C1C", linestyle=":", width=2.0)],
        vlines=[VLine(0.5, color="#1B2A4A")],
        spans=[VSpan(0.0, 0.5, color="#D97706", alpha=0.2)],
    )
    assert f2 is not None


def test_line_chart_datetime_x() -> None:
    pytest.importorskip("matplotlib")
    ts = [
        datetime(2026, 12, 14, 6, 8, 31, tzinfo=timezone.utc),
        datetime(2026, 12, 14, 7, 0, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 14, 8, 0, 0, tzinfo=timezone.utc),
    ]
    f = line_chart(ts, {"tok": [5.0, 6.0, 4.5]}, ylabel="tokens / second")
    assert f is not None
    # Raw-datetime refs are normalized to the date2num space automatically.
    f_dt_refs = line_chart(
        ts,
        {"tok": [5.0, 6.0, 4.5]},
        vlines=[VLine(ts[1], "cutover")],
        spans=[VSpan(ts[0], ts[2], label="window")],
    )
    assert f_dt_refs is not None
    # date (not datetime) values also work.
    f2 = line_chart([date(2026, 12, 14), date(2026, 12, 15)], {"a": [1.0, 2.0]})
    assert f2 is not None
    # Float path untouched.
    f3 = line_chart([0.0, 1.0, 2.0], {"a": [1.0, 2.0, 3.0]})
    assert f3 is not None


def test_area_and_scatter_accept_datetime_x() -> None:
    pytest.importorskip("matplotlib")
    ts = [
        datetime(2026, 12, 14, 6, 0, tzinfo=timezone.utc),
        datetime(2026, 12, 14, 7, 0, tzinfo=timezone.utc),
    ]
    assert area_chart(ts, {"a": [1.0, 2.0]}) is not None
    assert scatter_chart(ts, {"a": [1.0, 2.0]}) is not None


def test_timeline_spans_and_status_colors() -> None:
    pytest.importorskip("matplotlib")
    x = [0.0, 1.0, 2.0, 3.0]
    panels = [{"label": "kv", "y": [1.0, 2.0, 3.0, 2.0]}]
    f = multi_panel_timeline(
        x,
        panels,
        spans=[VSpan(1.0, 2.0, label="window")],
        phase_boundaries=[
            {"x": 0.0, "name": "pull", "duration": 1.0, "status": "SUCCESS"},
            {"x": 1.0, "name": "run", "duration": 2.0, "status": "CUSTOM"},
        ],
        status_colors={"CUSTOM": "#123456"},
    )
    assert f is not None
    # Legacy path (no durations) still renders with spans.
    f2 = multi_panel_timeline(
        x, panels, spans=[VSpan(0.5, 1.5)], phase_boundaries=[{"x": 1.0, "name": "p"}]
    )
    assert f2 is not None


def test_gantt_unknown_status_falls_back_to_palette_blue() -> None:
    pytest.importorskip("matplotlib")
    phases = [
        {"name": "pull", "status": "SUCCESS", "elapsed_s": 10.0},
        {"name": "run", "status": "MY_OWN", "elapsed_s": 5.0},
    ]
    f = gantt_chart(phases, status_colors={"MY_OWN": "#123456"})
    assert f is not None
    # The default map still resolves SUCCESS.
    assert default_status_colors()["SUCCESS"] == "#2563EB"


def test_register_chart_anchor_labels_new_types() -> None:
    figs = FigureRegistry()
    a1 = _anchor(figs, "Area chart")
    a2 = _anchor(figs, "Scatter")
    assert a1 is not None and a2 is not None
    assert len(figs) == 2


def _anchor(figs: FigureRegistry, chart_type: str) -> object:
    from fes_pdf_builder.charts import register_chart_anchor
    return register_chart_anchor(
        figs, chapter_title="Ch", chart_type=chart_type, title="t"
    )


def test_counter_increments_reexported() -> None:
    # Sanity: the transforms are importable from the package namespace.
    xs, ds = counter_increments([(0.0, 0.0), (5.0, 10.0)])
    assert xs == [5.0] and ds == [10.0]
