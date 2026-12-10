"""Equal-side marks and parallel arrows that go on more than one side at once.

When a shape's type makes sides parallel or equal (the opposite sides of a rectangle, the
two equal sides of an isosceles triangle, ...), marking one of them marks all of them, so the
diagram never shows an arrow or tick on just one side of a pair.
"""

from collections.abc import Callable
from typing import Any

from geostudio.model.document import Diagram
from geostudio.model.geometry import Point, distance, dot
from geostudio.model.shapes import (
    Polygon,
    QuadKind,
    Quadrilateral,
    RegularPolygon,
    Triangle,
    TriangleKind,
)

NEEDS_EQUAL = "Needs an equal side: attach the shape to a square or rectangle."
NEEDS_PARALLEL = "Needs a parallel side: attach the shape to a square or rectangle."

# Marks that are shared with the partner sides.
MIRRORED = ("ticks", "arrows", "reverse_arrows")


def parallel_partners(shape: Polygon, index: int) -> list[int]:
    """The other sides that the shape's type makes parallel to side `index`."""
    count = shape.count
    if isinstance(shape, Quadrilateral):
        if shape.kind in (
            QuadKind.SQUARE,
            QuadKind.RECTANGLE,
            QuadKind.PARALLELOGRAM,
            QuadKind.RHOMBUS,
        ):
            return [(index + 2) % 4]
        if shape.kind == QuadKind.TRAPEZIUM and index in (1, 3):
            return [4 - index]
        return []
    if isinstance(shape, RegularPolygon) and count % 2 == 0:
        return [(index + count // 2) % count]
    return []


def equal_partners(shape: Polygon, index: int) -> list[int]:
    """The other sides that the shape's type makes equal in length to side `index`."""
    count = shape.count
    everyone = [i for i in range(count) if i != index]
    if isinstance(shape, RegularPolygon):
        return everyone
    if isinstance(shape, Quadrilateral):
        if shape.kind in (QuadKind.SQUARE, QuadKind.RHOMBUS):
            return everyone
        if shape.kind in (QuadKind.RECTANGLE, QuadKind.PARALLELOGRAM):
            return [(index + 2) % 4]
        if shape.kind == QuadKind.KITE:
            return [{0: 3, 3: 0, 1: 2, 2: 1}[index]]
        return []
    if isinstance(shape, Triangle):
        if shape.kind == TriangleKind.EQUILATERAL:
            return everyone
        if shape.kind in (TriangleKind.ISOSCELES, TriangleKind.RIGHT_ISOSCELES):
            apex = shape.special_vertex % 3
            pair = [(apex - 1) % 3, apex]  # the two sides that meet at the apex
            return [i for i in pair if i != index] if index in pair else []
    return []


def set_side_mark(shape: Polygon, index: int, name: str, value: Any) -> None:
    """Set a mark of side `index`, and of its partner sides where the type calls for it.

    Arrows on a partner are pointed the same way across
    the shape, which for opposite sides means the opposite way round the outline.
    """
    setattr(shape.sides[index], name, value)
    if name == "ticks":
        partners = equal_partners(shape, index)
    elif name in ("arrows", "reverse_arrows"):
        partners = parallel_partners(shape, index)
    else:
        return
    for other in partners:
        setattr(shape.sides[other], name, value)
        if name in ("arrows", "reverse_arrows"):
            shape.sides[other].reverse_arrows = shape.sides[index].reverse_arrows != _opposed(
                shape, index, other
            )


def _opposed(shape: Polygon, one: int, other: int) -> bool:
    """Whether two sides run in opposite directions round the outline."""
    a, b = shape.side_ends(one)
    c, d = shape.side_ends(other)
    return dot(b - a, d - c) < 0


# Whole-diagram groups --------------------------------------------------------------------

Node = tuple[str, int]  # (shape id, side index)
SAME_SEGMENT = 0.5  # mm: sides this close at both ends are the same segment


def _ends(diagram: Diagram, node: Node) -> tuple[Point, Point]:
    shape = diagram.shape(node[0])
    assert isinstance(shape, Polygon)
    return shape.side_ends(node[1])


def _same_segment(a: tuple[Point, Point], b: tuple[Point, Point]) -> bool:
    forward = distance(a[0], b[0]) <= SAME_SEGMENT and distance(a[1], b[1]) <= SAME_SEGMENT
    backward = distance(a[0], b[1]) <= SAME_SEGMENT and distance(a[1], b[0]) <= SAME_SEGMENT
    return forward or backward


def _group(
    diagram: Diagram,
    shape_id: str,
    side: int,
    partners: Callable[[Polygon, int], list[int]],
) -> list[Node]:
    """Sides tied to (shape_id, side) by `partners` inside a shape and by shared segments.

    Empty when the sides found are all one segment, because then nothing is being compared.
    """
    polygons = [s for s in diagram.shapes if isinstance(s, Polygon)]
    start: Node = (shape_id, side)
    found, queue = [start], [start]
    while queue:
        shape_id_here, i = queue.pop()
        shape = diagram.shape(shape_id_here)
        assert isinstance(shape, Polygon)
        near: list[Node] = [(shape_id_here, j) for j in partners(shape, i)]
        here = shape.side_ends(i)
        for other in polygons:
            if other.id != shape_id_here:
                near += [
                    (other.id, j)
                    for j in range(other.count)
                    if _same_segment(here, other.side_ends(j))
                ]
        for node in near:
            if node not in found:
                found.append(node)
                queue.append(node)
    segments: list[tuple[Point, Point]] = []
    for node in found:
        ends = _ends(diagram, node)
        if not any(_same_segment(ends, known) for known in segments):
            segments.append(ends)
    return found if len(segments) >= 2 else []


def parallel_group(diagram: Diagram, shape_id: str, side: int) -> list[Node]:
    """Every side that must carry the same parallel arrows as this one, or [] if none can."""
    return _group(diagram, shape_id, side, parallel_partners)


def equal_group(diagram: Diagram, shape_id: str, side: int) -> list[Node]:
    """Every side that must carry the same equal-side marks as this one, or [] if none can."""
    return _group(diagram, shape_id, side, equal_partners)


def group_for(diagram: Diagram, shape_id: str, side: int, name: str) -> list[Node]:
    """The group that mark `name` ("ticks", "arrows" or "reverse_arrows") applies to."""
    if name == "ticks":
        return equal_group(diagram, shape_id, side)
    return parallel_group(diagram, shape_id, side)


def set_group_mark(diagram: Diagram, shape_id: str, side: int, name: str, value: Any) -> None:
    """Set a mark on a side and on every side tied to it, in one go.

    Raises ValueError, with a message for the user, when no side matches this one.
    """
    group = group_for(diagram, shape_id, side, name)
    if not group and value in (0, False):
        # Taking marks off is always allowed, for example from an old file.
        target = diagram.shape(shape_id)
        assert isinstance(target, Polygon)
        setattr(target.sides[side], name, value)
        return
    if not group:
        raise ValueError(NEEDS_EQUAL if name == "ticks" else NEEDS_PARALLEL)
    origin = diagram.shape(shape_id)
    assert isinstance(origin, Polygon)
    setattr(origin.sides[side], name, value)
    if name == "ticks":
        for other_id, i in group:
            other = diagram.shape(other_id)
            assert isinstance(other, Polygon)
            other.sides[i].ticks = value
        return
    a, b = origin.side_ends(side)
    for other_id, i in group:
        other = diagram.shape(other_id)
        assert isinstance(other, Polygon)
        c, d = other.side_ends(i)
        other.sides[i].arrows = origin.sides[side].arrows
        other.sides[i].reverse_arrows = origin.sides[side].reverse_arrows != (dot(b - a, d - c) < 0)
