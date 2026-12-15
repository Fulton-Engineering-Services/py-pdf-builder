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

"""2-D heatmap chart."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path

from ..branding import Layout, Palette, default_layout, default_palette
from ._internals import _fallback, _figure_to_rl_image, _hex, _try_matplotlib
from .style import ChartStyle


def heatmap(
    rows: Sequence[str],
    cols: Sequence[str],
    matrix: Sequence[Sequence[float | None]],
    *,
    title: str = "",
    cell_fmt: Callable[[float], str] = lambda v: f"{v:.1f}",
    cmap_name: str = "Blues",
    width_pts: float | None = None,
    figure_height_in: float | None = None,
    layout: Layout | None = None,
    palette: Palette | None = None,
    style: ChartStyle | None = None,
    save_to: Path | None = None,
):
    """2-D heatmap with cell-level value labels.

    ``matrix[r][c]`` may be ``None`` for missing cells; those render as
    blank slate-light squares.

    Args (additions):
        style: Optional :class:`~fes_pdf_builder.charts.style.ChartStyle`
            rendering knobs; ``None`` reproduces the historical hardcoded
            rendering exactly.
        save_to: Optional path; the rendered chart is written here (PNG at
            ``style.dpi``, or SVG when ``style.vector``) before the
            flowable is wrapped. Nothing is written on the text-fallback
            paths.
    """
    layout = layout or default_layout()
    palette = palette or default_palette()
    width_pts = width_pts or layout.frame_width

    mpl = _try_matplotlib()
    if mpl is None:
        return _fallback("matplotlib not installed", palette=palette)
    plt, _ = mpl

    n_rows = len(rows)
    n_cols = len(cols)
    if n_rows == 0 or n_cols == 0:
        return _fallback("no data", palette=palette)

    if figure_height_in is None:
        figure_height_in = max(2.0, 0.35 * n_rows + 1.0)

    fig, ax = plt.subplots(figsize=(width_pts / 72.0, figure_height_in))

    title_fs = style.title if style is not None else 11
    tick_fs = style.tick if style is not None else 8
    annot_fs = style.annotation if style is not None else 7

    # Fill missing cells with NaN so matplotlib renders them as the cmap's
    # bad-value colour (we'll set that to slate_light below).
    import math

    data: list[list[float]] = []
    for r in range(n_rows):
        row_out: list[float] = []
        for c in range(n_cols):
            v = matrix[r][c] if r < len(matrix) and c < len(matrix[r]) else None
            row_out.append(float(v) if v is not None else math.nan)
        data.append(row_out)

    try:
        # matplotlib >= 3.7
        cmap = plt.colormaps.get_cmap(cmap_name).copy()
    except (AttributeError, KeyError):
        cmap = plt.cm.get_cmap(cmap_name).copy()
    cmap.set_bad(_hex(palette.slate_light))

    im = ax.imshow(data, aspect="auto", cmap=cmap)
    ax.set_xticks(list(range(n_cols)))
    ax.set_yticks(list(range(n_rows)))
    ax.set_xticklabels(
        list(cols), rotation=30, ha="right", fontsize=tick_fs, color=_hex(palette.text_dark)
    )
    ax.set_yticklabels(list(rows), fontsize=tick_fs, color=_hex(palette.text_dark))
    if title:
        ax.set_title(title, color=_hex(palette.navy), fontsize=title_fs, fontweight="bold", pad=10)

    cbar = fig.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cbar.ax.tick_params(labelsize=tick_fs, colors=_hex(palette.text_dark))

    # Cell labels (skip NaNs)
    for r in range(n_rows):
        for c in range(n_cols):
            v = data[r][c]
            if v != v:  # NaN check
                continue
            ax.text(
                c,
                r,
                cell_fmt(v),
                ha="center",
                va="center",
                fontsize=annot_fs,
                color=_hex(palette.white) if v >= im.norm.vmax * 0.6 else _hex(palette.text_dark),
            )

    ax.set_xticks([x - 0.5 for x in range(1, n_cols)], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, n_rows)], minor=True)
    ax.grid(which="minor", color=_hex(palette.slate_mid), linewidth=0.4)
    ax.tick_params(which="minor", length=0)

    return _figure_to_rl_image(
        fig, width_pts=width_pts, layout=layout, style=style, save_to=save_to
    )
