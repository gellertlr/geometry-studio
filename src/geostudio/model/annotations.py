"""Markings that can be attached to vertices, angles and sides."""

from dataclasses import dataclass, field
from enum import StrEnum

from geostudio.model.geometry import Point


class AngleStyle(StrEnum):
    """How an angle is marked."""

    NONE = "none"
    ARC = "arc"
    RIGHT = "right"
    AUTO = "auto"  # an arc, or the little square when the angle is exactly 90°


class Shading(StrEnum):
    """How a region is filled."""

    NONE = "none"
    GREY = "grey"
    HATCH = "hatch"


class LineStyle(StrEnum):
    """Stroke pattern of a line."""

    SOLID = "solid"
    DASHED = "dashed"
    DOTTED = "dotted"


@dataclass
class VertexMark:
    """Label and optional dot at a vertex."""

    label: str = ""
    italic: bool = False
    dot: bool = False
    # Manual nudge in mm, added to the automatic position.
    offset: Point = field(default_factory=lambda: Point(0.0, 0.0))


@dataclass
class AngleMark:
    """Arc or right-angle square, with an optional label."""

    style: AngleStyle = AngleStyle.NONE
    arcs: int = 1
    radius: float | None = None  # None means the style's default radius
    fill: bool = False
    label: str = ""
    show_value: bool = False  # label with the measured size when `label` is empty
    offset: Point = field(default_factory=lambda: Point(0.0, 0.0))

    def turn_on(self) -> None:
        """Give an angle with no mark the automatic one: an arc, or the square at 90°."""
        if self.style == AngleStyle.NONE:
            self.style = AngleStyle.AUTO


@dataclass
class SideMark:
    """Length label, equal-length ticks, parallel arrows and line style of a side."""

    label: str = ""
    show_value: bool = False  # label with the measured length when `label` is empty
    horizontal: bool = False  # keep the label level instead of parallel to the side
    ticks: int = 0
    arrows: int = 0
    reverse_arrows: bool = False
    line_style: LineStyle = LineStyle.SOLID
    offset: Point = field(default_factory=lambda: Point(0.0, 0.0))
    # A marked point halfway along the side.
    midpoint_dot: bool = False
    midpoint_label: str = ""


class ConstructionKind(StrEnum):
    """Extra lines that can be drawn inside a triangle."""

    ALTITUDE = "altitude"
    MEDIAN = "median"
    ANGLE_BISECTOR = "angle_bisector"
    PERPENDICULAR_BISECTOR = "perpendicular_bisector"


@dataclass
class Construction:
    """A construction line.

    `index` is the vertex it starts from, except for a perpendicular bisector, where it is
    the side being bisected.
    """

    kind: ConstructionKind
    index: int = 0
    foot_label: str = ""


@dataclass
class ExteriorAngle:
    """A side produced beyond a vertex, showing the exterior angle there."""

    vertex: int = 0
    # True extends the side arriving from the previous vertex, False the side from the next one.
    extend_previous: bool = True
    length: float = 18.0
    mark: AngleMark = field(default_factory=lambda: AngleMark(style=AngleStyle.AUTO))


@dataclass
class Note:
    """Free text. Without a position it is centred below the drawing."""

    text: str = ""
    position: Point | None = None
