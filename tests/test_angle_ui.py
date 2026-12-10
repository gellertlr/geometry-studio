"""The single Angle shape and the rule that a square only marks a real right angle."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from PySide6.QtWidgets import QComboBox

from geostudio.app import create_application
from geostudio.model.shapes import AngleSetup, Triangle, TriangleKind
from geostudio.ui.canvas import Target
from geostudio.ui.main_window import MainWindow
from geostudio.ui.sections import Section
from geostudio.ui.shape_gallery import catalogue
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
    window.confirm_discard = lambda: True  # type: ignore[method-assign]
    window.close()


def mark_choices(window: MainWindow, name: str) -> list[str]:
    window.panel.rebuild()
    for section in window.panel.findChildren(Section):
        section.header.setChecked(True)
    box = window.panel.findChild(QComboBox, name)
    assert box is not None
    return [box.itemText(i) for i in range(box.count())]


def test_gallery_has_one_angle_entry() -> None:
    group = dict(catalogue())["Lines & Angles"]
    titles = [title for title, _ in group]
    assert titles.count("Angle") == 1
    assert not any(t.endswith(" angle") for t in titles)


def test_right_angle_mark_only_on_a_right_angle(window: MainWindow) -> None:
    triangle = window.editor.add_triangle(TriangleKind.SCALENE)
    assert "Right angle" not in mark_choices(window, "angle0_style")
    menu = window.canvas.context_menu(Target("angle", triangle.id, 0, ""))
    assert "Right angle (little square)" not in [a.text() for a in menu.actions()]

    window.editor.select(None)
    right = window.editor.add_triangle(TriangleKind.RIGHT)
    assert isinstance(right, Triangle)
    special = right.special_vertex
    assert "Right angle" in mark_choices(window, f"angle{special}_style")
    menu = window.canvas.context_menu(Target("angle", right.id, special, ""))
    assert "Right angle (little square)" in [a.text() for a in menu.actions()]


def test_single_angle_panel_has_no_type_choice(window: MainWindow) -> None:
    make = next(m for t, m in dict(catalogue())["Lines & Angles"] if t == "Angle")
    shape = window.editor.add_shape(make)
    assert isinstance(shape, AngleSetup)
    window.panel.rebuild()
    assert window.panel.findChild(QComboBox, "angle_type") is None
