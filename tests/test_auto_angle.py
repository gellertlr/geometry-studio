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
