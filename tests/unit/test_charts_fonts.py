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

"""Unit tests for :func:`fes_pdf_builder.charts.register_unicode_fonts`."""

from __future__ import annotations

import pytest
from reportlab.pdfbase import pdfmetrics

from fes_pdf_builder.charts import fonts as fonts_mod
from fes_pdf_builder.charts import register_unicode_fonts


@pytest.fixture(autouse=True)
def _reset_registration_flag():
    """Each test starts from an unregistered state."""
    fonts_mod._REGISTERED = False
    yield
    fonts_mod._REGISTERED = False


def test_register_unicode_fonts_returns_true_and_is_idempotent() -> None:
    first = register_unicode_fonts()
    second = register_unicode_fonts()
    assert first is True
    assert second is True
    # The DejaVu faces are registered under the chassis family names.
    names = set(pdfmetrics.getRegisteredFontNames())
    assert "Helvetica" in names
    assert "Helvetica-Bold" in names


def test_register_unicode_fonts_degrades_to_false_never_raises(monkeypatch) -> None:
    # Force the registration loop to actually run (an earlier test may
    # have registered the names process-wide) AND fail at the source:
    # TTFont construction is what loads the font file.
    from reportlab.pdfbase import ttfonts

    monkeypatch.setattr(pdfmetrics, "getRegisteredFontNames", lambda: set())

    def _boom(*args, **kwargs):
        raise RuntimeError("font loading exploded")

    monkeypatch.setattr(ttfonts, "TTFont", _boom)
    assert register_unicode_fonts() is False
    # The flag stays unset so a later call can retry.
    assert fonts_mod._REGISTERED is False


def test_register_unicode_fonts_family_names_cover_chassis(monkeypatch) -> None:
    # The chassis styles use these five family names; all must be mapped.
    registered: list[str] = []
    monkeypatch.setattr(
        pdfmetrics, "registerFont", lambda font: registered.append(getattr(font, "fontName", "?"))
    )
    monkeypatch.setattr(
        pdfmetrics, "registerFontFamily", lambda *args, **kwargs: None
    )
    # Order-independence: force the loop to run even if names are
    # already registered process-wide by an earlier test.
    monkeypatch.setattr(pdfmetrics, "getRegisteredFontNames", lambda: set())
    assert register_unicode_fonts() is True
    assert set(registered) <= {
        "Helvetica",
        "Helvetica-Bold",
        "Helvetica-Oblique",
        "Helvetica-BoldOblique",
        "Courier",
    }
    assert registered  # the loop actually registered something
