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

"""Unit tests for :mod:`fes_pdf_builder.charts`."""

from __future__ import annotations

from pathlib import Path

import pytest
from pytest import MonkeyPatch

from fes_pdf_builder.charts import (
    ChartStyle,
    bar_chart,
    gantt_chart,
    grouped_bar_chart,
    heatmap,
    line_chart,
    multi_panel_timeline,
    register_chart_anchor,
)
from fes_pdf_builder.toc import FigureRegistry


def test_bar_chart_returns_flowable() -> None:
    f = bar_chart(["a", "b", "c"], [1.0, 2.0, 3.0], title="Test")
    assert f is not None


def test_grouped_bar_chart_returns_flowable() -> None:
    f = grouped_bar_chart(
        groups=["g4dn", "g5", "g6"],
        series={"q4q4": [10, 20, 30], "q8q8": [12, 22, 32]},
        title="Tokens/sec",
        ylabel="tok/s",
    )
    assert f is not None


def test_line_chart_returns_flowable() -> None:
    f = line_chart(
        x=[2048, 8192, 32768],
        series={"decode": [100, 80, 40], "prefill": [5000, 4500, 3800]},
        title="vs depth",
        log_x=True,
    )
    assert f is not None


def test_heatmap_returns_flowable() -> None:
    rows = ["g4dn.xlarge", "g5.xlarge"]
    cols = ["gemma4-e2b", "gemma4-e4b"]
    matrix: list[list[float | None]] = [[100.0, 80.0], [None, 75.5]]
    f = heatmap(rows, cols, matrix, title="decode tok/s", cmap_name="Blues")
    assert f is not None


def test_gantt_chart_returns_flowable() -> None:
    phases = [
        {"name": "build", "status": "SUCCESS", "elapsed_s": 120.0},
        {"name": "bench", "status": "SUCCESS", "elapsed_s": 3600.0},
        {"name": "niah", "status": "SKIPPED", "elapsed_s": 0.0},
    ]
    f = gantt_chart(phases, title="Phase timing")
    assert f is not None


def test_multi_panel_timeline_returns_flowable() -> None:
    x = [0.0, 1.0, 2.0, 3.0]
    panels = [
        {"label": "GPU util %", "y": [10.0, 80.0, 90.0, 20.0]},
        {"label": "VRAM MiB", "y": [1000.0, 15000.0, 15000.0, 1000.0]},
    ]
    f = multi_panel_timeline(x, panels, title="GPU telemetry")
    assert f is not None


def test_register_chart_anchor_advances_registry() -> None:
    figs = FigureRegistry()
    anchor = register_chart_anchor(
        figs, chapter_title="Chapter 1", chart_type="Bar chart", title="decode tok/s"
    )
    assert len(figs) == 1
    assert figs.entries[0].fig_key == "fig_001"
    assert anchor.__class__.__name__ == "FigureAnchor"


def test_style_none_preserves_historic_rendering() -> None:
    """The backward-compat invariant: ``style=None`` ≡ current behavior."""
    pytest.importorskip("matplotlib")
    f_none = line_chart([0.0, 1.0, 2.0], {"a": [1.0, 2.0, 3.0]}, title="t")
    assert type(f_none).__name__ == "Image"
    # An explicit default-constructed ChartStyle renders the same shape of
    # flowable (defaults equal the historical hardcoded values).
    f_default = line_chart(
        [0.0, 1.0, 2.0], {"a": [1.0, 2.0, 3.0]}, title="t", style=ChartStyle()
    )
    assert type(f_default).__name__ == "Image"
    # Every legacy chart still renders with style=None.
    assert bar_chart(["a"], [1.0]) is not None
    assert grouped_bar_chart(["g"], {"s": [1.0]}) is not None
    assert heatmap(["r"], ["c"], [[1.0]]) is not None
    assert (
        gantt_chart([{"name": "p", "status": "SUCCESS", "elapsed_s": 1.0}]) is not None
    )
    assert multi_panel_timeline([0.0, 1.0], [{"label": "l", "y": [1.0, 2.0]}]) is not None


def test_vector_falls_back_to_png_when_svglib_missing(monkeypatch: MonkeyPatch) -> None:
    """vector=True degrades to a PNG raster when svglib cannot be imported."""
    pytest.importorskip("matplotlib")
    import builtins

    real_import = builtins.__import__

    def _no_svglib(name, *args, **kwargs):
        if name.startswith("svglib"):
            raise ImportError("svglib not installed (simulated)")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _no_svglib)
    f = line_chart(
        [0.0, 1.0, 2.0],
        {"a": [1.0, 2.0, 3.0]},
        style=ChartStyle(vector=True),
    )
    assert type(f).__name__ == "Image"


def test_vector_falls_back_to_png_when_svg_parse_fails(monkeypatch: MonkeyPatch) -> None:
    """svg2rlg returning None also degrades to the PNG raster path."""
    pytest.importorskip("matplotlib")
    pytest.importorskip("svglib")
    import svglib.svglib as svglib_mod

    monkeypatch.setattr(svglib_mod, "svg2rlg", lambda buf: None)
    f = line_chart(
        [0.0, 1.0, 2.0],
        {"a": [1.0, 2.0, 3.0]},
        style=ChartStyle(vector=True),
    )
    assert type(f).__name__ == "Image"


def test_save_to_writes_png_sidecar(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    out = tmp_path / "nested" / "chart.png"
    f = line_chart([0.0, 1.0], {"a": [1.0, 2.0]}, save_to=out)
    assert type(f).__name__ == "Image"
    assert out.is_file()
    assert out.stat().st_size > 0
    # PNG magic bytes.
    assert out.read_bytes()[:4] == b"\x89PNG"


def test_save_to_writes_svg_sidecar_when_vector(tmp_path: Path) -> None:
    pytest.importorskip("matplotlib")
    pytest.importorskip("svglib")
    out = tmp_path / "chart.svg"
    f = line_chart([0.0, 1.0], {"a": [1.0, 2.0]}, style=ChartStyle(vector=True), save_to=out)
    assert type(f).__name__ == "Drawing"
    assert out.is_file()
    assert b"<svg" in out.read_bytes()[:200]
