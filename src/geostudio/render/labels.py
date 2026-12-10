"""Where labels go. This is the basic placement; collision scoring comes with composition."""

from geostudio.model.geometry import (
    Point,
    cross,
    direction,
    distance_to_segment,
    point_in_polygon,
)
from geostudio.render.text import TextShape


def box_reach(shape: TextShape, away: Point, angle: float = 0.0) -> float:
    """Distance from the centre of a label's box to its edge, measured along `away`."""
    half_width = (shape.right - shape.left) / 2
    half_height = (shape.top - shape.bottom) / 2
    local = away.unit().rotated(-angle)
    return abs(local.x) * half_width + abs(local.y) * half_height


def beside(anchor: Point, away: Point, shape: TextShape, gap: float, angle: float = 0.0) -> Point:
    """Centre for a label that clears `anchor` by `gap` in the direction `away`."""
    return anchor + away.unit() * (gap + box_reach(shape, away, angle))


def place_in_angle(
    vertex: Point,
    start: float,
    sweep: float,
    shape: TextShape,
    first_radius: float,
    polygon: list[Point],
    gap: float,
) -> Point | None:
    """Centre for a label inside the angle, or None if there is no room.

    The label is slid outwards along the bisector until it clears both arms of the angle,
    and must then still be inside the polygon.
    """
    bisector = direction(start + sweep / 2)
    arm_a, arm_b = direction(start), direction(start + sweep)
    half_w = (shape.right - shape.left) / 2
    half_h = (shape.top - shape.bottom) / 2
    radius = first_radius + gap * 0.6 + box_reach(shape, bisector)
    # Further out than this the label no longer reads as belonging to the angle.
    limit = radius + 1.5 * first_radius
    edges = list(zip(polygon, [*polygon[1:], polygon[0]], strict=True)) if polygon else []

    while radius <= limit:
        centre = vertex + bisector * radius
        corners = [centre + Point(dx, dy) for dx in (-half_w, half_w) for dy in (-half_h, half_h)]
        within_arms = sweep >= 180 or all(
            cross(arm_a, c - vertex) > 0.45 and cross(c - vertex, arm_b) > 0.45 for c in corners
        )
        if within_arms:
            if polygon and not all(
                point_in_polygon(c, polygon)
                and min(distance_to_segment(c, a, b) for a, b in edges) > 0.3
                for c in corners
            ):
                return None
            return centre
        radius += 0.4
    return None


def place_outside_angle(
    vertex: Point,
    start: float,
    sweep: float,
    shape: TextShape,
    outer_radius: float,
    gap: float,
    polygon: list[Point] | None = None,
) -> Point:
    """Centre for an angle's label just outside its arc, on the bisector, with no leader line.

    A narrow angle may need the label a little further out so that it does not sit on its own
    arms: it is slid outwards until it clears them, but not far enough to lose its angle.
    """
    bisector = direction(start + sweep / 2)
    arm_a, arm_b = direction(start), direction(start + sweep)
    half_w = (shape.right - shape.left) / 2
    half_h = (shape.top - shape.bottom) / 2
    radius = outer_radius + gap + box_reach(shape, bisector)
    limit = radius + 1.5 * outer_radius  # further out, it no longer reads as the angle's
    while sweep < 180 and radius < limit:
        centre = vertex + bisector * radius
        corners = [centre + Point(dx, dy) for dx in (-half_w, half_w) for dy in (-half_h, half_h)]
        if all(cross(arm_a, c - vertex) > 0.3 and cross(c - vertex, arm_b) > 0.3 for c in corners):
            return centre
        radius += 0.4
    centre = vertex + bisector * (outer_radius + gap + box_reach(shape, bisector))
    if sweep >= 180:
        return centre
    # A sliver of an angle has no room for its value between the arms, so the value goes just
    # clear of the sliver, on whichever side is outside the figure (the upper side if unknown).
    side = bisector.perpendicular()
    shift = box_reach(shape, side) + gap
    first, second = centre + side * shift, centre - side * shift
    if polygon:
        outside = [p for p in (first, second) if not point_in_polygon(p, polygon)]
        if outside:
            return max(outside, key=lambda p: p.y)
    return first if first.y >= second.y else second
