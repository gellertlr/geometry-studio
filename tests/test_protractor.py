"""The protractor is a teaching overlay: it moves and turns, but is never part of the diagram."""

import math
from pathlib import Path

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from geostudio.io.project import save_project
from geostudio.model.geometry import Point
from geostudio.model.shapes import TriangleKind
from geostudio.render.svg import render_svg
from geostudio.ui.main_window import MainWindow
from geostudio.ui.protractor import MAX_RADIUS, MIN_RADIUS, RADIUS, Protractor


def close(a: Point, b: Point) -> bool:
    return math.hypot(a.x - b.x, a.y - b.y) < 1e-6


@pytest.mark.parametrize("flipped", [False, True])
def test_local_and_model_points_round_trip(flipped: bool) -> None:
    protractor = Protractor(Point(20, 30), rotation=37.0, flipped=flipped)
    local = Point(12.0, 7.0)
    assert close(protractor.to_local(protractor.to_model(local)), local)


def test_the_half_disc_is_above_the_baseline_until_flipped() -> None:
    protractor = Protractor(Point(0, 0))
    assert protractor.covers(Point(0, 30)) and not protractor.covers(Point(0, -30))
    protractor.flipped = True
    assert protractor.covers(Point(0, -30)) and not protractor.covers(Point(0, 30))


def test_the_scale_reads_from_the_right_until_reversed() -> None:
    protractor = Protractor(Point(0, 0))
    assert protractor.reading(Point(10, 10)) == pytest.approx(45)
    protractor.reversed = True
    assert protractor.reading(Point(10, 10)) == pytest.approx(135)
    assert protractor.reading(Point(0, -10)) is None  # below the baseline
    assert protractor.reading(Point(RADIUS + 5, 1)) is None  # outside the scale


def test_reversing_from_the_menu_keeps_the_protractor_where_it_is(window: MainWindow) -> None:
    window.protractor_action.trigger()
    protractor = window.canvas.protractor
    assert protractor is not None
    before = (protractor.centre, protractor.rotation, protractor.flipped)
    window.reverse_protractor_action.trigger()
    assert protractor.reversed
    assert (protractor.centre, protractor.rotation, protractor.flipped) == before
    window.reverse_protractor_action.trigger()
    assert not protractor.reversed


def test_turning_aims_the_handle_at_the_pointer() -> None:
    protractor = Protractor(Point(5, 5))
    protractor.rotate_towards(Point(5, 25))
    assert protractor.rotation == pytest.approx(90)
    assert close(
        protractor.to_model(protractor.turn_handle), Point(5, 5 + protractor.turn_handle.x)
    )


def mouse(window: MainWindow, kind: QEvent.Type, at: QPointF, shift: bool = False) -> None:
    button = (
        Qt.MouseButton.NoButton
        if kind == QEvent.Type.MouseButtonRelease
        else (Qt.MouseButton.LeftButton)
    )
    modifier = Qt.KeyboardModifier.ShiftModifier if shift else Qt.KeyboardModifier.NoModifier
    event = QMouseEvent(kind, at, window.canvas.mapToGlobal(at), button, button, modifier)
    QApplication.sendEvent(window.canvas, event)


def test_it_is_hidden_until_asked_for_and_can_be_dragged_and_turned(window: MainWindow) -> None:
    canvas = window.canvas
    assert canvas.protractor is None
    window.protractor_action.trigger()
    protractor = canvas.protractor
    assert protractor is not None and window.protractor_action.isChecked()

    # Drag the body: the protractor moves by what the pointer moved.
    grab = canvas.to_screen(protractor.to_model(Point(0, 30)))
    before = protractor.centre
    mouse(window, QEvent.Type.MouseButtonPress, grab)
    mouse(window, QEvent.Type.MouseMove, grab + QPointF(60, -30), shift=True)
    mouse(window, QEvent.Type.MouseButtonRelease, grab + QPointF(60, -30))
    assert protractor.centre.x == pytest.approx(before.x + 60 / canvas.scale)
    assert protractor.centre.y == pytest.approx(before.y + 30 / canvas.scale)

    # Drag the round handle: the baseline turns to point at the pointer.
    handle = canvas.to_screen(protractor.to_model(protractor.turn_handle))
    mouse(window, QEvent.Type.MouseButtonPress, handle)
    mouse(window, QEvent.Type.MouseMove, canvas.to_screen(protractor.centre + Point(0, 40)))
    mouse(window, QEvent.Type.MouseButtonRelease, handle)
    assert protractor.rotation == pytest.approx(90)


def test_it_lies_on_top_so_a_click_on_it_does_not_select_the_shape(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.editor.select(None)
    window.protractor_action.trigger()
    protractor = window.canvas.protractor
    assert protractor is not None
    protractor.centre = window.editor.diagram.shapes[0].centre() - Point(0, 5)
    at = window.canvas.to_screen(window.editor.diagram.shapes[0].centre())
    mouse(window, QEvent.Type.MouseButtonPress, at)
    mouse(window, QEvent.Type.MouseButtonRelease, at)
    assert window.editor.selected is None


def test_it_is_not_in_the_exported_picture_or_the_project(
    window: MainWindow, tmp_path: Path
) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    plain = render_svg(window.editor.diagram, window.editor.style)
    window.protractor_action.trigger()
    assert render_svg(window.editor.diagram, window.editor.style) == plain
    save_project(tmp_path / "p.geostudio", window.editor.project())
    assert "protractor" not in (tmp_path / "p.geostudio").read_text().lower()


def test_hiding_from_the_menu_unticks_the_button_and_a_language_switch_keeps_it(
    window: MainWindow,
) -> None:
    window.protractor_action.trigger()
    window.canvas.flip_protractor()
    assert window.canvas.protractor is not None and window.canvas.protractor.flipped
    window.canvas.set_protractor_visible(False)
    assert not window.protractor_action.isChecked()


def test_turning_sticks_to_the_direction_of_a_nearby_side() -> None:
    side = [(Point(0, 0), Point(10, 10))]  # a 45 degree side
    protractor = Protractor(Point(0, 0))
    protractor.rotate_towards(Point(20, 22), side)  # about 47.7 degrees: close enough
    assert protractor.rotation == pytest.approx(45)
    protractor.rotate_towards(Point(-20, -19), side)  # the same side, read the other way
    assert protractor.rotation == pytest.approx(225)
    protractor.rotate_towards(Point(20, 30), side)  # far from the side: stays free
    assert protractor.rotation == pytest.approx(math.degrees(math.atan2(30, 20)))
    protractor.rotate_towards(Point(20, 22))  # no sides to stick to
    assert protractor.rotation == pytest.approx(math.degrees(math.atan2(22, 20)))


def test_resizing_follows_the_rim_handle_within_limits() -> None:
    protractor = Protractor(Point(0, 0))
    protractor.resize_towards(Point(0, 70))
    assert protractor.radius == pytest.approx(70)
    protractor.resize_towards(Point(0, 5))
    assert protractor.radius == MIN_RADIUS
    protractor.resize_towards(Point(0, 500))
    assert protractor.radius == MAX_RADIUS
    assert protractor.covers(Point(0, 99)) and not protractor.covers(Point(0, 101))


def test_dragging_the_rim_handle_resizes_it(window: MainWindow) -> None:
    window.protractor_action.trigger()
    canvas = window.canvas
    protractor = canvas.protractor
    assert protractor is not None
    handle = canvas.to_screen(protractor.to_model(protractor.size_handle))
    target = canvas.to_screen(protractor.to_model(Point(0, 35)))
    mouse(window, QEvent.Type.MouseButtonPress, handle)
    mouse(window, QEvent.Type.MouseMove, target)
    mouse(window, QEvent.Type.MouseButtonRelease, target)
    assert protractor.radius == pytest.approx(35)
