"""Editing rules for quadrilaterals. Vertices run A, B, C, D (indices 0 to 3).

Like `constraints`, these return new points and refuse edits that would spoil the shape.
"""

import math

from geostudio.model.constraints import MIN_ANGLE, MIN_SIDE, ConstraintError
from geostudio.model.geometry import (
    Point,
    cross,
    distance,
    dot,
    midpoint,
    project_onto_line,
    reflect,
    segments_cross,
    signed_area,
)
from geostudio.model.shapes import QuadKind, Quadrilateral


def is_usable(points: list[Point]) -> bool:
    """Simple (not self-crossing), with no side or corner collapsed."""
    sides = [distance(points[i], points[(i + 1) % 4]) for i in range(4)]
    if min(sides) < MIN_SIDE or abs(signed_area(points)) < max(sides) * 0.5:
        return False
    if segments_cross(points[0], points[1], points[2], points[3]):
        return False
    if segments_cross(points[1], points[2], points[3], points[0]):
        return False
    for i in range(4):
        a, b = points[i - 1] - points[i], points[(i + 1) % 4] - points[i]
        if abs(cross(a.unit(), b.unit())) < 0.01 and dot(a, b) > 0:
            return False
    return True


def move_vertex(quad: Quadrilateral, index: int, target: Point) -> list[Point]:
    """Points after dragging vertex `index` towards `target`."""
    old = quad.points
    points = list(old)
    kind = quad.kind
    opposite, nxt, prv = (index + 2) % 4, (index + 1) % 4, (index + 3) % 4
    sign = quad.orientation()

    if kind == QuadKind.SQUARE:
        fixed = old[opposite]
        points[index] = target
        middle = midpoint(fixed, target)
        half = (target - middle).perpendicular() * sign
        points[nxt], points[prv] = middle + half, middle - half
    elif kind == QuadKind.RECTANGLE:
        fixed = old[opposite]
        u = (old[nxt] - fixed).unit()
        v = (old[prv] - fixed).unit()
        points[index] = target
        points[nxt] = fixed + u * dot(target - fixed, u)
        points[prv] = fixed + v * dot(target - fixed, v)
        if dot(target - fixed, u) <= 0 or dot(target - fixed, v) <= 0:
            return list(old)
    elif kind == QuadKind.PARALLELOGRAM:
        points[index] = target
        points[prv] = target + old[opposite] - old[nxt]
    elif kind == QuadKind.RHOMBUS:
        fixed = old[opposite]
        half_width = distance(old[nxt], old[prv]) / 2
        points[index] = target
        middle = midpoint(fixed, target)
        across = (target - fixed).unit().perpendicular() * (half_width * sign)
        points[nxt], points[prv] = middle + across, middle - across
    elif kind == QuadKind.TRAPEZIUM:
        # The parallel sides are 1-2 and 3-0. The partner on the same side shares the height.
        partner = {0: 3, 3: 0, 1: 2, 2: 1}[index]
        first, second = (old[1], old[2]) if index in (0, 3) else (old[3], old[0])
        normal = (second - first).unit().perpendicular()
        points[index] = target
        points[partner] = old[partner] + normal * dot(target - old[index], normal)
    elif kind == QuadKind.KITE:
        top, bottom = old[0], old[2]
        if index in (0, 2):
            points[index] = project_onto_line(target, top, bottom)
            if dot(points[2] - points[0], bottom - top) <= 0:
                return list(old)
        else:
            points[index] = target
            points[4 - index] = reflect(target, top, bottom)
    else:
        points[index] = target

    return points if is_usable(points) else list(old)


def _checked(points: list[Point]) -> list[Point]:
    if not is_usable(points):
        raise ConstraintError("Those values do not give a shape that can be drawn.")
    return points


def _from_two_sides(quad: Quadrilateral, first: float, second: float, corner: float) -> list[Point]:
    """A parallelogram with AB = `first`, BC = `second` and angle B = `corner` degrees."""
    a, b = quad.points[0], quad.points[1]
    to_a = (a - b).unit()
    # Turning from BA to BC goes anticlockwise for an anticlockwise quadrilateral.
    to_c = to_a.rotated(corner * quad.orientation())
    start = b + to_a * first
    return [start, b, b + to_c * second, start + to_c * second]


def set_side_length(quad: Quadrilateral, index: int, length: float) -> list[Point]:
    """Points after typing a new length for side `index`."""
    if length < MIN_SIDE:
        raise ConstraintError(f"Every side must be at least {MIN_SIDE:g} mm.")
    kind = quad.kind
    sides = quad.side_lengths()
    corner = quad.angle(1)

    if kind == QuadKind.SQUARE:
        return _checked(_from_two_sides(quad, length, length, 90))
    if kind == QuadKind.RHOMBUS:
        return _checked(_from_two_sides(quad, length, length, corner))
    if kind in (QuadKind.RECTANGLE, QuadKind.PARALLELOGRAM):
        first, second = sides[0], sides[1]
        if index % 2 == 0:
            first = length
        else:
            second = length
        return _checked(_from_two_sides(quad, first, second, corner))
    if kind == QuadKind.KITE:
        return _checked(_kite_side(quad, index, length))

    # Trapezium and irregular: stretch the side along its own direction.
    start, end = quad.side_ends(index)
    moved = (index + 1) % 4
    target = start + (end - start).unit() * length
    if kind == QuadKind.TRAPEZIUM:
        points = move_vertex(quad, moved, target)
        if points == quad.points:
            raise ConstraintError("That length does not give a trapezium that can be drawn.")
        return points
    points = list(quad.points)
    points[moved] = target
    return _checked(points)


def _kite_side(quad: Quadrilateral, index: int, length: float) -> list[Point]:
    """AB = AD and CB = CD. The diagonal BD keeps its length; A or C slides along the axis."""
    points = list(quad.points)
    tip = 0 if index in (0, 3) else 2
    foot = project_onto_line(points[1], points[0], points[2])
    half_width = distance(points[1], foot)
    if length <= half_width:
        raise ConstraintError(f"This side must be longer than {half_width / 10:.2f} cm.")
    outward = (points[tip] - foot).unit()
    if outward.length == 0:
        outward = (points[tip] - points[2 - tip]).unit()
    points[tip] = foot + outward * math.sqrt(length**2 - half_width**2)
    return points


def set_angle(quad: Quadrilateral, index: int, degrees: float) -> list[Point]:
    """Points after typing a new size for the angle at vertex `index`."""
    kind = quad.kind
    if kind in (QuadKind.SQUARE, QuadKind.RECTANGLE):
        raise ConstraintError("Every angle of this shape is 90°.")
    if not MIN_ANGLE <= degrees <= 360 - MIN_ANGLE:
        raise ConstraintError("An angle must be between 1° and 359°.")
    sides = quad.side_lengths()

    if kind in (QuadKind.PARALLELOGRAM, QuadKind.RHOMBUS):
        if degrees >= 180 - MIN_ANGLE:
            raise ConstraintError("This angle must be less than 180°.")
        at_b = degrees if index % 2 == 1 else 180 - degrees
        return _checked(_from_two_sides(quad, sides[0], sides[1], at_b))
    if kind == QuadKind.KITE:
        if index not in (0, 2):
            raise ConstraintError("Drag corner B or D to change this angle of a kite.")
        foot = project_onto_line(quad.points[1], quad.points[0], quad.points[2])
        half_width = distance(quad.points[1], foot)
        if degrees >= 180 - MIN_ANGLE:
            raise ConstraintError("Drag the corner to make this angle reflex.")
        points = list(quad.points)
        outward = (points[index] - points[2 - index]).unit()
        points[index] = foot + outward * (half_width / math.tan(math.radians(degrees / 2)))
        return _checked(points)

    sign = quad.orientation()
    here = quad.points[index]
    previous, following = quad.points[index - 1], quad.points[(index + 1) % 4]
    if kind == QuadKind.TRAPEZIUM:
        if degrees >= 180 - MIN_ANGLE:
            raise ConstraintError("This angle must be less than 180°.")
        # Swing the leg at this corner, keeping the height; its far end slides along the
        # other parallel side. Legs are the sides 0 (AB) and 2 (CD).
        leg_is_next = index in (0, 2)
        mate = (index + 1) % 4 if leg_is_next else (index - 1) % 4
        base = previous if leg_is_next else following
        turn = -degrees * sign if leg_is_next else degrees * sign
        leg = (base - here).unit().rotated(turn)
        height = abs(cross((base - here).unit(), quad.points[mate] - here))
        reach = height / math.sin(math.radians(degrees))
        points = list(quad.points)
        points[mate] = here + leg * reach
        return _checked(points)

    # Irregular: swing the side to the previous corner, keeping its length.
    points = list(quad.points)
    arm = (following - here).unit().rotated(degrees * sign)
    points[index - 1] = here + arm * distance(here, previous)
    return _checked(points)
