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

"""Pure counter-sample transforms for rate-of-change charts.

Counter series (cumulative tokens, cumulative requests) are monotone-ish
raw material for throughput charts. Both functions here are domain-free:
they take ``(t, v)`` samples and return aligned ``(xs, values)`` lists.
Ratio-of-increments math stays caller-side, so the domain decision (which
counters to divide) belongs to the consumer.

**Units discipline:** :func:`counter_delta_rate` is per SECOND by default —
the rate is a counter delta divided by elapsed seconds. Carry the units in
the chart ylabel (``"tokens / second"``); a per-minute ``*60`` has cost
this study hours of debugging before.
"""

from __future__ import annotations

from collections.abc import Sequence

__all__ = ["Sample", "counter_delta_rate", "counter_increments"]

#: One counter sample: ``(time, cumulative value)``.
Sample = tuple[float, float]


def counter_increments(samples: Sequence[Sample]) -> tuple[list[float], list[float]]:
    """Return successive positive counter deltas with interval-end times.

    ``xs[i]`` is the time of the sample that ended the interval and
    ``deltas[i]`` the value increase over it. Intervals whose delta is
    zero or negative (counter resets, flat stretches) are dropped. Fewer
    than two samples yield two empty lists.
    """
    xs: list[float] = []
    deltas: list[float] = []
    prev_t: float | None = None
    prev_v: float | None = None
    for t, v in samples:
        tf = float(t)
        vf = float(v)
        if prev_t is not None and prev_v is not None:
            delta = vf - prev_v
            if delta > 0:
                xs.append(tf)
                deltas.append(delta)
        prev_t = tf
        prev_v = vf
    return xs, deltas


def counter_delta_rate(samples: Sequence[Sample]) -> tuple[list[float], list[float]]:
    """Return per-second counter rates with interval-end times.

    ``rates[i] = delta / elapsed_seconds`` for the interval ending at
    ``xs[i]``. Intervals with a zero/negative counter delta or a non-positive
    elapsed time are dropped — the same intervals :func:`counter_increments`
    drops, so the two functions stay x-aligned. **Rates are per second**;
    put the units in the ylabel (``"tokens / second"``). Fewer than two
    samples yield two empty lists.
    """
    xs: list[float] = []
    rates: list[float] = []
    prev_t: float | None = None
    prev_v: float | None = None
    for t, v in samples:
        tf = float(t)
        vf = float(v)
        if prev_t is not None and prev_v is not None:
            dt = tf - prev_t
            dv = vf - prev_v
            if dv > 0 and dt > 0:
                xs.append(tf)
                rates.append(dv / dt)
        prev_t = tf
        prev_v = vf
    return xs, rates
