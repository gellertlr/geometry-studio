"""Shapes. Side `i` of a polygon runs from vertex `i` to vertex `i + 1`."""

from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any

from geostudio.model.annotations import (
    AngleMark,
    Construction,
    ExteriorAngle,
    LineStyle,
    Shading,
    SideMark,
    VertexMark,
)
from geostudio.model.geometry import Point, centroid, distance, heading, signed_area


def _pad(marks: list[Any], count: int, make: Callable[[], Any]) -> None:
    marks.extend(make() for _ in range(count - len(marks)))
    del marks[count:]


@dataclass
class Polygon:
    """Corners joined by straight sides, with their markings."""

    id: str
    points: list[Point]
    vertices: list[VertexMark] = field(default_factory=list)
    angles: list[AngleMark] = field(default_factory=list)
    sides: list[SideMark] = field(default_factory=list)
    exterior_angles: list[ExteriorAngle] = field(default_factory=list)
    shading: Shading = Shading.NONE

    def __post_init__(self) -> None:
        self.pad_marks()

    def pad_marks(self) -> None:
        """Give every corner and side a mark object, for example after `points` changes size."""
        _pad(self.vertices, len(self.points), VertexMark)
        _pad(self.angles, len(self.points), AngleMark)
        _pad(self.sides, len(self.points), SideMark)

    @property
    def count(self) -> int:
        """Number of corners."""
        return len(self.points)

    def side_ends(self, index: int) -> tuple[Point, Point]:
        """The two ends of side `index`."""
        return self.points[index], self.points[(index + 1) % self.count]

    def side_length(self, index: int) -> float:
        """Length in mm of side `index`."""
        return distance(*self.side_ends(index))

    def side_lengths(self) -> list[float]:
        """Lengths of all sides."""
        return [self.side_length(i) for i in range(self.count)]

    def orientation(self) -> int:
        """1 when the vertices run anticlockwise, -1 when clockwise."""
        return 1 if signed_area(self.points) >= 0 else -1

    def interior(self, index: int) -> tuple[float, float]:
        """(start, sweep) of the interior angle, anticlockwise. The sweep may be reflex."""
        here = self.points[index]
        following = heading(self.points[(index + 1) % self.count] - here)
        previous = heading(self.points[index - 1] - here)
        if self.orientation() > 0:
            return following, (previous - following) % 360
        return previous, (following - previous) % 360

    def angle(self, index: int) -> float:
        """Interior angle in degrees at vertex `index`."""
        return self.interior(index)[1]

    def angle_values(self) -> list[float]:
        """All interior angles."""
        return [self.angle(i) for i in range(self.count)]

    def centre(self) -> Point:
        """Average of the corners."""
        return centroid(self.points)


class TriangleKind(StrEnum):
    """Triangle type. All but `SCALENE`, `ACUTE` and `OBTUSE` constrain editing."""

    SCALENE = "scalene"
    ISOSCELES = "isosceles"
    EQUILATERAL = "equilateral"
    RIGHT = "right"
    RIGHT_ISOSCELES = "right_isosceles"
    ACUTE = "acute"
    OBTUSE = "obtuse"


@dataclass
class Triangle(Polygon):
    """A triangle."""

    kind: TriangleKind = TriangleKind.SCALENE
    # The apex of an isosceles triangle, or the right-angle vertex of a right-angled one.
    special_vertex: int = 0
    constructions: list[Construction] = field(default_factory=list)


class QuadKind(StrEnum):
    """Quadrilateral type. Each keeps its defining properties while edited."""

    SQUARE = "square"
    RECTANGLE = "rectangle"
    PARALLELOGRAM = "parallelogram"
    RHOMBUS = "rhombus"
    TRAPEZIUM = "trapezium"  # sides 1 and 3 (BC and DA) are parallel
    KITE = "kite"  # symmetrical about the diagonal AC
    IRREGULAR = "irregular"


@dataclass
class Quadrilateral(Polygon):
    """A quadrilateral ABCD."""

    kind: QuadKind = QuadKind.IRREGULAR
    # Diagonal 0 is AC, diagonal 1 is BD.
    diagonals: list[bool] = field(default_factory=lambda: [False, False])
    diagonal_style: LineStyle = LineStyle.SOLID
    intersection_dot: bool = False
    intersection_label: str = ""


MIN_REGULAR_SIDES = 5
MAX_REGULAR_SIDES = 10
POLYGON_NAMES = {
    5: "Pentagon",
    6: "Hexagon",
    7: "Heptagon",
    8: "Octagon",
    9: "Nonagon",
    10: "Decagon",
}


@dataclass
class RegularPolygon(Polygon):
    """A polygon with equal sides and angles."""

    show_centre: bool = False
    centre_label: str = ""
    show_radii: bool = False
    # The angle at the centre between the radii to vertices 0 and 1.
    central_angle: AngleMark = field(default_factory=AngleMark)


class ElementKind(StrEnum):
    """Something drawn in or on a circle."""

    RADIUS = "radius"
    DIAMETER = "diameter"
    CHORD = "chord"
    TANGENT = "tangent"
    ARC = "arc"
    SECTOR = "sector"
    SEGMENT = "segment"
    CENTRAL_ANGLE = "central_angle"
    INSCRIBED_ANGLE = "inscribed_angle"
    CYCLIC_QUADRILATERAL = "cyclic_quadrilateral"


# How many points on the circumference each element is defined by.
ELEMENT_POINTS = {
    ElementKind.RADIUS: 1,
    ElementKind.DIAMETER: 1,
    ElementKind.CHORD: 2,
    ElementKind.TANGENT: 1,
    ElementKind.ARC: 2,
    ElementKind.SECTOR: 2,
    ElementKind.SEGMENT: 2,
    ElementKind.CENTRAL_ANGLE: 2,
    ElementKind.INSCRIBED_ANGLE: 3,
    ElementKind.CYCLIC_QUADRILATERAL: 4,
}


@dataclass
class CircleElement:
    """A feature of a circle, placed by angles (degrees) round the circumference.

    Arcs, sectors, segments and central angles run anticlockwise from the first angle to the
    second. An inscribed angle sits at the middle point.
    """

    kind: ElementKind
    at: list[float]
    points: list[VertexMark] = field(default_factory=list)  # one per entry of `at`
    # The radius or diameter label, or the label of a chord, arc or tangent.
    mark: SideMark = field(default_factory=SideMark)
    # Angle marks: at the centre, the inscribed vertex, or each cyclic quadrilateral corner.
    angles: list[AngleMark] = field(default_factory=list)
    shading: Shading = Shading.NONE
    length: float = 25.0  # half-length of a tangent in mm
    show_radius: bool = True  # a tangent's radius to the point of contact

    def __post_init__(self) -> None:
        _pad(self.points, len(self.at), VertexMark)
        corners = {
            ElementKind.CENTRAL_ANGLE: 1,
            ElementKind.SECTOR: 1,
            ElementKind.INSCRIBED_ANGLE: 1,
            ElementKind.CYCLIC_QUADRILATERAL: 4,
        }
        _pad(self.angles, corners.get(self.kind, 0), AngleMark)


@dataclass
class Circle:
    """A circle with its features."""

    id: str
    middle: Point
    radius: float
    show_circle: bool = True
    show_centre: bool = True
    centre_mark: VertexMark = field(default_factory=VertexMark)
    elements: list[CircleElement] = field(default_factory=list)

    def point_at(self, degrees: float) -> Point:
        """Point of the circumference."""
        return self.middle + Point(self.radius, 0.0).rotated(degrees)

    def centre(self) -> Point:
        """The centre."""
        return self.middle


Shape = Triangle | Quadrilateral | RegularPolygon | Circle
