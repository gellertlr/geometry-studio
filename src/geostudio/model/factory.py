"""New shapes with sensible default proportions."""

import math

from geostudio.model.annotations import AngleStyle
from geostudio.model.constraints import apply_kind
from geostudio.model.geometry import Point, centroid, direction
from geostudio.model.shapes import (
    ELEMENT_POINTS,
    Circle,
    CircleElement,
    ElementKind,
    QuadKind,
    Quadrilateral,
    RegularPolygon,
    Triangle,
    TriangleKind,
)

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
DEFAULT_RADIUS = 28.0

# Vertices run anticlockwise: A, B, C with BC as the base where that makes sense.
_TRIANGLES: dict[TriangleKind, list[tuple[float, float]]] = {
    TriangleKind.SCALENE: [(18, 40), (0, 0), (60, 0)],
    TriangleKind.ISOSCELES: [(25, 48), (0, 0), (50, 0)],
    TriangleKind.EQUILATERAL: [(25, 43.30127018922193), (0, 0), (50, 0)],
    TriangleKind.RIGHT: [(0, 36), (0, 0), (52, 0)],
    TriangleKind.RIGHT_ISOSCELES: [(0, 42), (0, 0), (42, 0)],
    TriangleKind.ACUTE: [(24, 42), (0, 0), (56, 0)],
    TriangleKind.OBTUSE: [(-16, 28), (0, 0), (52, 0)],
}

# A top left, B bottom left, C bottom right, D top right.
_QUADRILATERALS: dict[QuadKind, list[tuple[float, float]]] = {
    QuadKind.SQUARE: [(0, 40), (0, 0), (40, 0), (40, 40)],
    QuadKind.RECTANGLE: [(0, 35), (0, 0), (60, 0), (60, 35)],
    QuadKind.PARALLELOGRAM: [(16, 32), (0, 0), (50, 0), (66, 32)],
    QuadKind.RHOMBUS: [(20, 34.64101615137754), (0, 0), (40, 0), (60, 34.64101615137754)],
    QuadKind.TRAPEZIUM: [(14, 32), (0, 0), (62, 0), (46, 32)],
    QuadKind.KITE: [(24, 52), (0, 32), (24, 0), (48, 32)],
    QuadKind.IRREGULAR: [(10, 38), (0, 0), (58, 4), (44, 32)],
}

# Where the points of each circle element start out, in degrees.
_ELEMENT_ANGLES: dict[ElementKind, list[float]] = {
    ElementKind.RADIUS: [20],
    ElementKind.DIAMETER: [0],
    ElementKind.CHORD: [200, 340],
    ElementKind.TANGENT: [270],
    ElementKind.ARC: [30, 150],
    ElementKind.SECTOR: [20, 100],
    ElementKind.SEGMENT: [210, 330],
    ElementKind.CENTRAL_ANGLE: [220, 320],
    ElementKind.INSCRIBED_ANGLE: [220, 90, 320],
    ElementKind.CYCLIC_QUADRILATERAL: [120, 215, 330, 50],
}


def next_letters(used: set[str], count: int) -> list[str]:
    """The first `count` capital letters that are not in `used`."""
    free = [letter for letter in LETTERS if letter not in used]
    suffix = 1
    while len(free) < count:
        free += [f"{letter}{suffix}" for letter in LETTERS if f"{letter}{suffix}" not in used]
        suffix += 1
    return free[:count]


def _points(pairs: list[tuple[float, float]]) -> list[Point]:
    return [Point(float(x), float(y)) for x, y in pairs]


def new_triangle(
    shape_id: str, kind: TriangleKind = TriangleKind.SCALENE, labels: list[str] | None = None
) -> Triangle:
    """A labelled triangle of the given type."""
    special = 1 if kind in (TriangleKind.RIGHT, TriangleKind.RIGHT_ISOSCELES) else 0
    triangle = Triangle(
        id=shape_id, points=_points(_TRIANGLES[kind]), kind=kind, special_vertex=special
    )
    triangle.points = apply_kind(triangle, kind, special)
    for mark, label in zip(triangle.vertices, labels or ["A", "B", "C"], strict=True):
        mark.label = label
    if kind in (TriangleKind.RIGHT, TriangleKind.RIGHT_ISOSCELES):
        triangle.angles[special].style = AngleStyle.RIGHT
    return triangle


def quad_points(kind: QuadKind) -> list[Point]:
    """Default corners of a quadrilateral type."""
    return _points(_QUADRILATERALS[kind])


def new_quadrilateral(
    shape_id: str, kind: QuadKind = QuadKind.RECTANGLE, labels: list[str] | None = None
) -> Quadrilateral:
    """A labelled quadrilateral of the given type."""
    quad = Quadrilateral(id=shape_id, points=quad_points(kind), kind=kind)
    for mark, label in zip(quad.vertices, labels or list("ABCD"), strict=True):
        mark.label = label
    return quad


def change_quad_kind(quad: Quadrilateral, kind: QuadKind) -> None:
    """Switch type, starting from the new type's default shape in the same place."""
    old_centre = quad.centre()
    if kind != QuadKind.IRREGULAR:
        fresh = quad_points(kind)
        shift = old_centre - centroid(fresh)
        quad.points = [p + shift for p in fresh]
    quad.kind = kind


def regular_points(sides: int, centre: Point, radius: float) -> list[Point]:
    """Corners of a regular polygon sitting on a flat base, anticlockwise from the top."""
    step = 360 / sides
    # Put the middle of one side straight below the centre.
    first = 270 + step / 2 + step * math.ceil((90 - 270 - step / 2) / step)
    return [centre + direction(first + step * i) * radius for i in range(sides)]


def new_regular_polygon(
    shape_id: str, sides: int = 5, labels: list[str] | None = None
) -> RegularPolygon:
    """A labelled regular polygon."""
    points = regular_points(sides, Point(DEFAULT_RADIUS, DEFAULT_RADIUS), DEFAULT_RADIUS)
    polygon = RegularPolygon(id=shape_id, points=points)
    for mark, label in zip(polygon.vertices, labels or list(LETTERS[:sides]), strict=True):
        mark.label = label
    return polygon


def new_element(kind: ElementKind, used: set[str] | None = None) -> CircleElement:
    """A circle feature with lettered points that are not already in `used`."""
    angles = [float(a) for a in _ELEMENT_ANGLES[kind]]
    assert len(angles) == ELEMENT_POINTS[kind]
    element = CircleElement(kind=kind, at=angles)
    taken = set(used or ()) | {"O"}
    start = {ElementKind.TANGENT: "P"}.get(kind)
    free = start is not None and start not in taken
    labels = [start] if free and start else next_letters(taken, len(angles))
    for mark, label in zip(element.points, labels, strict=True):
        mark.label = label
    if kind == ElementKind.SECTOR or kind in (
        ElementKind.CENTRAL_ANGLE,
        ElementKind.INSCRIBED_ANGLE,
    ):
        element.angles[0].style = AngleStyle.ARC
    return element


def new_circle(shape_id: str, *kinds: ElementKind, used: set[str] | None = None) -> Circle:
    """A circle with centre O and the requested features."""
    circle = Circle(shape_id, Point(DEFAULT_RADIUS, DEFAULT_RADIUS), DEFAULT_RADIUS)
    circle.centre_mark.label = "O"
    circle.centre_mark.dot = True
    taken = set(used or ())
    for kind in kinds:
        element = new_element(kind, taken)
        taken |= {mark.label for mark in element.points}
        circle.elements.append(element)
    return circle
