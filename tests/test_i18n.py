"""Language support: lookups, patterns, fallback and the translated window."""

from collections.abc import Iterator
from pathlib import Path

import pytest

from geostudio.app import create_application
from geostudio.i18n import language, set_language, tr
from geostudio.model.validation import NOT_TO_SCALE_TEXTS
from geostudio.translations import af
from geostudio.ui.main_window import MainWindow


@pytest.fixture(autouse=True)
def english_afterwards() -> Iterator[None]:
    yield
    set_language("en")


def test_english_is_unchanged() -> None:
    assert tr("Save") == "Save"


def test_exact_pattern_and_fallback() -> None:
    set_language("af")
    assert tr("Save") == "Stoor"
    assert tr("Triangle ABC") == "Driehoek ABC"
    assert tr("<b>Square ABCD</b>") == "<b>Vierkant ABCD</b>"
    assert tr("Step 2 of 6") == "Stap 2 van 6"
    assert tr("  Open a saved diagram") == "  Maak ’n gestoorde diagram oop"
    assert tr("Something nobody translated") == "Something nobody translated"


def test_unknown_language_falls_back_to_english() -> None:
    set_language("xx")
    assert language() == "en"


def test_patterns_are_valid() -> None:
    import re

    for pattern, template in af.PATTERNS:
        groups = re.compile(pattern).groups
        template.format(*range(groups))


def test_the_afrikaans_note_counts_as_not_to_scale() -> None:
    assert "nie volgens skaal geteken nie" in NOT_TO_SCALE_TEXTS


def test_window_is_translated(tmp_path: Path) -> None:
    create_application([])
    set_language("af")
    window = MainWindow(presets_path=tmp_path / "p.json")
    labels = {a.text() for a in window.toolbar.actions()}
    assert "Stoor" in labels
    assert "Kopieer vir Word" in labels
    window.confirm_discard = lambda: True  # type: ignore[method-assign]
    window.close()
