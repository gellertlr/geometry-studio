"""Diagrams used by the golden, round-trip and export tests."""

from collections.abc import Callable

from geostudio.model.annotations import (
    AngleMark,
    AngleStyle,
    ExteriorAngle,
    LineStyle,
    Shading,
)
from geostudio.model.document import Diagram
from geostudio.model.factory import (
    new_angle,
    new_line,
    new_quadrilateral,
    new_regular_polygon,
)
from geostudio.model.geometry import Point
from geostudio.model.shapes import (
    AngleType,
    LineKind,
    Polygon,
    QuadKind,
    Shape,
)
from geostudio.model.templates import (
    angle_arrangements,
    circle_features,
    circle_with_tangent,
    constructions,
    exterior_and_tight_angle,
    isosceles_find_x,
    parallels_alternate_angles,
    rectangle_with_diagonals,
    right_with_altitude,
    three_parallels_corresponding,
)


def polygon(diagram: Diagram, shape_id: str = "shape1") -> Polygon:
    """A shape known to be a polygon."""
    shape = diagram.shape(shape_id)
    assert isinstance(shape, Polygon)
    return shape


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
    pentagon.show_centre = True
    pentagon.set_all_radii(True)
    pentagon.centre_label = "O"
    pentagon.central_angles[0] = AngleMark(style=AngleStyle.ARC, label="x")
    hexagon = new_regular_polygon("shape2", 6, list("PQRSTU"))
    hexagon.points = [p + Point(80, 0) for p in hexagon.points]
    hexagon.angles[0] = AngleMark(style=AngleStyle.ARC, show_value=True)
    hexagon.exterior_angles = [
        ExteriorAngle(vertex=3, mark=AngleMark(style=AngleStyle.ARC, label="y"))
    ]
    for side in hexagon.sides:
        side.ticks = 1
    return Diagram([pentagon, hexagon])


def single_angles() -> Diagram:
    """One of every single angle type."""
    shapes: list[Shape] = []
    for number, angle_type in enumerate(AngleType):
        angle = new_angle(f"shape{number + 1}", angle_type)
        angle.vertex = Point(number * 80.0, 0)
        angle.angles[0].label = "x" if angle_type != AngleType.RIGHT else ""
        shapes.append(angle)
    return Diagram(shapes)


def straight_lines() -> Diagram:
    """Segment with its length, a ray, and a line with arrows."""
    segment = new_line("shape1", LineKind.SEGMENT)
    segment.mark.show_value = True
    ray = new_line("shape2", LineKind.RAY, {"A", "B"})
    ray.start, ray.end = Point(0, -18), Point(50, -10)
    line = new_line("shape3", LineKind.LINE, {"A", "B", "C", "D"})
    line.start, line.end = Point(0, -32), Point(50, -32)
    line.mark.arrows = 2
    return Diagram([segment, ray, line])


SAMPLES: dict[str, Callable[[], Diagram]] = {
    "parallels_alternate_angles": parallels_alternate_angles,
    "three_parallels_corresponding": three_parallels_corresponding,
    "single_angles": single_angles,
    "angle_arrangements": angle_arrangements,
    "straight_lines": straight_lines,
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
