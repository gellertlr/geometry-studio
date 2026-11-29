"""Diagrams used by the golden, round-trip and export tests."""

from collections.abc import Callable

from geostudio.model.annotations import (
    AngleMark,
    AngleStyle,
    Construction,
    ConstructionKind,
    ExteriorAngle,
    LineStyle,
    Note,
)
from geostudio.model.document import Diagram
from geostudio.model.factory import new_triangle
from geostudio.model.geometry import Point
from geostudio.model.shapes import TriangleKind


def isosceles_find_x() -> Diagram:
    """Definition-of-done diagram 1."""
    t = new_triangle("shape1", TriangleKind.ISOSCELES)
    t.points = [Point(18, 49.45), Point(0, 0), Point(36, 0)]
    t.sides[0].ticks = t.sides[2].ticks = 1
    t.angles[0] = AngleMark(style=AngleStyle.ARC, arcs=1, label="40°")
    t.angles[1] = AngleMark(style=AngleStyle.ARC, arcs=2, label="x")
    t.angles[2] = AngleMark(style=AngleStyle.ARC, arcs=2)
    return Diagram([t])


def right_with_altitude() -> Diagram:
    """Right-angle square, altitude, computed side lengths and a note."""
    t = new_triangle("shape1", TriangleKind.RIGHT)
    t.constructions = [Construction(ConstructionKind.ALTITUDE, 1, foot_label="D")]
    t.sides[0].show_value = True
    t.sides[1].label = "x"
    t.sides[2].show_value = True
    return Diagram([t], [Note("Not drawn to scale")])


def exterior_and_tight_angle() -> Diagram:
    """Exterior angle, a leader line, arrows, dashed side and fill."""
    t = new_triangle("shape1", TriangleKind.SCALENE)
    t.points = [Point(70, 14), Point(0, 0), Point(50, 0)]
    t.angles[1] = AngleMark(style=AngleStyle.ARC, label="2x + 10°")
    t.angles[2] = AngleMark(style=AngleStyle.ARC, fill=True, show_value=True)
    t.exterior_angles = [ExteriorAngle(vertex=2, mark=AngleMark(style=AngleStyle.ARC, label="y"))]
    t.sides[0].arrows = 2
    t.sides[1].line_style = LineStyle.DASHED
    t.sides[2].line_style = LineStyle.DOTTED
    return Diagram([t])


def constructions() -> Diagram:
    """Median, bisector, perpendicular bisector and an altitude outside an obtuse triangle."""
    first = new_triangle("shape1", TriangleKind.SCALENE)
    first.constructions = [
        Construction(ConstructionKind.MEDIAN, 0),
        Construction(ConstructionKind.ANGLE_BISECTOR, 1),
        Construction(ConstructionKind.PERPENDICULAR_BISECTOR, 1),
    ]
    first.sides[0].ticks = 3
    first.sides[0].arrows = 1
    second = new_triangle("shape2", TriangleKind.OBTUSE, ["P", "Q", "R"])
    second.points = [p + Point(100, 0) for p in second.points]
    second.constructions = [Construction(ConstructionKind.ALTITUDE, 0)]
    return Diagram([first, second])


SAMPLES: dict[str, Callable[[], Diagram]] = {
    "isosceles_find_x": isosceles_find_x,
    "right_with_altitude": right_with_altitude,
    "exterior_and_tight_angle": exterior_and_tight_angle,
    "constructions": constructions,
}
