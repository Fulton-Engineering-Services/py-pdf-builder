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

"""Raster and SVG image embedding helpers."""

from __future__ import annotations

from io import BytesIO
from os import PathLike, fspath
from pathlib import Path

from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image as RLImage

from ..branding import Layout, default_layout

# ─── Image embedding ──────────────────────────────────────────────────────────


def _sniff_svg(image: str | PathLike[str] | bytes | BytesIO) -> bool:
    """Return ``True`` if ``image`` looks like an SVG document."""
    if isinstance(image, (str, PathLike)):
        return Path(fspath(image)).suffix.lower() in (".svg", ".svgz")
    head = image if isinstance(image, bytes) else _peek(image)
    stripped = head[:2048].lstrip()
    return stripped.startswith(b"<svg") or (stripped.startswith(b"<?xml") and b"<svg" in stripped)


def _peek(stream: BytesIO) -> bytes:
    """Read up to 2 KiB from a binary stream without moving its position."""
    pos = stream.tell()
    try:
        return stream.read(2048)
    finally:
        stream.seek(pos)


def _natural_size_pts(reader: ImageReader, w_px: float, h_px: float) -> tuple[float, float]:
    """Return an image's natural ``(width, height)`` in points, honouring DPI."""
    try:
        dpi_x, dpi_y = reader.getDPI()
    except Exception:  # pragma: no cover - format-dependent attribute absence
        dpi_x = dpi_y = 72.0
    dpi_x = dpi_x or 72.0
    dpi_y = dpi_y or 72.0
    return w_px * 72.0 / dpi_x, h_px * 72.0 / dpi_y


def _svg_to_png(image: str | PathLike[str] | bytes | BytesIO) -> BytesIO:  # pragma: no cover
    """Rasterize an SVG to PNG bytes using the optional ``svglib`` dependency.

    This conversion path is only exercised when ``svglib`` is installed; the
    project's default dependency set does not include it, so the happy path
    is marked ``no cover`` and the missing-dependency branch is tested
    instead.
    """
    try:
        from reportlab.graphics import renderPM
        from svglib.svglib import svg2rlg
    except ImportError as exc:
        raise ValueError(
            "SVG images are not natively supported by ReportLab. Install the "
            "optional 'svglib' package (pip install svglib) or rasterize the "
            "image to PNG/JPEG before embedding."
        ) from exc

    if isinstance(image, bytes):
        source: str | BytesIO = BytesIO(image)
    elif isinstance(image, (str, PathLike)):
        source = fspath(image)
    else:
        image.seek(0)
        source = image

    try:
        drawing = svg2rlg(source)
        if drawing is None:
            raise ValueError("svglib could not parse the SVG document.")
        buf = BytesIO()
        renderPM.drawToFile(drawing, buf, fmt="PNG", dpi=150)
        buf.seek(0)
        return buf
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError(f"Failed to rasterize SVG: {exc}") from exc


def _raster_image(
    image: str | PathLike[str] | bytes | BytesIO,
    *,
    width_pts: float | None,
    height_pts: float | None,
    max_width_pts: float | None,
    max_height_pts: float | None,
    layout: Layout,
) -> RLImage:
    """Render a raster image (PNG/JPEG/…) into a sized ReportLab flowable."""
    source: str | BytesIO = BytesIO(image) if isinstance(image, bytes) else image
    if isinstance(source, (str, PathLike)):
        source = fspath(source)
    else:
        source.seek(0)

    reader = ImageReader(source)
    w_px, h_px = reader.getSize()
    nat_w, nat_h = _natural_size_pts(reader, float(w_px), float(h_px))

    if width_pts is not None and height_pts is not None:
        w = float(width_pts)
        h = float(height_pts)
    elif width_pts is not None:
        w = float(width_pts)
        h = w * h_px / w_px
    elif height_pts is not None:
        h = float(height_pts)
        w = h * w_px / h_px
    else:
        w, h = nat_w, nat_h

    max_w = max_width_pts if max_width_pts is not None else layout.frame_width
    if w > max_w:
        scale = max_w / w
        w *= scale
        h *= scale
    if max_height_pts is not None and h > max_height_pts:
        scale = max_height_pts / h
        w *= scale
        h *= scale

    if not isinstance(source, str):
        source.seek(0)
    return RLImage(source, width=w, height=h)


def make_image(
    image: str | PathLike[str] | bytes | BytesIO,
    *,
    width_pts: float | None = None,
    height_pts: float | None = None,
    max_width_pts: float | None = None,
    max_height_pts: float | None = None,
    layout: Layout | None = None,
) -> RLImage:
    """Embed an image (PNG/JPEG/…, or SVG via optional svglib) as a flowable.

    The image's aspect ratio is preserved unless both ``width_pts`` and
    ``height_pts`` are supplied (which forces an exact size and may distort
    the image). Pass only one dimension to fix it and derive the other from
    the image's pixel ratio; pass neither to render at the natural size
    (honouring any embedded DPI), then scale down — if necessary — to fit
    ``max_width_pts`` (default: the body frame width).

    Args:
        image: Image source — a filesystem path (``str`` / ``PathLike``),
            raw ``bytes``, or a ``BytesIO`` buffer.
        width_pts: Fixed display width in points (height derived).
        height_pts: Fixed display height in points (width derived).
        max_width_pts: Maximum width; over-sized images are scaled down.
            Defaults to ``layout.frame_width``.
        max_height_pts: Optional maximum height; over-tall images are
            scaled down proportionally.
        layout: Page geometry; defaults to :func:`default_layout`.

    Returns:
        A :class:`reportlab.platypus.Image` flowable ready to append to a
        story.
    """
    layout = layout or default_layout()
    if _sniff_svg(image):
        png = _svg_to_png(image)
        return _raster_image(  # pragma: no cover — SVG path needs svglib
            png,
            width_pts=width_pts,
            height_pts=height_pts,
            max_width_pts=max_width_pts,
            max_height_pts=max_height_pts,
            layout=layout,
        )
    return _raster_image(
        image,
        width_pts=width_pts,
        height_pts=height_pts,
        max_width_pts=max_width_pts,
        max_height_pts=max_height_pts,
        layout=layout,
    )
