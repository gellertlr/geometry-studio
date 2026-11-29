import pytest

from geostudio.model import geometry as g
from geostudio.model.formatting import format_number, parse_number
from geostudio.model.geometry import Point


def test_vector_arithmetic() -> None:
    assert Point(1, 2) + Point(3, 4) == Point(4, 6)
    assert Point(3, 4) - Point(1, 1) == Point(2, 3)
    assert Point(3, 4).length == 5
    assert Point(0, 0).unit() == Point(0, 0)
    turned = Point(2, 0).rotated(90, Point(1, 0))
    assert (turned.x, turned.y) == pytest.approx((1, 1))


def test_angles() -> None:
    assert g.heading(Point(0, -1)) == 270
    assert g.angle_between(Point(1, 0), Point(-1, 0)) == 180
    start, sweep = g.interior_arc(Point(0, 0), Point(0, 1), Point(1, 0))
    assert (start, sweep) == (0, 90)


def test_lines() -> None:
    a, b = Point(0, 0), Point(10, 0)
    assert g.project_onto_line(Point(3, 5), a, b) == Point(3, 0)
    assert g.reflect(Point(3, 5), a, b) == Point(3, -5)
    assert g.line_intersection(a, b, Point(2, -1), Point(2, 1)) == Point(2, 0)
    assert g.line_intersection(a, b, Point(0, 1), Point(1, 1)) is None
    assert g.distance_to_segment(Point(13, 4), a, b) == 5
    assert g.distance_to_segment(Point(3, 4), a, a) == 5


def test_polygons() -> None:
    square = [Point(0, 0), Point(2, 0), Point(2, 2), Point(0, 2)]
    assert g.signed_area(square) == 4
    assert g.signed_area(square[::-1]) == -4
    assert g.centroid(square) == Point(1, 1)
    assert g.point_in_polygon(Point(1, 1), square)
    assert not g.point_in_polygon(Point(3, 1), square)


@pytest.mark.parametrize(
    ("value", "text"), [(7.5, "7,5"), (7.0, "7"), (100, "100"), (-0.01, "0"), (2.25, "2,2")]
)
def test_format_number_uses_comma(value: float, text: str) -> None:
    assert format_number(value) == text


def test_parse_number_accepts_comma_and_point() -> None:
    assert parse_number(" 7,5 ") == parse_number("7.5") == 7.5
    assert format_number(7.5, separator=".") == "7.5"
