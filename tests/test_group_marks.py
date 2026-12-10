"""Equal marks and parallel arrows across a whole diagram: sides that share a segment."""

import pytest

from geostudio.model.document import Diagram
from geostudio.model.editing import translate
from geostudio.model.factory import new_quadrilateral, new_triangle
from geostudio.model.geometry import Point
from geostudio.model.shapes import QuadKind, Quadrilateral, Triangle, TriangleKind
from geostudio.model.side_marks import (
    equal_group,
    parallel_group,
    set_group_mark,
)


def square_and_triangle(reverse: bool = False) -> tuple[Diagram, Quadrilateral, Triangle]:
    """A square, and a scalene triangle whose side 0 lies exactly on the square's side 0."""
    square = new_quadrilateral("sq", QuadKind.SQUARE)
    triangle = new_triangle("tri", TriangleKind.SCALENE)
    a, b = square.side_ends(0)
    apex = (a + b) * 0.5 + Point(0, -30)  # a point on the far side from the square
    triangle.points = [b, a, apex] if reverse else [a, b, apex]
    return Diagram([square, triangle]), square, triangle


def test_a_lone_scalene_triangle_has_nothing_to_mark() -> None:
    diagram = Diagram([new_triangle("t", TriangleKind.SCALENE)])
    for side in range(3):
        assert parallel_group(diagram, "t", side) == []
        assert equal_group(diagram, "t", side) == []
    with pytest.raises(ValueError, match="parallel side"):
        set_group_mark(diagram, "t", 0, "arrows", 1)
    with pytest.raises(ValueError, match="equal side"):
        set_group_mark(diagram, "t", 0, "ticks", 1)


def test_marks_can_always_be_taken_off() -> None:
    diagram = Diagram([new_triangle("t", TriangleKind.SCALENE)])
    triangle = diagram.shapes[0]
    assert isinstance(triangle, Triangle)
    triangle.sides[0].arrows = 2  # for example from an old file
    set_group_mark(diagram, "t", 0, "arrows", 0)
    assert triangle.sides[0].arrows == 0


def test_an_isosceles_triangle_alone_has_equal_sides_but_no_parallel_ones() -> None:
    diagram = Diagram([new_triangle("t", TriangleKind.ISOSCELES)])
    assert sorted(equal_group(diagram, "t", 0)) == [("t", 0), ("t", 2)]
    assert parallel_group(diagram, "t", 0) == []


@pytest.mark.parametrize("reverse", [False, True])
def test_a_side_shared_with_a_square_inherits_its_parallel_sides(reverse: bool) -> None:
    diagram, square, triangle = square_and_triangle(reverse)
    group = parallel_group(diagram, "tri", 0)
    assert sorted(group) == [("sq", 0), ("sq", 2), ("tri", 0)]
    set_group_mark(diagram, "tri", 0, "arrows", 2)
    assert [s.arrows for s in square.sides] == [2, 0, 2, 0]
    assert [s.arrows for s in triangle.sides] == [2, 0, 0]
    # The triangle's other sides are unrelated to anything, so they stay unmarked.
    assert parallel_group(diagram, "tri", 1) == []


def test_arrows_point_the_same_way_on_every_side_of_the_group() -> None:
    diagram, square, triangle = square_and_triangle(reverse=True)
    set_group_mark(diagram, "tri", 0, "arrows", 1)
    a, b = triangle.side_ends(0)
    c, d = square.side_ends(0)
    same_way = (b - a).x * (d - c).x + (b - a).y * (d - c).y > 0
    # Drawn arrows follow each side's own direction unless reversed.
    assert (triangle.sides[0].reverse_arrows == square.sides[0].reverse_arrows) == same_way


def test_equal_marks_travel_to_every_square_side() -> None:
    diagram, square, triangle = square_and_triangle()
    set_group_mark(diagram, "tri", 0, "ticks", 1)
    assert [s.ticks for s in square.sides] == [1, 1, 1, 1]
    assert triangle.sides[0].ticks == 1


def test_sides_must_actually_coincide() -> None:
    diagram, square, triangle = square_and_triangle()
    translate(triangle, Point(0.3, 0.0))  # within the tolerance
    assert parallel_group(diagram, "tri", 0) != []
    translate(triangle, Point(2.0, 0.0))  # clearly apart
    assert parallel_group(diagram, "tri", 0) == []


def test_two_scalene_triangles_sharing_a_side_compare_only_one_segment() -> None:
    first = new_triangle("one", TriangleKind.SCALENE)
    second = new_triangle("two", TriangleKind.SCALENE)
    a, b = first.side_ends(0)
    second.points = [a, b, (a + b) * 0.5 + Point(0, 20)]
    diagram = Diagram([first, second])
    assert parallel_group(diagram, "one", 0) == []
    assert equal_group(diagram, "one", 0) == []
