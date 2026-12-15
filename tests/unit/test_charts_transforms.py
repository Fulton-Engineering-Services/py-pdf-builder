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

"""Unit tests for :mod:`fes_pdf_builder.charts.transforms`."""

from __future__ import annotations

from fes_pdf_builder.charts import counter_delta_rate, counter_increments


def test_counter_increments_positive_deltas_only() -> None:
    samples = [(0.0, 100.0), (10.0, 150.0), (20.0, 150.0), (30.0, 100.0), (40.0, 250.0)]
    xs, deltas = counter_increments(samples)
    # x is the interval-end time; flat (20s) and reset (30s) intervals drop.
    assert xs == [10.0, 40.0]
    assert deltas == [50.0, 150.0]


def test_counter_increments_empty_and_single() -> None:
    assert counter_increments([]) == ([], [])
    assert counter_increments([(5.0, 1.0)]) == ([], [])


def test_counter_increments_x_is_interval_end() -> None:
    xs, _ = counter_increments([(1.0, 0.0), (2.0, 5.0), (3.0, 9.0)])
    assert xs == [2.0, 3.0]


def test_counter_delta_rate_is_per_second() -> None:
    # 50 tokens over 10 s → 5 tokens/second (NOT per minute).
    samples = [(0.0, 100.0), (10.0, 150.0), (20.0, 150.0), (30.0, 100.0), (40.0, 250.0)]
    xs, rates = counter_delta_rate(samples)
    assert xs == [10.0, 40.0]
    assert rates == [5.0, 15.0]
    # Same x alignment as counter_increments.
    xs_inc, _ = counter_increments(samples)
    assert xs == xs_inc


def test_counter_delta_rate_drops_nonpositive_elapsed() -> None:
    # Duplicate timestamp → dt == 0 → dropped (no ZeroDivisionError).
    samples = [(0.0, 100.0), (0.0, 150.0), (5.0, 200.0)]
    xs, rates = counter_delta_rate(samples)
    assert xs == [5.0]
    assert rates == [10.0]


def test_counter_delta_rate_negative_delta_dropped() -> None:
    samples = [(0.0, 100.0), (10.0, 50.0), (20.0, 80.0)]
    xs, rates = counter_delta_rate(samples)
    assert xs == [20.0]
    assert rates == [3.0]  # (80-50)/10


def test_counter_delta_rate_empty_and_single() -> None:
    assert counter_delta_rate([]) == ([], [])
    assert counter_delta_rate([(1.0, 2.0)]) == ([], [])


def test_counter_delta_rate_accepts_int_samples() -> None:
    xs, rates = counter_delta_rate([(0, 0), (4, 40)])
    assert xs == [4.0]
    assert rates == [10.0]
