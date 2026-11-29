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
    radius = first_radius + gap * 0.6 + box_reach(shape, bisector) * 0.8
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
