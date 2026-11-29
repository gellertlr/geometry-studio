"""Editing rules that keep each triangle type valid.

Every function returns a new list of points and leaves the triangle itself unchanged.
Edits that would flatten the triangle are refused.
"""

import math

from geostudio.model.geometry import (
    Point,
    cross,
    distance,
    dot,
    midpoint,
    reflect,
    signed_area,
)
from geostudio.model.shapes import Triangle, TriangleKind

MIN_SIDE = 2.0  # mm
MIN_ANGLE = 1.0  # degrees
ANGLE_TOLERANCE = 0.05  # degrees


class ConstraintError(ValueError):
    """Raised when typed values cannot make a triangle of the current type."""


def _is_usable(points: list[Point]) -> bool:
    sides = [distance(points[i], points[(i + 1) % 3]) for i in range(3)]
    if min(sides) < MIN_SIDE:
        return False
    return 2 * abs(signed_area(points)) > max(sides) * 0.5  # height of at least 0.5 mm


def _third_equilateral(points: list[Point], first: int, sign: int) -> Point:
    """Vertex `first + 2` of an equilateral triangle with the given orientation."""
    a, b = points[first], points[(first + 1) % 3]
    return a + (b - a).rotated(60.0 * sign)


def move_vertex(triangle: Triangle, index: int, target: Point) -> list[Point]:
    """Points after dragging vertex `index` towards `target`."""
    points = list(triangle.points)
    sign = triangle.orientation()
    kind = triangle.kind
    special = triangle.special_vertex
    nxt, prv = (index + 1) % 3, (index + 2) % 3

    if kind == TriangleKind.EQUILATERAL:
        points[index] = target
        points[prv] = _third_equilateral(points, index, sign)
    elif kind == TriangleKind.ISOSCELES:
        points = _move_isosceles(triangle, index, target)
    elif kind == TriangleKind.RIGHT:
        if index == special:
            # Thales: the right angle stays on the circle with the hypotenuse as diameter.
            a, b = points[nxt], points[prv]
            centre = midpoint(a, b)
            arm = (target - centre).unit()
            if arm.length > 0:
                points[index] = centre + arm * (distance(a, b) / 2)
        else:
            other = 3 - index - special
            corner = points[special]
            keep = distance(corner, points[other])
            points[index] = target
            old_turn = cross(triangle.points[index] - corner, triangle.points[other] - corner)
            side = 1.0 if old_turn >= 0 else -1.0
            points[other] = corner + (target - corner).unit().perpendicular() * (keep * side)
    elif kind == TriangleKind.RIGHT_ISOSCELES:
        # Keep one vertex still and rebuild the third from the other two.
        anchor = (special + 1) % 3 if index == special else special
        third = 3 - index - anchor
        points[index] = target
        corner = points[special]
        # `third` is never the right-angle vertex. Turn the known leg through 90 degrees,
        # the way the triangle's orientation requires.
        corner = points[special]
        known = index if index != special else anchor
        turn = 90.0 * sign if known == (special + 1) % 3 else -90.0 * sign
        points[third] = corner + (points[known] - corner).rotated(turn)
    else:
        points[index] = target

    return points if _is_usable(points) else list(triangle.points)


def _move_isosceles(triangle: Triangle, index: int, target: Point) -> list[Point]:
    points = list(triangle.points)
    apex = triangle.special_vertex
    if index == apex:
        # The apex slides along the perpendicular bisector of the base.
        b, c = points[(apex + 1) % 3], points[(apex + 2) % 3]
        middle = midpoint(b, c)
        normal = (c - b).unit().perpendicular()
        points[apex] = middle + normal * dot(target - middle, normal)
    else:
        # A base vertex follows freely; the other mirrors it in the axis of symmetry.
        other = 3 - index - apex
        top = points[apex]
        axis = midpoint(points[(apex + 1) % 3], points[(apex + 2) % 3]) - top
        points[index] = target
        points[other] = reflect(target, top, top + axis)
    return points


def build_from_sides(triangle: Triangle, lengths: list[float]) -> list[Point]:
    """Points with the given side lengths, keeping vertex 0, side 0's direction and orientation."""
    a, b, c = lengths  # sides 0-1, 1-2, 2-0
    if min(lengths) < MIN_SIDE:
        raise ConstraintError(f"Every side must be at least {MIN_SIDE:g} mm.")
    if 2 * max(lengths) >= sum(lengths) - 1e-6:
        raise ConstraintError("The two shorter sides must add up to more than the longest side.")
    origin = triangle.points[0]
    along = (triangle.points[1] - origin).unit()
    if along.length == 0:
        along = Point(1.0, 0.0)
    x = (a * a + c * c - b * b) / (2 * a)
    y = math.sqrt(max(c * c - x * x, 0.0)) * triangle.orientation()
    points = [origin, origin + along * a, origin + along * x + along.perpendicular() * y]
    if not _is_usable(points):
        raise ConstraintError("Those lengths give a triangle that is too flat to draw.")
    return points


def set_side_length(triangle: Triangle, index: int, length: float) -> list[Point]:
    """Points after typing a new length for side `index`."""
    lengths = triangle.side_lengths()
    kind = triangle.kind
    special = triangle.special_vertex
    opposite_special = (special + 1) % 3
    legs = [special, (special + 2) % 3]

    if kind == TriangleKind.EQUILATERAL:
        lengths = [length] * 3
    elif kind == TriangleKind.RIGHT_ISOSCELES:
        leg = length / math.sqrt(2) if index == opposite_special else length
        lengths = [leg] * 3
        lengths[opposite_special] = leg * math.sqrt(2)
    elif kind == TriangleKind.ISOSCELES:
        lengths[index] = length
        if index in legs:
            for leg_index in legs:
                lengths[leg_index] = length
    elif kind == TriangleKind.RIGHT:
        lengths[index] = length
        if index == opposite_special:
            # New hypotenuse: keep the first leg.
            kept = lengths[legs[0]]
            if length <= kept:
                raise ConstraintError("The hypotenuse must be longer than the other sides.")
            lengths[legs[1]] = math.sqrt(length**2 - kept**2)
        else:
            lengths[opposite_special] = math.hypot(lengths[legs[0]], lengths[legs[1]])
    else:
        lengths[index] = length

    return build_from_sides(triangle, lengths)


def set_angle(triangle: Triangle, index: int, degrees: float) -> list[Point]:
    """Points after typing a new size for the angle at vertex `index`."""
    kind = triangle.kind
    special = triangle.special_vertex
    if not MIN_ANGLE <= degrees <= 180 - 2 * MIN_ANGLE:
        raise ConstraintError(f"An angle of a triangle must be between {MIN_ANGLE:g}° and 178°.")
    if kind == TriangleKind.EQUILATERAL:
        raise ConstraintError("Every angle of an equilateral triangle is 60°.")
    if kind == TriangleKind.RIGHT_ISOSCELES:
        raise ConstraintError("The angles of a right-angled isosceles triangle are fixed.")
    if kind == TriangleKind.RIGHT and index == special:
        raise ConstraintError("This is the right angle. Change the triangle type to edit it.")

    angles = triangle.angle_values()
    if kind == TriangleKind.ISOSCELES:
        base = [i for i in range(3) if i != special]
        if index == special:
            apex_angle, base_angle = degrees, (180 - degrees) / 2
        else:
            apex_angle, base_angle = 180 - 2 * degrees, degrees
        angles[special] = apex_angle
        for i in base:
            angles[i] = base_angle
    elif kind == TriangleKind.RIGHT:
        angles[index] = degrees
        angles[3 - index - special] = 90 - degrees
    else:
        # Keep the next vertex's angle; the remaining one takes up the difference.
        angles[index] = degrees
        angles[(index + 2) % 3] = 180 - degrees - angles[(index + 1) % 3]

    if min(angles) < MIN_ANGLE - 1e-9:
        raise ConstraintError("The angles of a triangle must add up to 180°.")

    # Law of sines, keeping one side's length: the hypotenuse if right-angled,
    # a leg if isosceles, otherwise the side that touches both edited angles.
    if kind == TriangleKind.RIGHT:
        kept = (special + 1) % 3
    elif kind == TriangleKind.ISOSCELES:
        kept = special
    else:
        kept = index
    # Side i is opposite vertex i + 2.
    ratio = triangle.side_length(kept) / math.sin(math.radians(angles[(kept + 2) % 3]))
    lengths = [ratio * math.sin(math.radians(angles[(i + 2) % 3])) for i in range(3)]
    return build_from_sides(triangle, lengths)


def apply_kind(triangle: Triangle, kind: TriangleKind, special_vertex: int) -> list[Point]:
    """Points adjusted as little as is reasonable so they satisfy a newly chosen type."""
    points = list(triangle.points)
    sign = triangle.orientation()
    apex = special_vertex
    first, second = (apex + 1) % 3, (apex + 2) % 3

    if kind == TriangleKind.EQUILATERAL:
        points[2] = _third_equilateral(points, 0, sign)
    elif kind == TriangleKind.ISOSCELES:
        b, c = points[first], points[second]
        middle = midpoint(b, c)
        normal = (c - b).unit().perpendicular()
        height = dot(points[apex] - middle, normal)
        points[apex] = middle + normal * height
    elif kind in (TriangleKind.RIGHT, TriangleKind.RIGHT_ISOSCELES):
        corner = points[apex]
        leg = distance(corner, points[first])
        other = leg if kind == TriangleKind.RIGHT_ISOSCELES else distance(corner, points[second])
        arm = (points[first] - corner).unit()
        points[second] = corner + arm.rotated(90.0 * sign) * other
    elif kind == TriangleKind.ACUTE and max(triangle.angle_values()) >= 90 - ANGLE_TOLERANCE:
        base = distance(points[0], points[1])
        along = points[1] - points[0]
        points[2] = points[0] + along.rotated(65.0 * sign).unit() * (base * 0.95)
    elif kind == TriangleKind.OBTUSE and max(triangle.angle_values()) <= 90 + ANGLE_TOLERANCE:
        along = points[1] - points[0]
        points[2] = points[0] + along.rotated(115.0 * sign) * 0.6

    return points


def type_warning(triangle: Triangle) -> str | None:
    """Warning text if an acute or obtuse triangle no longer is one."""
    largest = max(triangle.angle_values())
    if triangle.kind == TriangleKind.ACUTE and largest >= 90 - ANGLE_TOLERANCE:
        return "This triangle is no longer acute."
    if triangle.kind == TriangleKind.OBTUSE and largest <= 90 + ANGLE_TOLERANCE:
        return "This triangle is no longer obtuse."
    return None
