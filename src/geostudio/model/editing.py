"""One interface for editing any kind of shape: drag handles, move, rotate and flip."""

import math

from geostudio.model import constraints, lines, quad_constraints
from geostudio.model.constraints import MIN_SIDE, ConstraintError
from geostudio.model.geometry import Point, distance, heading
from geostudio.model.shapes import (
    AngleSetup,
    Circle,
    CircleElement,
    ElementKind,
    LineShape,
    ParallelSet,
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
    if isinstance(shape, AngleSetup):
        return [shape.vertex, *(shape.ray_end(i) for i in range(len(shape.rays)))]
    if isinstance(shape, ParallelSet):
        return lines.parallel_handles(shape)
    if isinstance(shape, LineShape):
        return [shape.start, shape.end]
    return list(shape.points)


def segments(shape: Shape) -> list[tuple[Point, Point]]:
    """The straight lines of a shape, for clicking on."""
    if isinstance(shape, Circle):
        return []
    if isinstance(shape, AngleSetup):
        return [(shape.vertex, shape.ray_end(i)) for i in range(len(shape.rays))]
    if isinstance(shape, ParallelSet):
        return [shape.line_ends(i) for i in range(shape.count + 1)]
    if isinstance(shape, LineShape):
        return [(shape.start, shape.end)]
    return [shape.side_ends(i) for i in range(shape.count)]


def angle_sites(shape: Shape) -> list[tuple[int, Point, float, float]]:
    """(index, vertex, start, sweep) of every angle that can be marked in `shape.angles`."""
    if isinstance(shape, Circle | LineShape):
        return []
    if isinstance(shape, AngleSetup):
        return [(i, shape.vertex, *shape.sector(i)) for i in range(shape.sector_count)]
    if isinstance(shape, ParallelSet):
        return [(i, shape.crossing(i // 4), *shape.sector(i)) for i in range(4 * shape.count)]
    return [(i, shape.points[i], *shape.interior(i)) for i in range(shape.count)]


def move_handle(shape: Shape, index: int, target: Point) -> None:
    """Drag handle `index` to `target`, changing the shape in place."""
    if isinstance(shape, Triangle):
        shape.points = constraints.move_vertex(shape, index, target)
    elif isinstance(shape, Quadrilateral):
        shape.points = quad_constraints.move_vertex(shape, index, target)
    elif isinstance(shape, RegularPolygon):
        _move_regular(shape, index, target)
    elif isinstance(shape, AngleSetup):
        if index == 0:
            shape.vertex = target
        else:
            lines.move_ray(shape, index - 1, target)
    elif isinstance(shape, ParallelSet):
        lines.move_parallel_handle(shape, index, target)
    elif isinstance(shape, LineShape):
        other = shape.end if index == 0 else shape.start
        if distance(other, target) >= MIN_SIDE:
            if index == 0:
                shape.start = target
            else:
                shape.end = target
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
    if isinstance(shape, Circle | ParallelSet):
        shape.middle = shape.middle + delta
    elif isinstance(shape, AngleSetup):
        shape.vertex = shape.vertex + delta
    elif isinstance(shape, LineShape):
        shape.start, shape.end = shape.start + delta, shape.end + delta
    else:
        shape.points = [p + delta for p in shape.points]


def rotate(shape: Shape, degrees: float) -> None:
    """Rotate anticlockwise about the shape's centre."""
    if isinstance(shape, Circle):
        for element in shape.elements:
            element.at = [(t + degrees) % 360 for t in element.at]
    elif isinstance(shape, AngleSetup):
        for ray in shape.rays:
            ray.heading = (ray.heading + degrees) % 360
    elif isinstance(shape, ParallelSet):
        shape.rotation = (shape.rotation + degrees) % 360
    elif isinstance(shape, LineShape):
        centre = shape.centre()
        shape.start = shape.start.rotated(degrees, centre)
        shape.end = shape.end.rotated(degrees, centre)
    else:
        centre = shape.centre()
        shape.points = [p.rotated(degrees, centre) for p in shape.points]
    reset_offsets(shape)


def flip(shape: Shape, horizontal: bool = True) -> None:
    """Mirror left-right, or top-bottom when `horizontal` is False."""
    if isinstance(shape, Circle):
        for element in shape.elements:
            _flip_element(element, horizontal)
    elif isinstance(shape, AngleSetup):
        lines.flip_setup(shape, horizontal)
    elif isinstance(shape, ParallelSet):
        _flip_parallels(shape, horizontal)
    elif isinstance(shape, LineShape):
        centre = shape.centre()
        shape.start = _mirror(shape.start, centre, horizontal)
        shape.end = _mirror(shape.end, centre, horizontal)
    else:
        centre = shape.centre()
        shape.points = [_mirror(p, centre, horizontal) for p in shape.points]
    reset_offsets(shape)


def _mirror(point: Point, centre: Point, horizontal: bool) -> Point:
    if horizontal:
        return Point(2 * centre.x - point.x, point.y)
    return Point(point.x, 2 * centre.y - point.y)


def _flip_parallels(shape: ParallelSet, horizontal: bool) -> None:
    """Mirror parallel lines, moving each mark to its mirrored angle.

    The lines keep their reading direction, so only the transversal's slant changes
    (left-right), or the order of the lines as well (top-bottom).
    """
    rotation = shape.rotation
    shape.rotation = (-rotation) % 360
    shape.transversal = 180 - shape.transversal
    old = list(shape.angles)
    for line in range(shape.count):
        if horizontal:
            # Quadrants swap left for right.
            source, order = line, (1, 0, 3, 2)
        else:
            # Quadrants swap top for bottom, and the lines change places.
            source, order = shape.count - 1 - line, (3, 2, 1, 0)
        for quadrant in range(4):
            shape.angles[4 * line + quadrant] = old[4 * source + order[quadrant]]
    if horizontal:
        for line in range(shape.count):
            shape.ends[2 * line], shape.ends[2 * line + 1] = (
                shape.ends[2 * line + 1],
                shape.ends[2 * line],
            )
    else:
        parallel = shape.ends[: 2 * shape.count]
        pairs = [parallel[2 * i : 2 * i + 2] for i in range(shape.count)]
        shape.ends[: 2 * shape.count] = [mark for pair in reversed(pairs) for mark in pair]
        shape.ends[-2], shape.ends[-1] = shape.ends[-1], shape.ends[-2]
        shape.lines[: shape.count] = shape.lines[: shape.count][::-1]
        shape.crossings.reverse()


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
    if isinstance(shape, AngleSetup):
        shape.vertex_mark.offset = zero
        for ray in shape.rays:
            ray.end.offset = ray.mark.offset = zero
        for angle in shape.angles:
            angle.offset = zero
        return
    if isinstance(shape, ParallelSet):
        for end in [*shape.ends, *shape.crossings]:
            end.offset = zero
        for line in shape.lines:
            line.offset = zero
        for angle in shape.angles:
            angle.offset = zero
        return
    if isinstance(shape, LineShape):
        shape.mark.offset = zero
        for end in shape.ends:
            end.offset = zero
        return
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
