"""The friendlier front end: start card, shape bar, search, label editing, settings."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QPushButton, QToolButton

from geostudio.app import create_application
from geostudio.model.shapes import Triangle, TriangleKind
from geostudio.ui.icons import icon
from geostudio.ui.main_window import MainWindow
from geostudio.ui.theme import apply_light_theme


@pytest.fixture
def window(tmp_path: Path) -> Iterator[MainWindow]:
    app = create_application([])
    apply_light_theme(app)
    window = MainWindow(presets_path=tmp_path / "presets.json")
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    yield window
    window.close()


def bar_button(window: MainWindow, name: str) -> QToolButton:
    button = window.shape_bar.findChild(QToolButton, name)
    assert button is not None
    return button


def test_every_icon_draws(window: MainWindow) -> None:
    from geostudio.ui import icons

    for name in icons._DRAWINGS:
        assert not icon(name).pixmap(24, 24).isNull(), name


def test_start_card_shows_only_on_an_empty_canvas(window: MainWindow) -> None:
    assert window.welcome.isVisible()
    window.editor.add_triangle(TriangleKind.SCALENE)
    assert not window.welcome.isVisible()
    window.editor.history.undo()
    assert window.welcome.isVisible()


def test_start_card_example_loads_a_template(window: MainWindow) -> None:
    button = next(
        b for b in window.welcome.findChildren(QPushButton) if b.text() == "Circle with tangent"
    )
    button.click()
    QApplication.processEvents()
    assert window.editor.diagram.shapes and not window.welcome.isVisible()


def test_shape_bar_follows_the_selection_and_works(window: MainWindow) -> None:
    assert not window.shape_bar.isVisible()
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    assert window.shape_bar.isVisible()
    bar = window.shape_bar.geometry()
    assert window.canvas.rect().contains(bar)
    before = list(window.editor.diagram.shapes[0].points)  # type: ignore[union-attr]
    bar_button(window, "flip").click()
    assert window.editor.diagram.shapes[0].points != before  # type: ignore[union-attr]
    bar_button(window, "duplicate").click()
    assert len(window.editor.diagram.shapes) == 2
    bar_button(window, "trash").click()
    assert len(window.editor.diagram.shapes) == 1
    window.editor.select(None)
    assert not window.shape_bar.isVisible()


def test_shape_bar_hides_while_dragging(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    shape = window.editor.diagram.shapes[0]
    start = window.canvas.to_screen(shape.points[1])  # type: ignore[union-attr]
    for kind, at in (
        (QEvent.Type.MouseButtonPress, start),
        (QEvent.Type.MouseMove, start + QPointF(30, -20)),
    ):
        event = QMouseEvent(
            kind,
            at,
            window.canvas.mapToGlobal(at),
            Qt.MouseButton.LeftButton,
            Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )
        QApplication.sendEvent(window.canvas, event)
    assert not window.shape_bar.isVisible()


def test_gallery_search_filters_and_hides_empty_headings(window: MainWindow) -> None:
    gallery, search = window.gallery, window.gallery_panel.search
    search.setText("parallel")
    visible = [
        gallery.item(r).text() for r in range(gallery.count()) if not gallery.item(r).isHidden()
    ]
    assert visible and all(
        "parallel" in t.lower() or t in ("Lines & Angles", "Quadrilaterals") for t in visible
    )
    assert "Triangles" not in visible
    search.setText("")
    assert not any(gallery.item(r).isHidden() for r in range(gallery.count()))


def test_double_click_a_label_retypes_it(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    triangle = window.editor.diagram.shapes[0]
    assert isinstance(triangle, Triangle)
    from geostudio.ui.canvas import Target

    box = window.canvas.edit_label(Target("label", triangle.id, 0, "vertex"))
    assert isinstance(box, QLineEdit) and box.text() == "A"
    box.setText("P")
    box.editingFinished.emit()
    QApplication.processEvents()
    shape = window.editor.diagram.shapes[0]
    assert isinstance(shape, Triangle) and shape.vertices[0].label == "P"
    assert window.canvas.findChild(QLineEdit, "label_editor") is None


def test_settings_pop_up_holds_the_choices(window: MainWindow) -> None:
    button = next(b for b in window.toolbar.findChildren(QToolButton) if b.text() == "Settings")
    actions = [a.text() for a in button.menu().actions()]
    assert "Stick to other shapes" in actions and "Show grid" in actions


def test_plain_toolbar_wording(window: MainWindow) -> None:
    names = [b.text() for b in window.toolbar.findChildren(QToolButton)]
    for wanted in ("New", "Open", "Save", "Undo", "Redo", "Copy for Word", "Save picture"):
        assert wanted in names


def test_hint_follows_selection(window: MainWindow) -> None:
    assert "Click a shape" in window.hint_label.text()
    window.editor.add_triangle(TriangleKind.SCALENE)
    assert "blue square" in window.hint_label.text()
