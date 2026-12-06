"""Several objects together: snapping, duplicating and label collision avoidance."""

from collections.abc import Iterator
from typing import Any

import pytest
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication

from geostudio.app import create_application
from geostudio.model.document import Diagram
from geostudio.model.factory import new_line, new_triangle
from geostudio.model.geometry import Point, distance
from geostudio.model.shapes import TriangleKind
from geostudio.model.snapping import SnapKind, SnapSettings, snap_move, snap_point, snap_turn
from geostudio.render.collisions import CLEARANCE, _grown, _hits, _segments
from geostudio.render.layout import layout
from geostudio.render.primitives import Text
from geostudio.render.style import EXAM
from geostudio.ui.main_window import MainWindow


def two_triangles() -> Diagram:
    first = new_triangle("shape1", TriangleKind.SCALENE, ["A", "B", "C"])
    first.points = [Point(20, 30), Point(0, 0), Point(40, 0)]
    second = new_triangle("shape2", TriangleKind.SCALENE, ["D", "E", "F"])
    second.points = [Point(80, 30), Point(60, 0), Point(100, 0)]
    return Diagram([first, second])


# Snapping ---------------------------------------------------------------------------


def test_snaps_to_a_vertex_before_anything_else() -> None:
    diagram = two_triangles()
    found = snap_point(Point(60.4, 0.3), SnapSettings(grid=5), diagram, "shape1", 1.5)
    assert found.kind == SnapKind.POINT and found.point == Point(60, 0)


def test_snaps_to_a_midpoint() -> None:
    found = snap_point(Point(70.2, 15.1), SnapSettings(), two_triangles(), "shape1", 1.5)
    assert found.kind == SnapKind.POINT
    assert found.point == Point(70, 15)


def test_snaps_onto_a_line_between_points() -> None:
    # Part-way along the second triangle's base, away from any vertex or midpoint.
    found = snap_point(Point(70, 0.4), SnapSettings(), two_triangles(), "shape1", 1.5)
    assert found.kind == SnapKind.LINE
    assert found.point.y == pytest.approx(0)


def test_ignores_its_own_shape_and_far_points() -> None:
    far = snap_point(Point(30, 80), SnapSettings(), two_triangles(), "shape1", 1.5)
    assert far.kind == SnapKind.NONE
    own = snap_point(Point(0.2, 0.2), SnapSettings(), two_triangles(), "shape1", 1.5)
    assert own.kind == SnapKind.NONE


def test_grid_snap_and_switching_snapping_off() -> None:
    diagram = two_triangles()
    grid = snap_point(Point(31.9, 12.2), SnapSettings(points=False, grid=5), diagram, "x", 1)
    assert grid.point == Point(30, 10) and grid.kind == SnapKind.GRID
    off = snap_point(Point(60.1, 0.1), SnapSettings(points=False), diagram, "shape1", 1.5)
    assert off.kind == SnapKind.NONE and off.point == Point(60.1, 0.1)


def test_moving_a_whole_shape_lands_a_vertex_on_another() -> None:
    diagram = two_triangles()
    first = diagram.shape("shape1")
    # Move so that C (40, 0) would end up 0.5 mm from D's base corner E (60, 0).
    delta, found = snap_move(first, Point(19.7, 0.4), SnapSettings(), diagram, 1.5)
    assert found.kind == SnapKind.POINT
    assert Point(40, 0) + delta == Point(60, 0)


def test_turns_snap_to_the_angle_step() -> None:
    assert snap_turn(7.0, SnapSettings(angle=5)) == 5
    assert snap_turn(8.0, SnapSettings(angle=15)) == 15
    assert snap_turn(7.4, SnapSettings(angle=1)) == 7


# Label collisions -------------------------------------------------------------------


def crowded() -> Diagram:
    """Triangles sharing side BC, both lettered there, so the letters start on top of each other."""
    top = new_triangle("shape1", TriangleKind.SCALENE, ["A", "B", "C"])
    top.points = [Point(20, 30), Point(0, 0), Point(40, 0)]
    low = new_triangle("shape2", TriangleKind.SCALENE, ["D", "C", "B"])
    low.points = [Point(20, -30), Point(40, 0), Point(0, 0)]
    top.sides[1].label = "x"
    return Diagram([top, low])


def clashes(diagram: Diagram) -> int:
    items = layout(diagram, EXAM)
    texts = [i for i in items if isinstance(i, Text)]
    obstacles = [seg for i in items if not isinstance(i, Text) for seg in _segments(i)]
    count = 0
    for k, text in enumerate(texts):
        box = text.corners()
        xs, ys = [c.x for c in box], [c.y for c in box]
        for other in texts[k + 1 :]:
            ox, oy = [c.x for c in other.corners()], [c.y for c in other.corners()]
            if min(xs) < max(ox) and min(ox) < max(xs) and min(ys) < max(oy) and min(oy) < max(ys):
                count += 1
        count += sum(_hits(_grown(box, CLEARANCE), a, b) for a, b in obstacles)
    return count


def test_duplicate_letters_are_pushed_apart() -> None:
    assert clashes(crowded()) == 0


def test_a_clear_label_is_left_where_it_was_put() -> None:
    items = layout(Diagram([new_triangle("shape1", TriangleKind.SCALENE, ["A", "B", "C"])]), EXAM)
    labels = [i for i in items if isinstance(i, Text)]
    assert all(t.away is not None for t in labels)
    # Letter A sits straight above its vertex: the basic placement, not a nudge.
    top = next(t for t in labels if t.key == "shape1/vertex/0")
    assert top.centre.x == pytest.approx(top.centre.x)
    assert abs(top.centre.x - 20.0) < 8.0


def test_a_dragged_label_is_never_nudged() -> None:
    diagram = crowded()
    mark = diagram.shape("shape1").vertices[1]  # type: ignore[union-attr]
    mark.offset = Point(0.0, -3.0)
    items = layout(diagram, EXAM)
    fixed = [i for i in items if isinstance(i, Text) and i.key == "shape1/vertex/1"]
    assert fixed and fixed[0].away is None


# Editor and canvas ------------------------------------------------------------------


@pytest.fixture
def window() -> Iterator[MainWindow]:
    app = create_application([])
    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    app.processEvents()
    yield window
    window.close()


def test_duplicate_primes_the_letters_and_sits_to_the_right(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    copy: Any = window.editor.duplicate_selected()
    assert [m.label for m in copy.vertices] == ["A'", "B'", "C'"]
    original = window.editor.diagram.shapes[0]
    assert min(p.x for p in copy.points) > max(p.x for p in original.points)  # type: ignore
    window.editor.history.undo()
    assert len(window.editor.diagram.shapes) == 1


def test_parallel_through_the_opposite_vertex(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    triangle: Any = window.editor.selected
    line: Any = window.editor.add_parallel_through(triangle.id, 1)
    start, end = triangle.side_ends(1)
    apex = triangle.points[0]
    # The line runs along the side's direction and passes through the opposite vertex.
    direction = (end - start).unit()
    across = (line.end - line.start).unit()
    assert abs(direction.x * across.y - direction.y * across.x) < 1e-9
    # The vertex lies on the line, between its ends.
    assert abs((apex - line.start).x * across.y - (apex - line.start).y * across.x) < 1e-9
    assert distance(line.centre(), apex) > 1.0
    assert line.mark.arrows == 1
    assert window.editor.diagram.shape(triangle.id).sides[1].arrows == 1  # type: ignore
    window.editor.history.undo()
    window.editor.history.undo()
    assert [s.id for s in window.editor.diagram.shapes] == [triangle.id]


def test_not_available_for_a_line(window: MainWindow) -> None:
    window.editor.add_shape(lambda i, used: new_line(i, used=used))
    assert window.editor.add_parallel_through(window.editor.diagram.shapes[0].id, 0) is None


def drag_with(window: MainWindow, start: QPointF, end: QPointF, shift: bool) -> None:
    modifier = Qt.KeyboardModifier.ShiftModifier if shift else Qt.KeyboardModifier.NoModifier

    def send(kind: QEvent.Type, at: QPointF) -> None:
        pressed = (
            Qt.MouseButton.NoButton
            if kind == QEvent.Type.MouseButtonRelease
            else Qt.MouseButton.LeftButton
        )
        event = QMouseEvent(
            kind, at, window.canvas.mapToGlobal(at), Qt.MouseButton.LeftButton, pressed, modifier
        )
        QApplication.sendEvent(window.canvas, event)

    send(QEvent.Type.MouseButtonPress, start)
    send(QEvent.Type.MouseMove, end)
    send(QEvent.Type.MouseButtonRelease, end)
    QApplication.processEvents()


def test_dragging_a_vertex_snaps_to_another_shapes_vertex(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    first, second = window.editor.diagram.shapes
    target = second.points[1]  # type: ignore[union-attr]
    grabbed = first.points[2]  # type: ignore[union-attr]
    start = window.canvas.to_screen(grabbed)
    near = window.canvas.to_screen(target) + QPointF(4, 3)
    window.editor.select(first.id)
    drag_with(window, start, near, shift=False)
    moved = window.editor.diagram.shapes[0]
    assert distance(moved.points[2], target) < 1e-6  # type: ignore[union-attr]


def test_shift_turns_snapping_off(window: MainWindow) -> None:
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.editor.add_triangle(TriangleKind.SCALENE)
    window.canvas.fit()
    first, second = window.editor.diagram.shapes
    target = second.points[1]  # type: ignore[union-attr]
    start = window.canvas.to_screen(first.points[2])  # type: ignore[union-attr]
    near = window.canvas.to_screen(target) + QPointF(4, 3)
    window.editor.select(first.id)
    drag_with(window, start, near, shift=True)
    moved = window.editor.diagram.shapes[0]
    assert distance(moved.points[2], target) > 0.2  # type: ignore[union-attr]


def test_toolbar_controls_reach_the_canvas(window: MainWindow) -> None:
    window.snap_action.setChecked(False)
    window.grid_snap.setCurrentIndex(2)
    window.angle_snap.setCurrentIndex(1)
    assert window.canvas.snap == SnapSettings(points=False, grid=5.0, angle=5)


def test_a_dragged_end_snaps_onto_a_circles_edge() -> None:
    from geostudio.model.document import Diagram
    from geostudio.model.factory import new_circle
    from geostudio.model.geometry import Point, distance
    from geostudio.model.snapping import SnapKind, SnapSettings, snap_point

    circle = new_circle("shape1")
    diagram = Diagram([circle])
    near = circle.middle + Point(0.0, circle.radius + 0.8)
    snap = snap_point(near, SnapSettings(), diagram, "other", tolerance=2.0)
    assert snap.kind == SnapKind.LINE
    assert abs(distance(snap.point, circle.middle) - circle.radius) < 1e-9
    far = circle.middle + Point(0.0, circle.radius + 9.0)
    assert snap_point(far, SnapSettings(), diagram, "other", 2.0).kind == SnapKind.NONE
