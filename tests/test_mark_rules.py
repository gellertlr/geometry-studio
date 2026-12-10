"""Where equal-side marks and parallel arrows are valid, for every kind of shape."""

import pytest

from geostudio.model.document import Diagram
from geostudio.model.factory import (
    new_angle,
    new_angle_setup,
    new_circle,
    new_line,
    new_parallels,
    new_quadrilateral,
    new_regular_polygon,
)
from geostudio.model.geometry import Point
from geostudio.model.shapes import AngleSetupKind, Circle, ElementKind, QuadKind
from geostudio.model.side_marks import equal_group, parallel_group, set_group_mark


def elements(*kinds: ElementKind) -> Circle:
    return new_circle("c", *kinds)


def test_a_single_line_has_no_equal_or_parallel_partner() -> None:
    diagram = Diagram([new_line("l")])
    assert equal_group(diagram, "l", 0) == []
    assert parallel_group(diagram, "l", 0) == []
    with pytest.raises(ValueError):
        set_group_mark(diagram, "l", 0, "arrows", 1)


def test_a_line_lying_on_a_rectangles_side_takes_its_relations() -> None:
    rectangle = new_quadrilateral("r", QuadKind.RECTANGLE)
    line = new_line("l")
    line.start, line.end = rectangle.side_ends(0)
    diagram = Diagram([rectangle, line])
    assert sorted(parallel_group(diagram, "l", 0)) == [("l", 0), ("r", 0), ("r", 2)]
    set_group_mark(diagram, "l", 0, "arrows", 1)
    assert [s.arrows for s in rectangle.sides] == [1, 0, 1, 0]


def test_the_rays_of_a_single_angle_never_take_marks() -> None:
    shape = new_angle("a")
    diagram = Diagram([shape])
    for ray in range(len(shape.rays)):
        assert equal_group(diagram, "a", ray) == []
        assert parallel_group(diagram, "a", ray) == []


@pytest.mark.parametrize("kind", [k for k in AngleSetupKind if k != AngleSetupKind.SINGLE])
def test_rays_of_an_angle_never_take_marks(kind: AngleSetupKind) -> None:
    shape = new_angle_setup("a", kind)
    diagram = Diagram([shape])
    for ray in range(len(shape.rays)):
        assert equal_group(diagram, "a", ray) == []
        assert parallel_group(diagram, "a", ray) == []


def test_parallel_lines_are_parallel_and_equal_but_the_transversal_is_neither() -> None:
    for count in (2, 3):
        diagram = Diagram([new_parallels("p", count)])
        for line in range(count):
            assert len(parallel_group(diagram, "p", line)) == count
            assert len(equal_group(diagram, "p", line)) == count
        assert parallel_group(diagram, "p", count) == []
        assert equal_group(diagram, "p", count) == []


def test_regular_polygons_have_parallel_sides_only_when_the_count_is_even() -> None:
    for sides in range(5, 11):
        diagram = Diagram([new_regular_polygon("r", sides)])
        assert len(equal_group(diagram, "r", 0)) == sides
        assert bool(parallel_group(diagram, "r", 0)) == (sides % 2 == 0)


def test_a_lone_radius_needs_something_to_be_equal_to() -> None:
    diagram = Diagram([elements(ElementKind.RADIUS)])
    assert equal_group(diagram, "c", 0) == []
    diagram = Diagram([elements(ElementKind.RADIUS, ElementKind.RADIUS)])
    assert sorted(equal_group(diagram, "c", 0)) == [("c", 0), ("c", 1)]
    set_group_mark(diagram, "c", 1, "ticks", 2)
    circle = diagram.shapes[0]
    assert isinstance(circle, Circle)
    assert [e.mark.ticks for e in circle.elements] == [2, 2]


def test_a_radius_is_equal_to_the_halves_of_a_diameter_and_a_sectors_radii() -> None:
    circle = elements(ElementKind.RADIUS, ElementKind.DIAMETER, ElementKind.SECTOR)
    diagram = Diagram([circle])
    assert len(equal_group(diagram, "c", 0)) == 3
    assert (
        len(equal_group(Diagram([elements(ElementKind.RADIUS, ElementKind.DIAMETER)]), "c", 0)) == 2
    )
    # A diameter or a sector already holds two equal radii.
    assert equal_group(Diagram([elements(ElementKind.DIAMETER)]), "c", 0) != []
    assert equal_group(Diagram([elements(ElementKind.SECTOR)]), "c", 0) != []


def test_chords_segments_arcs_and_tangents_are_never_equal_to_anything() -> None:
    for kind in (ElementKind.CHORD, ElementKind.SEGMENT, ElementKind.ARC, ElementKind.TANGENT):
        diagram = Diagram([elements(kind, kind, ElementKind.RADIUS, ElementKind.RADIUS)])
        assert equal_group(diagram, "c", 0) == []


def test_circles_take_no_parallel_arrows() -> None:
    circle = elements(ElementKind.CHORD, ElementKind.CHORD, ElementKind.DIAMETER)
    diagram = Diagram([circle])
    for element in range(3):
        assert parallel_group(diagram, "c", element) == []


def test_a_diagram_of_unrelated_shapes_stays_unrelated() -> None:
    first, second = new_line("a"), new_line("b")
    second.start, second.end = Point(0, 20), Point(50, 20)
    diagram = Diagram([first, second])
    assert parallel_group(diagram, "a", 0) == []
