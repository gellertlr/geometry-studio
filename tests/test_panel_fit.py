"""The right-hand panel must never need sideways scrolling, in either language."""

from collections.abc import Iterator

import pytest
from PySide6.QtWidgets import QWidget

from geostudio.app import create_application
from geostudio.i18n import set_language
from geostudio.ui.main_window import MainWindow
from geostudio.ui.sections import Section
from geostudio.ui.shape_gallery import catalogue
from geostudio.ui.theme import apply_theme


@pytest.fixture
def english_afterwards() -> Iterator[None]:
    yield
    set_language("en")


@pytest.mark.parametrize("language", ["en", "af"])
def test_every_panel_fits_its_width(language: str, english_afterwards: None) -> None:
    app = create_application([])
    apply_theme(app, "light")
    set_language(language)
    window = MainWindow()
    window.resize(1100, 800)  # a narrow window
    window.show()
    app.processEvents()
    too_wide: list[str] = []
    for group, entries in catalogue():
        for title, make in entries:
            window.editor.add_shape(make)
            app.processEvents()
            app.processEvents()
            for section in window.panel.findChildren(Section):
                section.header.setChecked(True)
            app.processEvents()
            body = window.panel.widget()
            assert isinstance(body, QWidget)
            if body.minimumSizeHint().width() > window.panel.viewport().width():
                too_wide.append(f"{group}/{title}")
            window.editor.delete_selected()
            app.processEvents()
    window.confirm_discard = lambda: True  # type: ignore[method-assign]
    window.close()
    assert too_wide == []
