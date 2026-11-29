"""New shapes with sensible default proportions."""

import math

from geostudio.model.annotations import AngleMark, AngleStyle
from geostudio.model.constraints import apply_kind
from geostudio.model.geometry import Point, centroid, direction
from geostudio.model.lines import TYPE_DEFAULTS, PairKind, mark_pair
from geostudio.model.shapes import (
    ELEMENT_POINTS,
    AngleSetup,
    AngleSetupKind,
    AngleType,
    Circle,
    CircleElement,
    ElementKind,
    LineKind,
    LineShape,
    ParallelSet,
    QuadKind,
    Quadrilateral,
    Ray,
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


def _arc(label: str = "") -> AngleMark:
    return AngleMark(style=AngleStyle.ARC, label=label)


def new_angle(
    shape_id: str, angle_type: AngleType = AngleType.ACUTE, used: set[str] | None = None
) -> AngleSetup:
    """A single angle ABC of the given type."""
    first, vertex, second = next_letters(set(used or ()), 3)
    rays = [Ray(0.0), Ray(TYPE_DEFAULTS[angle_type] % 360)]
    rays[0].end.label, rays[1].end.label = first, second
    mark = AngleMark(style=AngleStyle.RIGHT) if angle_type == AngleType.RIGHT else _arc()
    setup = AngleSetup(
        shape_id, AngleSetupKind.SINGLE, Point(0, 0), rays, [mark], angle_type=angle_type
    )
    setup.vertex_mark.label = vertex
    return setup


def new_angle_setup(
    shape_id: str, kind: AngleSetupKind, used: set[str] | None = None
) -> AngleSetup:
    """Angles on a line, at a point, vertically opposite, or perpendicular lines."""
    taken = set(used or ()) | {"O"}
    headings: list[float]
    if kind == AngleSetupKind.ON_LINE:
        headings = [0, 60, 180]
        marks = [_arc("x"), _arc("2x")]
        ended = [0, 1, 2]
    elif kind == AngleSetupKind.AT_POINT:
        headings = [10, 130, 235]
        marks = [_arc("x"), _arc("y"), _arc("z")]
        ended = [0, 1, 2]
    elif kind == AngleSetupKind.VERTICALLY_OPPOSITE:
        headings = [25, 145, 205, 325]
        marks = [AngleMark(), _arc("x"), AngleMark(), _arc("y")]
        ended = [0, 1, 2, 3]
    elif kind == AngleSetupKind.PERPENDICULAR:
        headings = [0, 90, 180, 270]
        marks = [AngleMark(style=AngleStyle.RIGHT), AngleMark(), AngleMark(), AngleMark()]
        ended = [0, 1, 2, 3]
    else:
        raise ValueError("Use new_angle for a single angle.")
    rays = [Ray(float(h)) for h in headings]
    letters = next_letters(taken, len(ended))
    if kind in (AngleSetupKind.VERTICALLY_OPPOSITE, AngleSetupKind.PERPENDICULAR):
        # Name the lines AB and CD, not AC and BD.
        letters = [letters[0], letters[2], letters[1], letters[3]]
    for index, letter in zip(ended, letters, strict=True):
        rays[index].end.label = letter
    setup = AngleSetup(shape_id, kind, Point(0, 0), rays, marks)
    setup.vertex_mark.label = "O"
    return setup


def new_parallels(
    shape_id: str,
    count: int = 2,
    pair: PairKind | None = None,
    used: set[str] | None = None,
) -> ParallelSet:
    """Parallel lines AB, CD (and EF) cut by a transversal, optionally with a marked pair."""
    parallels = ParallelSet(shape_id, Point(0, 0), count=count)
    letters = next_letters(set(used or ()), 2 * count + 2)
    for mark, letter in zip(parallels.ends, letters, strict=True):
        mark.label = letter
    if pair is not None:
        mark_pair(parallels, pair, 2 if pair == PairKind.CORRESPONDING else 0)
    return parallels


def new_line(
    shape_id: str, kind: LineKind = LineKind.SEGMENT, used: set[str] | None = None
) -> LineShape:
    """A segment, ray or line with its two points lettered."""
    line = LineShape(shape_id, kind, Point(0, 0), Point(50, 0))
    for mark, letter in zip(line.ends, next_letters(set(used or ()), 2), strict=True):
        mark.label = letter
    line.ends[0].dot = line.ends[1].dot = True
    return line
