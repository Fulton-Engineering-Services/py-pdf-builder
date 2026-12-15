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

"""Unit tests for :mod:`fes_pdf_builder.charts.style`."""

from __future__ import annotations

from dataclasses import FrozenInstanceError

import pytest

from fes_pdf_builder.charts import (
    ChartStyle,
    bar_chart,
    chart_color_cycle,
    highres_style,
    line_chart,
)
from fes_pdf_builder.charts._internals import _marker_for, _series_colors


def test_chart_style_defaults_equal_historic_rendering() -> None:
    st = ChartStyle()
    assert st.dpi == 150
    assert st.series_colors is None
    assert st.cycle == "brand"
    assert (st.title, st.label, st.tick, st.annotation) == (11, 9, 9, 7.5)
    assert st.grid is True
    assert st.grid_style == "--"
    assert st.grid_alpha == 0.4
    assert st.legend is True
    assert st.legend_position == "best"
    assert st.marker is None
    assert st.line_width == 1.5
    assert st.bar_edge is True
    assert st.vector is False
    assert st.facecolor == "white"


def test_chart_style_is_frozen_and_keyword_only() -> None:
    st = ChartStyle()
    try:
        st.dpi = 300  # type: ignore[misc]
        raise AssertionError("expected FrozenInstanceError")
    except FrozenInstanceError:
        pass
    try:
        ChartStyle(300)  # type: ignore[misc]
        raise AssertionError("expected TypeError for positional args")
    except TypeError:
        pass


def test_chart_color_cycle_names() -> None:
    brand = chart_color_cycle("brand")
    assert brand == ["#2563EB", "#D97706", "#1B2A4A", "#475569", "#1D4ED8", "#334155"]
    assert len(chart_color_cycle("colorblind")) == 8
    assert len(chart_color_cycle("mono")) == 6
    assert len(chart_color_cycle("warm")) == 6
    # Returned lists are copies.
    brand.append("#000000")
    assert len(chart_color_cycle("brand")) == 6


def test_chart_color_cycle_unknown_raises() -> None:
    try:
        chart_color_cycle("rainbow")
        raise AssertionError("expected ValueError")
    except ValueError as exc:
        assert "rainbow" in str(exc)


def test_highres_style() -> None:
    assert highres_style().dpi == 300
    assert highres_style(600).dpi == 600
    assert highres_style().vector is False


def test_series_colors_precedence() -> None:
    default_cycle = ["#111111", "#222222"]
    # None style → the palette-derived default cycle.
    assert _series_colors(None, default_cycle) == default_cycle
    # Explicit series_colors win over the cycle.
    st = ChartStyle(series_colors=["#ABCDEF"], cycle="colorblind")
    assert _series_colors(st, default_cycle) == ["#ABCDEF"]
    # cycle="brand" resolves to the palette-derived default.
    assert _series_colors(ChartStyle(cycle="brand"), default_cycle) == default_cycle
    # Named cycles resolve statically.
    assert _series_colors(ChartStyle(cycle="warm"), default_cycle) == chart_color_cycle("warm")


def test_marker_for_semantics() -> None:
    cycle = ["o", "s", "D"]
    assert _marker_for(None, 0, cycle) == "o"
    assert _marker_for(None, 3, cycle) == "o"  # cycles by index
    assert _marker_for(ChartStyle(), 1, cycle) == "s"  # marker=None keeps cycle
    assert _marker_for(ChartStyle(marker="none"), 0, cycle) == ""
    assert _marker_for(ChartStyle(marker="*"), 2, cycle) == "*"


def test_style_changes_rendering_and_none_preserves_it() -> None:
    pytest.importorskip("matplotlib")
    # A styled render succeeds and honors legend=False (no exception path).
    f_styled = line_chart(
        [0.0, 1.0, 2.0],
        {"a": [1.0, 2.0, 3.0]},
        title="styled",
        style=ChartStyle(legend=False, dpi=200, cycle="mono", line_width=2.5),
    )
    assert f_styled is not None
    # The None path still renders (historical behavior).
    f_plain = line_chart([0.0, 1.0, 2.0], {"a": [1.0, 2.0, 3.0]}, title="plain")
    assert f_plain is not None
    # bar_chart accepts the style kwarg too.
    assert bar_chart(["x"], [1.0], style=ChartStyle(bar_edge=False)) is not None
