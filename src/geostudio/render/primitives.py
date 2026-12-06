"""The few things a diagram is drawn with, all in model coordinates (mm, y up)."""

from dataclasses import dataclass

from geostudio.model.geometry import Point, direction
from geostudio.render.style import Style
from geostudio.render.text import TextShape


@dataclass(frozen=True)
class Bounds:
    """Axis-aligned rectangle."""

    left: float
    bottom: float
    right: float
    top: float

    @property
    def width(self) -> float:
        """Horizontal size."""
        return self.right - self.left

    @property
    def height(self) -> float:
        """Vertical size."""
        return self.top - self.bottom

    @staticmethod
    def around(points: list[Point], pad: float = 0.0) -> "Bounds":
        """Smallest rectangle holding the points, grown by `pad`."""
        xs, ys = [p.x for p in points], [p.y for p in points]
        return Bounds(min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad)

    def union(self, other: "Bounds") -> "Bounds":
        """Smallest rectangle holding both."""
        return Bounds(
            min(self.left, other.left),
            min(self.bottom, other.bottom),
            max(self.right, other.right),
            max(self.top, other.top),
        )


@dataclass(frozen=True)
class Path:
    """Straight line segments joined end to end, optionally closed and filled."""

    points: tuple[Point, ...]
    closed: bool = False
    stroke: bool = True
    fill: str | None = None
    dash: tuple[float, ...] = ()
    round_cap: bool = False
    width_factor: float = 1.0  # relative to the style's line width
    style: Style | None = None  # this shape's own look, if it has one

    def bounds(self, line_width: float) -> Bounds:
        """Area covered, including the stroke."""
        return Bounds.around(list(self.points), line_width / 2 if self.stroke else 0.0)


@dataclass(frozen=True)
class Arc:
    """Part of a circle, anticlockwise from `start` degrees through `sweep` degrees."""

    centre: Point
    radius: float
    start: float
    sweep: float
    dash: tuple[float, ...] = ()
    style: Style | None = None

    def point_at(self, degrees: float) -> Point:
        """Point of the circle at the given angle."""
        return self.centre + direction(degrees) * self.radius

    def bounds(self, line_width: float) -> Bounds:
        """Area covered, including the stroke."""
        angles = [self.start, self.start + self.sweep]
        angles += [a for a in range(0, 811, 90) if angles[0] < a < angles[1]]
        return Bounds.around([self.point_at(a) for a in angles], line_width / 2)


@dataclass(frozen=True)
class Ring:
    """A full circle outline."""

    centre: Point
    radius: float
    style: Style | None = None

    def bounds(self, line_width: float) -> Bounds:
        """Area covered, including the stroke."""
        return Bounds.around([self.centre], self.radius + line_width / 2)


@dataclass(frozen=True)
class Dot:
    """Filled circle."""

    centre: Point
    radius: float
    style: Style | None = None

    def bounds(self, line_width: float) -> Bounds:
        """Area covered."""
        return Bounds.around([self.centre], self.radius)


@dataclass(frozen=True)
class Text:
    """Text rotated by `angle` degrees about its visual centre."""

    shape: TextShape
    centre: Point
    angle: float = 0.0
    # Identifies the label so the canvas can hit-test and drag it.
    key: str = ""
    # For an automatically placed label: the direction it may be pushed to clear other drawing.
    # None means the label was placed by hand (or is not a point or side label).
    away: Point | None = None
    style: Style | None = None

    def origin(self) -> Point:
        """Where the left end of the baseline falls."""
        middle = Point(
            (self.shape.left + self.shape.right) / 2, (self.shape.bottom + self.shape.top) / 2
        )
        return self.centre - middle.rotated(self.angle)

    def corners(self) -> list[Point]:
        """Corners of the ink box."""
        s, origin = self.shape, self.origin()
        box = [(s.left, s.bottom), (s.right, s.bottom), (s.right, s.top), (s.left, s.top)]
        return [origin + Point(x, y).rotated(self.angle) for x, y in box]

    def bounds(self, line_width: float) -> Bounds:
        """Area covered."""
        return Bounds.around(self.corners())


Primitive = Path | Arc | Ring | Dot | Text
