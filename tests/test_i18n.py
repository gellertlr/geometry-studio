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


def test_language_switches_live_both_ways_keeping_the_diagram(tmp_path: Path) -> None:
    from PySide6.QtWidgets import QApplication

    from geostudio.model.shapes import TriangleKind

    create_application([])
    english = MainWindow(presets_path=tmp_path / "p.json")
    english.show()
    shape = english.editor.add_triangle(TriangleKind.SCALENE)
    english.editor.edit(lambda s: s.look.update({"colour": "#aa0000"}), shape.id)
    editor = english.editor
    steps = len(editor.history._done)

    def current() -> MainWindow:
        windows = [
            w for w in QApplication.topLevelWidgets() if isinstance(w, MainWindow) and w.isVisible()
        ]
        assert len(windows) == 1
        return windows[0]

    def switch(window: MainWindow, code: str) -> MainWindow:
        window.language_box.setCurrentIndex(window.language_box.findData(code))
        window.set_language_choice()
        QApplication.processEvents()
        return current()

    afrikaans = switch(english, "af")
    assert afrikaans is not english
    assert "Stoor" in {a.text() for a in afrikaans.toolbar.actions()}
    assert afrikaans.menuBar().actions()[0].text() == "&Lêer"
    assert afrikaans.language_box.currentData() == "af"
    assert afrikaans.editor is editor
    assert editor.diagram.shape(shape.id).look == {"colour": "#aa0000"}
    assert len(editor.history._done) == steps
    assert editor.selected is not None

    back = switch(afrikaans, "en")
    assert "Save" in {a.text() for a in back.toolbar.actions()}
    assert back.menuBar().actions()[0].text() == "&File"

    again = switch(back, "af")
    assert "Stoor" in {a.text() for a in again.toolbar.actions()}
    editor.history.undo()  # the history still works after two switches
    assert editor.diagram.shape(shape.id).look == {}
    again._replaced = True
    again.close()
