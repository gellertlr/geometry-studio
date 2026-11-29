"""Triangle types must survive any edit."""

import random

import pytest

from geostudio.model import constraints as c
from geostudio.model.factory import new_triangle, next_letters
from geostudio.model.geometry import Point, distance
from geostudio.model.shapes import Triangle, TriangleKind

K = TriangleKind


def assert_valid(t: Triangle) -> None:
    sides, angles, s = t.side_lengths(), t.angle_values(), t.special_vertex
    assert sum(angles) == pytest.approx(180)
    if t.kind == K.EQUILATERAL:
        assert sides == pytest.approx([sides[0]] * 3)
    if t.kind in (K.ISOSCELES, K.RIGHT_ISOSCELES):
        assert distance(t.points[s], t.points[(s + 1) % 3]) == pytest.approx(
            distance(t.points[s], t.points[(s + 2) % 3])
        )
    if t.kind in (K.RIGHT, K.RIGHT_ISOSCELES):
        assert angles[s] == pytest.approx(90)


@pytest.mark.parametrize("kind", list(TriangleKind))
@pytest.mark.parametrize("special", [0, 1, 2])
def test_type_holds_after_many_drags(kind: TriangleKind, special: int) -> None:
    t = new_triangle("t", kind)
    t.special_vertex = special
    t.points = c.apply_kind(t, kind, special)
    assert_valid(t)
    rng = random.Random(special)
    for _ in range(200):
        index = rng.randrange(3)
        t.points = c.move_vertex(t, index, Point(rng.uniform(-80, 80), rng.uniform(-80, 80)))
        assert_valid(t)


@pytest.mark.parametrize("kind", [K.SCALENE, K.EQUILATERAL, K.ISOSCELES, K.RIGHT_ISOSCELES])
def test_dragged_vertex_follows_pointer(kind: TriangleKind) -> None:
    t = new_triangle("t", kind)
    index = (t.special_vertex + 1) % 3
    target = t.points[index] + Point(3, -2)
    moved = c.move_vertex(t, index, target)
    assert (moved[index].x, moved[index].y) == pytest.approx((target.x, target.y))


def test_flattening_drag_is_refused() -> None:
    t = new_triangle("t")
    assert c.move_vertex(t, 0, t.points[1]) == t.points


@pytest.mark.parametrize("kind", list(TriangleKind))
@pytest.mark.parametrize("index", [0, 1, 2])
def test_typed_side_length(kind: TriangleKind, index: int) -> None:
    t = new_triangle("t", kind)
    wanted = t.side_length(index) * 1.05
    t.points = c.set_side_length(t, index, wanted)
    assert t.side_length(index) == pytest.approx(wanted)
    assert_valid(t)


@pytest.mark.parametrize("kind", [K.SCALENE, K.ISOSCELES, K.RIGHT, K.ACUTE])
@pytest.mark.parametrize("index", [0, 1, 2])
def test_typed_angle(kind: TriangleKind, index: int) -> None:
    t = new_triangle("t", kind)
    if kind == K.RIGHT and index == t.special_vertex:
        with pytest.raises(c.ConstraintError):
            c.set_angle(t, index, 40)
        return
    t.points = c.set_angle(t, index, 40)
    assert t.angle(index) == pytest.approx(40)
    assert_valid(t)


@pytest.mark.parametrize("kind", [K.EQUILATERAL, K.RIGHT_ISOSCELES])
def test_fixed_angles_cannot_be_typed(kind: TriangleKind) -> None:
    with pytest.raises(c.ConstraintError):
        c.set_angle(new_triangle("t", kind), 0, 40)


def test_impossible_values_are_refused() -> None:
    t = new_triangle("t")
    with pytest.raises(c.ConstraintError, match="shorter sides"):
        c.build_from_sides(t, [10, 20, 40])
    with pytest.raises(c.ConstraintError):
        c.build_from_sides(t, [1, 20, 20])
    with pytest.raises(c.ConstraintError):
        c.set_angle(t, 0, 179)
    with pytest.raises(c.ConstraintError, match="add up"):
        c.set_angle(t, 0, 150)
    right = new_triangle("t", K.RIGHT)
    with pytest.raises(c.ConstraintError, match="hypotenuse"):
        c.set_side_length(right, (right.special_vertex + 1) % 3, 5)


def test_type_warnings() -> None:
    acute, obtuse = new_triangle("a", K.ACUTE), new_triangle("o", K.OBTUSE)
    assert c.type_warning(acute) is None
    assert c.type_warning(obtuse) is None
    acute.points, obtuse.points = obtuse.points, acute.points
    assert c.type_warning(acute) and c.type_warning(obtuse)


@pytest.mark.parametrize("kind", [K.ACUTE, K.OBTUSE])
def test_choosing_acute_or_obtuse_reshapes(kind: TriangleKind) -> None:
    t = new_triangle("t", K.RIGHT)
    t.kind = kind
    t.points = c.apply_kind(t, kind, 0)
    assert c.type_warning(t) is None


def test_next_letters_skips_used_and_never_runs_out() -> None:
    assert next_letters({"A", "C"}, 3) == ["B", "D", "E"]
    assert next_letters(set("ABCDEFGHIJKLMNOPQRSTUVWXYZ"), 2) == ["A1", "B1"]
