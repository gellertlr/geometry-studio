"""Points, vectors and the angle maths everything else is built on.

Coordinates are millimetres with the y-axis pointing up. Angles are in degrees,
measured anticlockwise from the positive x-axis.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass

EPSILON = 1e-9


@dataclass(frozen=True)
class Point:
    """A point, also used as a 2D vector."""

    x: float
    y: float

    def __add__(self, other: "Point") -> "Point":
        return Point(self.x + other.x, self.y + other.y)

    def __sub__(self, other: "Point") -> "Point":
        return Point(self.x - other.x, self.y - other.y)

    def __mul__(self, factor: float) -> "Point":
        return Point(self.x * factor, self.y * factor)

    __rmul__ = __mul__

    def __neg__(self) -> "Point":
        return Point(-self.x, -self.y)

    @property
    def length(self) -> float:
        """Length of this point seen as a vector."""
        return math.hypot(self.x, self.y)

    def unit(self) -> "Point":
        """Vector of length 1 in the same direction. A zero vector stays zero."""
        length = self.length
        return Point(0.0, 0.0) if length < EPSILON else Point(self.x / length, self.y / length)

    def perpendicular(self) -> "Point":
        """This vector turned 90 degrees anticlockwise."""
        return Point(-self.y, self.x)

    def rotated(self, degrees: float, centre: "Point | None" = None) -> "Point":
        """Rotate anticlockwise about `centre` (the origin by default)."""
        origin = centre or Point(0.0, 0.0)
        c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
        x, y = self.x - origin.x, self.y - origin.y
        return Point(origin.x + x * c - y * s, origin.y + x * s + y * c)


def dot(a: Point, b: Point) -> float:
    """Dot product of two vectors."""
    return a.x * b.x + a.y * b.y


def cross(a: Point, b: Point) -> float:
    """z-component of the cross product. Positive when `b` is anticlockwise from `a`."""
    return a.x * b.y - a.y * b.x


def distance(a: Point, b: Point) -> float:
    """Distance between two points."""
    return (b - a).length


def midpoint(a: Point, b: Point) -> Point:
    """Point halfway between `a` and `b`."""
    return Point((a.x + b.x) / 2, (a.y + b.y) / 2)


def direction(degrees: float) -> Point:
    """Unit vector pointing at the given angle."""
    return Point(math.cos(math.radians(degrees)), math.sin(math.radians(degrees)))


def heading(vector: Point) -> float:
    """Angle of a vector, in the range [0, 360)."""
    return math.degrees(math.atan2(vector.y, vector.x)) % 360.0


def angle_between(a: Point, b: Point) -> float:
    """Unsigned angle between two vectors, in the range [0, 180]."""
    return math.degrees(math.atan2(abs(cross(a, b)), dot(a, b)))


def interior_arc(vertex: Point, first: Point, second: Point) -> tuple[float, float]:
    """Return (start, sweep) of the non-reflex angle at `vertex` between two other points.

    The sweep is anticlockwise from `start` and lies in [0, 180].
    """
    a, b = first - vertex, second - vertex
    if cross(a, b) >= 0:
        return heading(a), angle_between(a, b)
    return heading(b), angle_between(a, b)


def project_onto_line(point: Point, a: Point, b: Point) -> Point:
    """Foot of the perpendicular from `point` to the line through `a` and `b`."""
    along = (b - a).unit()
    return a + along * dot(point - a, along)


def line_intersection(p1: Point, p2: Point, p3: Point, p4: Point) -> Point | None:
    """Intersection of line p1p2 with line p3p4, or None if they are parallel."""
    d1, d2 = p2 - p1, p4 - p3
    denominator = cross(d1, d2)
    if abs(denominator) < EPSILON:
        return None
    return p1 + d1 * (cross(p3 - p1, d2) / denominator)


def reflect(point: Point, a: Point, b: Point) -> Point:
    """Mirror image of `point` in the line through `a` and `b`."""
    foot = project_onto_line(point, a, b)
    return foot * 2 - point


def signed_area(points: Sequence[Point]) -> float:
    """Polygon area, positive when the vertices run anticlockwise."""
    pairs = zip(points, [*points[1:], points[0]], strict=True)
    return sum(cross(a, b) for a, b in pairs) / 2


def centroid(points: Sequence[Point]) -> Point:
    """Average of the points."""
    return Point(sum(p.x for p in points) / len(points), sum(p.y for p in points) / len(points))


def distance_to_segment(point: Point, a: Point, b: Point) -> float:
    """Shortest distance from `point` to the segment ab."""
    ab = b - a
    if ab.length < EPSILON:
        return distance(point, a)
    t = max(0.0, min(1.0, dot(point - a, ab) / dot(ab, ab)))
    return distance(point, a + ab * t)


def point_in_polygon(point: Point, polygon: Sequence[Point]) -> bool:
    """Even-odd test for whether `point` lies inside the polygon."""
    inside = False
    for a, b in zip(polygon, [*polygon[1:], polygon[0]], strict=True):
        if (a.y > point.y) != (b.y > point.y):
            crossing = a.x + (point.y - a.y) / (b.y - a.y) * (b.x - a.x)
            if point.x < crossing:
                inside = not inside
    return inside


def segments_cross(p1: Point, p2: Point, p3: Point, p4: Point) -> bool:
    """Whether segment p1p2 properly crosses segment p3p4."""
    d1, d2 = cross(p2 - p1, p3 - p1), cross(p2 - p1, p4 - p1)
    d3, d4 = cross(p4 - p3, p1 - p3), cross(p4 - p3, p2 - p3)
    return d1 * d2 < 0 and d3 * d4 < 0


def hatch_segments(
    polygon: Sequence[Point], spacing: float, degrees: float = 45.0
) -> list[tuple[Point, Point]]:
    """Parallel segments filling a polygon, `spacing` apart and tilted by `degrees`."""
    turned = [p.rotated(-degrees) for p in polygon]
    edges = list(zip(turned, [*turned[1:], turned[0]], strict=True))
    low, high = min(p.y for p in turned), max(p.y for p in turned)
    segments = []
    y = low + spacing / 2
    while y < high:
        crossings = sorted(
            a.x + (y - a.y) / (b.y - a.y) * (b.x - a.x) for a, b in edges if (a.y > y) != (b.y > y)
        )
        for left, right in zip(crossings[::2], crossings[1::2], strict=False):
            if right - left > 0.05:
                segments.append((Point(left, y).rotated(degrees), Point(right, y).rotated(degrees)))
        y += spacing
    return segments
