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

"""Unicode glyph coverage for ReportLab chassis styles.

ReportLab's built-in Helvetica ships WinAnsi coverage only: glyphs study
docs use (≫ ≈ → − ≥, sidebar ▸) render as ■ silently — the build succeeds
and the text is wrong. matplotlib's bundled DejaVu covers them.
:func:`register_unicode_fonts` registers DejaVu under the Helvetica family
names the chassis styles use (Helvetica, Helvetica-Bold, Helvetica-Oblique,
Helvetica-BoldOblique, Courier), so every style's text renders with full
coverage.

Opt-in: call it once before building a report whose text may contain those
glyphs. The function is idempotent and degrades to ``False`` on any failure
(missing matplotlib, missing font files, registration error) — a missing
glyph box is recoverable, a dead report is not.
"""

from __future__ import annotations

__all__ = ["register_unicode_fonts"]

_REGISTERED = False

# Chassis family name -> matplotlib-bundled DejaVu font file.
_FAMILY_FILES = {
    "Helvetica": "DejaVuSans.ttf",
    "Helvetica-Bold": "DejaVuSans-Bold.ttf",
    "Helvetica-Oblique": "DejaVuSans-Oblique.ttf",
    "Helvetica-BoldOblique": "DejaVuSans-BoldOblique.ttf",
    "Courier": "DejaVuSansMono.ttf",
}


def register_unicode_fonts() -> bool:
    """Register matplotlib's DejaVu fonts under the Helvetica family names.

    Returns ``True`` when the DejaVu family is in place (registered by this
    call or an earlier one) and ``False`` on any failure. Never raises.
    """
    global _REGISTERED
    if _REGISTERED:
        return True
    try:
        from pathlib import Path

        import matplotlib
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont

        ttf_dir = Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf"
        registered = set(pdfmetrics.getRegisteredFontNames())
        for name, filename in _FAMILY_FILES.items():
            path = ttf_dir / filename
            if path.is_file() and name not in registered:
                pdfmetrics.registerFont(TTFont(name, str(path)))
        # Map the family so ReportLab's bold/italic style resolution lands on
        # the registered DejaVu variants instead of the built-in metrics.
        pdfmetrics.registerFontFamily(
            "Helvetica",
            normal="Helvetica",
            bold="Helvetica-Bold",
            italic="Helvetica-Oblique",
            boldItalic="Helvetica-BoldOblique",
        )
    except Exception:
        return False
    _REGISTERED = True
    return True
