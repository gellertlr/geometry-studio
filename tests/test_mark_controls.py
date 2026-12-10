"""Tick and arrow controls are greyed out, with a hint, wherever nothing could match."""

from collections.abc import Iterator

import pytest
from PySide6.QtWidgets import QSpinBox

from geostudio.app import create_application
from geostudio.model.document import Diagram
from geostudio.model.factory import new_angle_setup, new_circle, new_line, new_parallels
from geostudio.model.shapes import AngleSetupKind, ElementKind
from geostudio.render.layout import layout
from geostudio.render.primitives import Path as Stroke
from geostudio.render.style import EXAM
from geostudio.ui.canvas import Target
from geostudio.ui.main_window import MainWindow
from geostudio.ui.sections import Section
from geostudio.ui.theme import apply_light_theme


@pytest.fixture
def window() -> Iterator[MainWindow]:
    app = create_application([])
    apply_light_theme(app)
    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    yield window
    window.confirm_discard = lambda: True  # type: ignore[method-assign]
    window.close()


def boxes(window: MainWindow) -> dict[str, QSpinBox]:
    window.panel.rebuild()
    for section in window.panel.findChildren(Section):
        section.header.setChecked(True)
    return {b.objectName(): b for b in window.panel.findChildren(QSpinBox)}


def test_a_single_line_has_both_controls_greyed_out(window: MainWindow) -> None:
    window.editor.add_shape(lambda sid, used: new_line(sid))
    spin = boxes(window)
    for name in ("line_ticks", "line_arrows"):
        assert not spin[name].isEnabled()
        assert "square or rectangle" in spin[name].toolTip()


def test_rays_of_an_angle_are_greyed_out(window: MainWindow) -> None:
    window.editor.add_shape(lambda sid, used: new_angle_setup(sid, AngleSetupKind.AT_POINT))
    spin = boxes(window)
    marks = [b for n, b in spin.items() if n.startswith("ray") and n.endswith("_ticks")]
    assert marks and not any(b.isEnabled() for b in marks)


def test_parallel_lines_may_be_marked_but_the_transversal_may_not(window: MainWindow) -> None:
    window.editor.add_shape(lambda sid, used: new_parallels(sid, 2))
    spin = boxes(window)
    assert spin["line0_ticks"].isEnabled() and spin["line0_arrows"].isEnabled()
    assert not spin["line2_ticks"].isEnabled() and not spin["line2_arrows"].isEnabled()


def test_a_lone_chord_is_greyed_out_but_two_radii_are_not(window: MainWindow) -> None:
    window.editor.add_shape(lambda sid, used: new_circle(sid, ElementKind.CHORD))
    assert not boxes(window)["e0_ticks"].isEnabled()
    window.editor.delete_selected()
    window.editor.add_shape(lambda sid, used: new_circle(sid, ElementKind.RADIUS))
    assert not boxes(window)["e0_ticks"].isEnabled()  # nothing to be equal to yet
    window.editor.delete_selected()
    window.editor.add_shape(
        lambda sid, used: new_circle(sid, ElementKind.RADIUS, ElementKind.RADIUS)
    )
    assert boxes(window)["e0_ticks"].isEnabled()


def test_the_right_click_menu_of_a_single_line_is_greyed_out(window: MainWindow) -> None:
    line = window.editor.add_shape(lambda sid, used: new_line(sid))
    menu = window.canvas.context_menu(Target("side", line.id, 0, ""))
    for title in ("One equal-side mark", "Parallel arrow >"):
        entry = next(a for a in menu.actions() if a.text() == title)
        assert not entry.isEnabled()


def strokes_shorter_than(diagram: Diagram, length: float) -> int:
    return sum(
        1
        for p in layout(diagram, EXAM)
        if isinstance(p, Stroke)
        and len(p.points) == 2
        and (p.points[1] - p.points[0]).length <= length
    )


def test_ticks_on_a_diameter_or_sector_mark_both_of_its_radii() -> None:
    for kind in (ElementKind.DIAMETER, ElementKind.SECTOR):
        circle = new_circle("c", kind)
        circle.elements[0].mark.ticks = 1
        assert strokes_shorter_than(Diagram([circle]), EXAM.tick_length + 1e-6) == 2
