"""The automatic angle mark: an arc, or the little square at exactly 90°."""

import pytest

from geostudio.model.annotations import AngleMark, AngleStyle
from geostudio.model.document import Diagram, from_dict, to_dict
from geostudio.model.factory import new_angle, new_triangle
from geostudio.model.lines import set_sector
from geostudio.model.shapes import Triangle, TriangleKind
from geostudio.render.primitives import Arc, Path
from geostudio.render.svg import render


def _items(diagram: Diagram) -> list[object]:
    return list(render(diagram).items)


def _has_square(items: list[object]) -> bool:
    return any(isinstance(i, Path) and not i.closed and len(i.points) == 3 for i in items)


def test_auto_draws_an_arc_except_at_90_degrees() -> None:
    angle = new_angle("a")
    for degrees, square in ((45, False), (90, True), (120, False), (90.02, True), (91, False)):
        set_sector(angle, 0, degrees)
        items = _items(Diagram([angle]))
        assert _has_square(items) is square
        assert any(isinstance(i, Arc) for i in items) is not square


def test_a_new_angle_uses_the_automatic_mark() -> None:
    assert new_angle("a").angles[0].style == AngleStyle.AUTO


def test_turn_on_only_changes_an_angle_that_has_no_mark() -> None:
    off, arc = AngleMark(), AngleMark(style=AngleStyle.ARC)
    off.turn_on()
    arc.turn_on()
    assert off.style == AngleStyle.AUTO and arc.style == AngleStyle.ARC


def test_old_arc_and_none_marks_load_unchanged() -> None:
    triangle = new_triangle("t", TriangleKind.SCALENE)
    triangle.angles[0].style = AngleStyle.ARC
    again = from_dict(to_dict(Diagram([triangle]))).shapes[0]
    assert isinstance(again, Triangle)
    assert [m.style for m in again.angles][:2] == [AngleStyle.ARC, AngleStyle.NONE]
    triangle.angles[1].style = AngleStyle.AUTO
    again = from_dict(to_dict(Diagram([triangle]))).shapes[0]
    assert isinstance(again, Triangle)
    assert again.angles[1].style == AngleStyle.AUTO


@pytest.mark.parametrize("arcs", [2, 3])
def test_auto_keeps_extra_arcs_away_from_90(arcs: int) -> None:
    angle = new_angle("a")
    angle.angles[0].arcs = arcs
    set_sector(angle, 0, 50)
    assert sum(isinstance(i, Arc) for i in _items(Diagram([angle]))) == arcs


def _squares(diagram: Diagram) -> bool:
    return _has_square(_items(diagram))


def test_an_explicit_arc_stays_an_arc_at_90_degrees() -> None:
    from geostudio.model.factory import new_quadrilateral
    from geostudio.model.shapes import QuadKind

    # A right-angled triangle, with its right angle marked as a plain arc.
    triangle = new_triangle("t", TriangleKind.RIGHT)
    for mark in triangle.angles:
        mark.style = AngleStyle.ARC
    assert abs(triangle.angle(triangle.special_vertex) - 90) < 1e-6
    assert not _squares(Diagram([triangle]))
    triangle.angles[triangle.special_vertex].style = AngleStyle.AUTO
    assert _squares(Diagram([triangle]))
    # A rectangle: every corner is 90°.
    rectangle = new_quadrilateral("r", QuadKind.RECTANGLE)
    for mark in rectangle.angles:
        mark.style = AngleStyle.ARC
        mark.arcs = 2
    assert not _squares(Diagram([rectangle]))
    for mark in rectangle.angles:
        mark.style = AngleStyle.RIGHT
    assert _squares(Diagram([rectangle]))
    # The single Angle: an arc the user chose survives resizing; the automatic one does not.
    angle = new_angle("a")
    angle.angles[0].style = AngleStyle.ARC
    set_sector(angle, 0, 90)
    assert angle.angles[0].style == AngleStyle.ARC and not _squares(Diagram([angle]))
    angle.angles[0].style = AngleStyle.AUTO
    assert _squares(Diagram([angle]))
    angle.angles[0].style = AngleStyle.RIGHT
    set_sector(angle, 0, 60)
    assert angle.angles[0].style == AngleStyle.AUTO and not _squares(Diagram([angle]))


def test_an_angle_value_that_does_not_fit_has_no_leader_line() -> None:
    from dataclasses import replace

    from geostudio.model.geometry import Point

    sliver = new_triangle("t", TriangleKind.SCALENE)
    sliver.points = [Point(0, 0), Point(60, 0), Point(58, 4)]
    plain = len([i for i in _items(Diagram([sliver])) if isinstance(i, Path)])
    labelled = replace(sliver, angles=[AngleMark(style=AngleStyle.AUTO, show_value=True)] * 3)
    paths = [i for i in _items(Diagram([labelled])) if isinstance(i, Path)]
    assert len(paths) == plain  # only the outline, no extra short line to the text
