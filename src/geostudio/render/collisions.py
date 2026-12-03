"""Nudges automatically placed labels clear of lines and of each other.

Each candidate position is scored by what it would overlap; the cheapest wins. A label that
already sits clear is left exactly where the basic placement put it, and a label the user has
dragged is never touched.
"""

from dataclasses import replace

from geostudio.model.geometry import Point, point_in_polygon, segments_cross
from geostudio.render.primitives import Arc, Dot, Path, Primitive, Ring, Text

Segment = tuple[Point, Point]

CLEARANCE = 0.25  # mm of air wanted between a label's box and a line
STEP = 0.9  # mm between candidate positions
LINE_PENALTY = 10.0
LABEL_PENALTY = 20.0
SIDEWAYS = (0, 1, -1, 2, -2)
OUTWARDS = (0, 1, 2, 3, 4)


def avoid_collisions(items: list[Primitive], line_width: float) -> list[Primitive]:
    """The same primitives with crowded automatic labels moved to the best free spot."""
    obstacles = [seg for item in items for seg in _segments(item)]
    placed: list[Text] = [i for i in items if isinstance(i, Text) and i.away is None]
    result: list[Primitive] = []
    for item in items:
        if isinstance(item, Text) and item.away is not None:
            item = _best(item, obstacles, placed)
            placed.append(item)
        result.append(item)
    return result


def _best(label: Text, obstacles: list[Segment], others: list[Text]) -> Text:
    assert label.away is not None
    if _penalty(label, obstacles, others) == 0:
        return label
    out = label.away.unit()
    side = Point(-out.y, out.x)
    best, best_cost = label, float("inf")
    for far in OUTWARDS:
        for across in SIDEWAYS:
            moved = replace(
                label, centre=label.centre + out * (far * STEP) + side * (across * STEP)
            )
            cost = _penalty(moved, obstacles, others) + 0.4 * far + 0.6 * abs(across)
            if cost < best_cost:
                best, best_cost = moved, cost
    return best


def _penalty(label: Text, obstacles: list[Segment], others: list[Text]) -> float:
    box = _grown(label.corners(), CLEARANCE)
    cost = sum(LINE_PENALTY for a, b in obstacles if _hits(box, a, b))
    for other in others:
        if other is not label and _overlap(box, _grown(other.corners(), 0.1)):
            cost += LABEL_PENALTY
    return cost


def _grown(corners: list[Point], by: float) -> list[Point]:
    middle = Point(sum(c.x for c in corners) / 4, sum(c.y for c in corners) / 4)
    return [c + (c - middle).unit() * by for c in corners]


def _hits(box: list[Point], a: Point, b: Point) -> bool:
    if point_in_polygon(a, box) or point_in_polygon(b, box):
        return True
    return any(segments_cross(a, b, p, q) for p, q in zip(box, [*box[1:], box[0]], strict=True))


def _overlap(first: list[Point], second: list[Point]) -> bool:
    if any(point_in_polygon(c, second) for c in first) or any(
        point_in_polygon(c, first) for c in second
    ):
        return True
    edges_a = list(zip(first, [*first[1:], first[0]], strict=True))
    edges_b = list(zip(second, [*second[1:], second[0]], strict=True))
    return any(segments_cross(a, b, c, d) for a, b in edges_a for c, d in edges_b)


def _segments(item: Primitive) -> list[Segment]:
    """Straight pieces approximating whatever is drawn, as obstacles."""
    if isinstance(item, Path):
        if not item.stroke:
            return []
        points = list(item.points)
        if item.closed:
            points.append(points[0])
        return list(zip(points, points[1:], strict=False))
    if isinstance(item, Arc):
        steps = max(4, int(abs(item.sweep) / 15))
        points = [item.point_at(item.start + item.sweep * k / steps) for k in range(steps + 1)]
        return list(zip(points, points[1:], strict=False))
    if isinstance(item, Ring):
        points = [item.centre + Point(1, 0).rotated(a * 15) * item.radius for a in range(25)]
        return list(zip(points, points[1:], strict=False))
    if isinstance(item, Dot):
        return []
    return []
