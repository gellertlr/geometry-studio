"""Marks that go on a side and on the sides the shape's type pairs it with."""

import pytest

from geostudio.model.factory import new_quadrilateral, new_regular_polygon, new_triangle
from geostudio.model.geometry import cross, distance
from geostudio.model.shapes import Polygon, QuadKind, TriangleKind
from geostudio.model.side_marks import equal_partners, parallel_partners, set_side_mark


def all_shapes() -> list[Polygon]:
    shapes: list[Polygon] = [new_triangle("t", kind) for kind in TriangleKind]
    shapes += [new_quadrilateral("q", kind) for kind in QuadKind]
    shapes += [new_regular_polygon("r", n) for n in range(5, 11)]
    return shapes


@pytest.mark.parametrize("shape", all_shapes(), ids=lambda s: getattr(s, "kind", s.count))
def test_partners_really_are_equal_and_parallel(shape: Polygon) -> None:
    for i in range(shape.count):
        for other in equal_partners(shape, i):
            assert distance(*shape.side_ends(i)) == pytest.approx(
                distance(*shape.side_ends(other)), rel=1e-6
            )
        for other in parallel_partners(shape, i):
            a, b = shape.side_ends(i)
            c, d = shape.side_ends(other)
            assert cross(b - a, d - c) == pytest.approx(0, abs=1e-6)


def test_which_shapes_pair_their_sides() -> None:
    assert equal_partners(new_quadrilateral("q", QuadKind.SQUARE), 0) == [1, 2, 3]
    assert equal_partners(new_quadrilateral("q", QuadKind.RECTANGLE), 1) == [3]
    assert equal_partners(new_quadrilateral("q", QuadKind.KITE), 0) == [3]
    assert equal_partners(new_quadrilateral("q", QuadKind.IRREGULAR), 0) == []
    assert parallel_partners(new_quadrilateral("q", QuadKind.TRAPEZIUM), 1) == [3]
    assert parallel_partners(new_quadrilateral("q", QuadKind.TRAPEZIUM), 0) == []
    assert parallel_partners(new_regular_polygon("r", 6), 1) == [4]
    assert parallel_partners(new_regular_polygon("r", 5), 1) == []
    assert equal_partners(new_triangle("t", TriangleKind.ISOSCELES), 0) == [2]
    assert equal_partners(new_triangle("t", TriangleKind.ISOSCELES), 1) == []
    assert equal_partners(new_triangle("t", TriangleKind.SCALENE), 0) == []


def test_arrows_go_on_both_sides_and_point_the_same_way() -> None:
    rectangle = new_quadrilateral("q", QuadKind.RECTANGLE)
    set_side_mark(rectangle, 0, "arrows", 2)
    assert [s.arrows for s in rectangle.sides] == [2, 0, 2, 0]
    # Opposite sides run opposite ways round the outline, so one is flipped to match.
    assert rectangle.sides[0].reverse_arrows != rectangle.sides[2].reverse_arrows
    set_side_mark(rectangle, 2, "arrows", 0)
    assert [s.arrows for s in rectangle.sides] == [0, 0, 0, 0]


def test_ticks_go_on_every_equal_side_and_an_irregular_shape_stays_alone() -> None:
    rhombus = new_quadrilateral("q", QuadKind.RHOMBUS)
    set_side_mark(rhombus, 1, "ticks", 1)
    assert [s.ticks for s in rhombus.sides] == [1, 1, 1, 1]
    irregular = new_quadrilateral("q", QuadKind.IRREGULAR)
    set_side_mark(irregular, 1, "ticks", 1)
    set_side_mark(irregular, 0, "arrows", 1)
    assert [s.ticks for s in irregular.sides] == [0, 1, 0, 0]
    assert [s.arrows for s in irregular.sides] == [1, 0, 0, 0]


def test_other_marks_are_not_mirrored() -> None:
    rectangle = new_quadrilateral("q", QuadKind.RECTANGLE)
    set_side_mark(rectangle, 0, "label", "5 cm")
    assert [s.label for s in rectangle.sides] == ["5 cm", "", "", ""]
