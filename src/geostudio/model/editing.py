"""One interface for editing any kind of shape: drag handles, move, rotate and flip."""

import math

from geostudio.model import constraints, quad_constraints
from geostudio.model.constraints import MIN_SIDE, ConstraintError
from geostudio.model.geometry import Point, distance, heading
from geostudio.model.shapes import (
    Circle,
    CircleElement,
    ElementKind,
    Polygon,
    Quadrilateral,
    RegularPolygon,
    Shape,
    Triangle,
)

MIN_RADIUS = 3.0  # mm


def handles(shape: Shape) -> list[Point]:
    """Points that can be dragged to reshape.

    A circle's handles are its centre, one on the right to resize, then every element point.
    """
    if isinstance(shape, Circle):
        rim = [shape.point_at(t) for element in shape.elements for t in element.at]
        return [shape.middle, shape.point_at(0), *rim]
    return list(shape.points)


def move_handle(shape: Shape, index: int, target: Point) -> None:
    """Drag handle `index` to `target`, changing the shape in place."""
    if isinstance(shape, Triangle):
        shape.points = constraints.move_vertex(shape, index, target)
    elif isinstance(shape, Quadrilateral):
        shape.points = quad_constraints.move_vertex(shape, index, target)
    elif isinstance(shape, RegularPolygon):
        _move_regular(shape, index, target)
    elif index == 0:
        shape.middle = target
    elif index == 1:
        shape.radius = max(MIN_RADIUS, distance(shape.middle, target))
    else:
        number = index - 2
        for element in shape.elements:
            if number < len(element.at):
                if distance(shape.middle, target) > 0.1:
                    moved = list(element.at)
                    moved[number] = round(heading(target - shape.middle), 2)
                    if element.kind != ElementKind.CYCLIC_QUADRILATERAL or _in_turn(moved):
                        element.at = moved
                return
            number -= len(element.at)


def _in_turn(angles: list[float]) -> bool:
    """Whether the positions go once round the circle, so that the sides do not cross."""
    steps = [(b - a) % 360 for a, b in zip(angles, [*angles[1:], angles[0]], strict=True)]
    return min(steps) > 0 and round(sum(steps)) in (360, 360 * (len(angles) - 1))


def _move_regular(shape: RegularPolygon, index: int, target: Point) -> None:
    """Resize and turn about the centre so that the dragged corner follows."""
    centre = shape.centre()
    old, new = shape.points[index] - centre, target - centre
    if new.length * 2 * math.sin(math.pi / shape.count) < MIN_SIDE:
        return
    turn = heading(new) - heading(old)
    factor = new.length / old.length
    shape.points = [centre + (p - centre).rotated(turn) * factor for p in shape.points]


def set_side_length(shape: Polygon, index: int, length: float) -> None:
    """Type a new length for one side of a polygon."""
    if isinstance(shape, Triangle):
        shape.points = constraints.set_side_length(shape, index, length)
    elif isinstance(shape, Quadrilateral):
        shape.points = quad_constraints.set_side_length(shape, index, length)
    else:
        if length < MIN_SIDE:
            raise ConstraintError(f"Every side must be at least {MIN_SIDE:g} mm.")
        centre, factor = shape.centre(), length / shape.side_length(index)
        shape.points = [centre + (p - centre) * factor for p in shape.points]


def set_angle(shape: Polygon, index: int, degrees: float) -> None:
    """Type a new size for one angle of a polygon."""
    if isinstance(shape, Triangle):
        shape.points = constraints.set_angle(shape, index, degrees)
    elif isinstance(shape, Quadrilateral):
        shape.points = quad_constraints.set_angle(shape, index, degrees)
    else:
        raise ConstraintError("The angles of a regular polygon are fixed.")


def translate(shape: Shape, delta: Point) -> None:
    """Move the shape by `delta`."""
    if isinstance(shape, Circle):
        shape.middle = shape.middle + delta
    else:
        shape.points = [p + delta for p in shape.points]


def rotate(shape: Shape, degrees: float) -> None:
    """Rotate anticlockwise about the shape's centre."""
    if isinstance(shape, Circle):
        for element in shape.elements:
            element.at = [(t + degrees) % 360 for t in element.at]
    else:
        centre = shape.centre()
        shape.points = [p.rotated(degrees, centre) for p in shape.points]
    reset_offsets(shape)


def flip(shape: Shape, horizontal: bool = True) -> None:
    """Mirror left-right, or top-bottom when `horizontal` is False."""
    if isinstance(shape, Circle):
        for element in shape.elements:
            _flip_element(element, horizontal)
    else:
        centre = shape.centre()
        if horizontal:
            shape.points = [Point(2 * centre.x - p.x, p.y) for p in shape.points]
        else:
            shape.points = [Point(p.x, 2 * centre.y - p.y) for p in shape.points]
    reset_offsets(shape)


def _flip_element(element: CircleElement, horizontal: bool) -> None:
    element.at = [((180 - t) if horizontal else -t) % 360 for t in element.at]
    # Mirroring reverses the direction of travel, so swap the ends of anything that runs
    # anticlockwise from one point to another.
    if element.kind in (
        ElementKind.ARC,
        ElementKind.SECTOR,
        ElementKind.SEGMENT,
        ElementKind.CENTRAL_ANGLE,
    ):
        element.at.reverse()
        element.points.reverse()


def reset_offsets(shape: Shape) -> None:
    """Forget manual label nudges, which no longer make sense once a shape has turned."""
    zero = Point(0.0, 0.0)
    if isinstance(shape, Circle):
        shape.centre_mark.offset = zero
        for element in shape.elements:
            element.mark.offset = zero
            for point in element.points:
                point.offset = zero
            for angle in element.angles:
                angle.offset = zero
        return
    for vertex in shape.vertices:
        vertex.offset = zero
    for angle in shape.angles:
        angle.offset = zero
    for side in shape.sides:
        side.offset = zero
