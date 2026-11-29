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
    Shading,
)
from geostudio.model.document import Diagram
from geostudio.model.factory import (
    new_circle,
    new_quadrilateral,
    new_regular_polygon,
    new_triangle,
)
from geostudio.model.geometry import Point
from geostudio.model.shapes import ElementKind, Polygon, QuadKind, TriangleKind


def polygon(diagram: Diagram, shape_id: str = "shape1") -> Polygon:
    """A shape known to be a polygon."""
    shape = diagram.shape(shape_id)
    assert isinstance(shape, Polygon)
    return shape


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


def circle_with_tangent() -> Diagram:
    """Definition-of-done diagram 3."""
    circle = new_circle("shape1", ElementKind.RADIUS, ElementKind.TANGENT)
    circle.elements[0].at = [160]
    circle.elements[0].points[0].label = ""
    circle.elements[0].mark.label = "5 cm"
    return Diagram([circle])


def rectangle_with_diagonals() -> Diagram:
    """Definition-of-done diagram 4."""
    quad = new_quadrilateral("shape1", QuadKind.RECTANGLE, list("PQRS"))
    quad.points = [Point(0, 50), Point(0, 0), Point(80, 0), Point(80, 50)]
    quad.diagonals = [True, True]
    quad.sides[1].label = "8 cm"
    quad.sides[2].label = "5 cm"
    quad.intersection_dot = True
    quad.intersection_label = "T"
    return Diagram([quad], [Note("Not drawn to scale")])


def quadrilaterals() -> Diagram:
    """Trapezium with arrows and hatching, kite with ticks, concave quadrilateral."""
    trapezium = new_quadrilateral("shape1", QuadKind.TRAPEZIUM)
    trapezium.sides[1].arrows = trapezium.sides[3].arrows = 1
    trapezium.angles[1] = AngleMark(style=AngleStyle.ARC, show_value=True)
    trapezium.shading = Shading.HATCH
    kite = new_quadrilateral("shape2", QuadKind.KITE, list("EFGH"))
    kite.points = [p + Point(80, 0) for p in kite.points]
    kite.sides[0].ticks = kite.sides[3].ticks = 1
    kite.sides[1].ticks = kite.sides[2].ticks = 2
    kite.diagonals = [True, True]
    kite.diagonal_style = LineStyle.DASHED
    dart = new_quadrilateral("shape3", QuadKind.IRREGULAR, list("PQRS"))
    dart.points = [Point(170, 45), Point(145, 0), Point(170, 15), Point(195, 0)]
    dart.angles[2] = AngleMark(style=AngleStyle.ARC, label="x", radius=4)
    dart.shading = Shading.GREY
    return Diagram([trapezium, kite, dart])


def regular_polygons() -> Diagram:
    """Centre, radii, central, interior and exterior angles."""
    pentagon = new_regular_polygon("shape1", 5)
    pentagon.show_centre = pentagon.show_radii = True
    pentagon.centre_label = "O"
    pentagon.central_angle = AngleMark(style=AngleStyle.ARC, label="x")
    hexagon = new_regular_polygon("shape2", 6, list("PQRSTU"))
    hexagon.points = [p + Point(80, 0) for p in hexagon.points]
    hexagon.angles[0] = AngleMark(style=AngleStyle.ARC, show_value=True)
    hexagon.exterior_angles = [
        ExteriorAngle(vertex=3, mark=AngleMark(style=AngleStyle.ARC, label="y"))
    ]
    for side in hexagon.sides:
        side.ticks = 1
    return Diagram([pentagon, hexagon])


def circle_features() -> Diagram:
    """Sector, segment, chord, diameter, inscribed and central angle, cyclic quadrilateral."""
    first = new_circle("shape1", ElementKind.SECTOR, ElementKind.SEGMENT)
    first.elements[0].shading = Shading.GREY
    first.elements[0].angles[0].show_value = True
    first.elements[1].shading = Shading.HATCH
    second = new_circle("shape2", ElementKind.CENTRAL_ANGLE, ElementKind.INSCRIBED_ANGLE)
    second.middle = Point(105, 28)
    second.elements[1].points[0].label = second.elements[0].points[0].label
    second.elements[1].points[2].label = second.elements[0].points[1].label
    second.elements[0].angles[0].label = "2x"
    second.elements[1].angles[0].label = "x"
    third = new_circle("shape3", ElementKind.CYCLIC_QUADRILATERAL)
    third.middle = Point(182, 28)
    third.show_centre = False
    for corner, label in zip(third.elements[0].angles, ("a", "b", "", ""), strict=True):
        corner.label = label
        corner.style = AngleStyle.ARC if label else AngleStyle.NONE
    fourth = new_circle("shape4", ElementKind.DIAMETER, ElementKind.CHORD, ElementKind.ARC)
    fourth.middle = Point(259, 28)
    fourth.elements[0].mark.show_value = True
    fourth.elements[2].mark.label = "s"
    return Diagram([first, second, third, fourth])


SAMPLES: dict[str, Callable[[], Diagram]] = {
    "circle_with_tangent": circle_with_tangent,
    "rectangle_with_diagonals": rectangle_with_diagonals,
    "quadrilaterals": quadrilaterals,
    "regular_polygons": regular_polygons,
    "circle_features": circle_features,
    "isosceles_find_x": isosceles_find_x,
    "right_with_altitude": right_with_altitude,
    "exterior_and_tight_angle": exterior_and_tight_angle,
    "constructions": constructions,
}
