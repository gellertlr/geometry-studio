"""Shapes. Side `i` of a polygon runs from vertex `i` to vertex `i + 1`."""

import math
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
    look: dict[str, Any] = field(default_factory=dict)  # per-shape overrides of the style
    whole_numbers: bool = False  # lengths in whole cm, angles in whole degrees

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
    # Which radii (centre to vertex) are drawn, one flag per vertex.
    radii: list[bool] = field(default_factory=list)
    # The angle at the centre from radius `i` to the next drawn radius, anticlockwise.
    central_angles: list[AngleMark] = field(default_factory=list)

    def pad_marks(self) -> None:
        """Also keep one radius flag and one central angle per corner."""
        super().pad_marks()
        self.radii.extend(False for _ in range(self.count - len(self.radii)))
        del self.radii[self.count :]
        _pad(self.central_angles, self.count, AngleMark)

    @property
    def show_radii(self) -> bool:
        """Whether any radius is drawn."""
        return any(self.radii)

    def set_all_radii(self, shown: bool) -> None:
        """Draw every radius, or none."""
        self.radii = [shown] * self.count

    def gap_sweep(self, first: int, second: int) -> float:
        """Degrees anticlockwise at the centre from corner `first` to corner `second`."""
        centre = self.centre()
        return (heading(self.points[second] - centre) - heading(self.points[first] - centre)) % 360

    def radius_gaps(self) -> list[tuple[int, int]]:
        """(from, to) corner numbers of each gap between neighbouring drawn radii.

        Going anticlockwise round the centre. One drawn radius has no gap; two have two.
        """
        centre = self.centre()
        chosen = sorted(
            (i for i, shown in enumerate(self.radii) if shown),
            key=lambda i: heading(self.points[i] - centre) % 360,
        )
        if len(chosen) < 2:
            return []
        gaps = [(chosen[k], chosen[(k + 1) % len(chosen)]) for k in range(len(chosen))]
        return sorted(gaps)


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
    look: dict[str, Any] = field(default_factory=dict)  # per-shape overrides of the style
    whole_numbers: bool = False  # lengths in whole cm, angles in whole degrees

    def point_at(self, degrees: float) -> Point:
        """Point of the circumference."""
        return self.middle + Point(self.radius, 0.0).rotated(degrees)

    def centre(self) -> Point:
        """The centre."""
        return self.middle


class AngleSetupKind(StrEnum):
    """An arrangement of rays from one point."""

    SINGLE = "single"
    ON_LINE = "on_line"  # the first and last rays make a straight line
    AT_POINT = "at_point"
    VERTICALLY_OPPOSITE = "vertically_opposite"  # two lines crossing
    PERPENDICULAR = "perpendicular"


class AngleType(StrEnum):
    """The type a single angle is held to while edited."""

    ACUTE = "acute"
    RIGHT = "right"
    OBTUSE = "obtuse"
    STRAIGHT = "straight"
    REFLEX = "reflex"
    REVOLUTION = "revolution"


@dataclass
class Ray:
    """An arm leaving the vertex of an angle setup."""

    heading: float  # degrees anticlockwise from the positive x-axis
    length: float = 30.0
    arrow: bool = False
    end: VertexMark = field(default_factory=VertexMark)
    mark: SideMark = field(default_factory=SideMark)


@dataclass
class AngleSetup:
    """Rays from a point, kept in anticlockwise order.

    Sector `i` runs anticlockwise from ray `i` to the next ray. A single angle has one
    sector; angles on a straight line have no sector below the line.
    """

    id: str
    kind: AngleSetupKind
    vertex: Point
    rays: list[Ray]
    angles: list[AngleMark] = field(default_factory=list)
    vertex_mark: VertexMark = field(default_factory=VertexMark)
    angle_type: AngleType = AngleType.ACUTE  # used by a single angle
    look: dict[str, Any] = field(default_factory=dict)  # per-shape overrides of the style
    whole_numbers: bool = False  # lengths in whole cm, angles in whole degrees

    def __post_init__(self) -> None:
        _pad(self.angles, self.sector_count, AngleMark)

    @property
    def sector_count(self) -> int:
        """How many angles can be marked."""
        if self.kind == AngleSetupKind.SINGLE:
            return 1
        if self.kind == AngleSetupKind.ON_LINE:
            return len(self.rays) - 1
        return len(self.rays)

    def sector(self, index: int) -> tuple[float, float]:
        """(start, sweep) of sector `index`. Two identical rays make a full revolution."""
        start = self.rays[index].heading
        sweep = (self.rays[(index + 1) % len(self.rays)].heading - start) % 360
        return start % 360, sweep if sweep > 1e-6 else 360.0

    def ray_end(self, index: int) -> Point:
        """Far end of ray `index`."""
        ray = self.rays[index]
        return self.vertex + Point(ray.length, 0.0).rotated(ray.heading)

    def centre(self) -> Point:
        """The vertex."""
        return self.vertex


MAX_PARALLELS = 3


@dataclass
class ParallelSet:
    """Two or three parallel lines cut by a transversal.

    Line 0 is the top one before rotation. At each crossing the four angles are numbered
    anticlockwise from the one between the line's forward end and the upper transversal.
    So the angle at line `i`, quadrant `q`, has index `4 * i + q`.
    """

    id: str
    middle: Point
    count: int = 2
    rotation: float = 0.0  # heading of the parallel lines
    length: float = 80.0
    spacing: float = 28.0
    transversal: float = 62.0  # angle between the transversal and the lines, 0 to 180
    overhang: float = 14.0  # how far the transversal runs past the outer lines
    arrows: int = 1
    show_values: bool = False
    # Line labels in order: both ends of each parallel line, then both transversal ends.
    ends: list[VertexMark] = field(default_factory=list)
    crossings: list[VertexMark] = field(default_factory=list)
    angles: list[AngleMark] = field(default_factory=list)
    lines: list[SideMark] = field(default_factory=list)  # parallels, then the transversal
    look: dict[str, Any] = field(default_factory=dict)  # per-shape overrides of the style
    whole_numbers: bool = False  # lengths in whole cm, angles in whole degrees

    def __post_init__(self) -> None:
        self.pad_marks()

    def pad_marks(self) -> None:
        """Match the mark lists to the number of lines."""
        # The transversal's marks are last, so keep them when the number of lines changes.
        if len(self.ends) >= 4 and len(self.ends) != 2 * self.count + 2:
            tail = self.ends[-2:]
            body = self.ends[:-2]
            _pad(body, 2 * self.count, VertexMark)
            self.ends = body + tail
        _pad(self.ends, 2 * self.count + 2, VertexMark)
        if len(self.lines) >= 2 and len(self.lines) != self.count + 1:
            last = self.lines.pop()
            _pad(self.lines, self.count, SideMark)
            self.lines.append(last)
        _pad(self.lines, self.count + 1, SideMark)
        _pad(self.crossings, self.count, VertexMark)
        _pad(self.angles, 4 * self.count, AngleMark)

    def along(self) -> Point:
        """Unit vector along the parallel lines."""
        return Point(1.0, 0.0).rotated(self.rotation)

    def across(self) -> Point:
        """Unit vector along the transversal, pointing towards line 0."""
        return Point(1.0, 0.0).rotated(self.rotation + self.transversal)

    def offset(self, line: int) -> float:
        """Signed distance of a parallel line from the middle."""
        return ((self.count - 1) / 2 - line) * self.spacing

    def crossing(self, line: int) -> Point:
        """Where the transversal meets a parallel line."""
        rise = math.sin(math.radians(self.transversal))
        return self.middle + self.across() * (self.offset(line) / rise)

    def line_ends(self, line: int) -> tuple[Point, Point]:
        """Ends of parallel line `line`, or of the transversal when `line == count`."""
        if line < self.count:
            centre = self.middle + self.along().perpendicular() * self.offset(line)
            half = self.along() * (self.length / 2)
            return centre - half, centre + half
        beyond = self.across() * self.overhang
        return self.crossing(self.count - 1) - beyond, self.crossing(0) + beyond

    def sector(self, index: int) -> tuple[float, float]:
        """(start, sweep) of angle `index`."""
        quadrant = index % 4
        a = self.transversal
        starts, sweeps = (0.0, a, 180.0, 180.0 + a), (a, 180.0 - a, a, 180.0 - a)
        return (self.rotation + starts[quadrant]) % 360, sweeps[quadrant]

    def centre(self) -> Point:
        """Middle of the figure."""
        return self.middle


class LineKind(StrEnum):
    """Segment, ray (one arrowhead) or line (two)."""

    SEGMENT = "segment"
    RAY = "ray"
    LINE = "line"


@dataclass
class LineShape:
    """A single straight line, ray or segment."""

    id: str
    kind: LineKind
    start: Point
    end: Point
    ends: list[VertexMark] = field(default_factory=list)
    mark: SideMark = field(default_factory=SideMark)
    look: dict[str, Any] = field(default_factory=dict)  # per-shape overrides of the style
    whole_numbers: bool = False  # lengths in whole cm, angles in whole degrees

    def __post_init__(self) -> None:
        _pad(self.ends, 2, VertexMark)

    def centre(self) -> Point:
        """Midpoint."""
        return (self.start + self.end) * 0.5


Shape = Triangle | Quadrilateral | RegularPolygon | Circle | AngleSetup | ParallelSet | LineShape
