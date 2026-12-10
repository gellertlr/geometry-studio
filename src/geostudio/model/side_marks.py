"""Equal-side marks and parallel arrows that go on more than one side at once.

When a shape's type makes sides parallel or equal (the opposite sides of a rectangle, the
two equal sides of an isosceles triangle, ...), marking one of them marks all of them, so the
diagram never shows an arrow or tick on just one side of a pair.

Where marks are valid, shape by shape (a mark is refused where nothing could be equal or
parallel to what it marks):

* Polygons: see `parallel_partners` and `equal_partners`.
* Single lines, segments and rays: never, unless the line lies exactly on a side of another
  shape (see below).
* Rays of an angle: never.
* Parallel lines with a transversal: equal ticks and parallel arrows on the parallel lines
  (they are parallel and, as drawn, the same length); never on the transversal.
* Circles: equal ticks on a radius, a diameter (its two halves are radii) or a sector (its two
  bounding radii). All of those in one circle are equal, so a lone radius needs a second radius,
  a diameter or a sector to be equal to. Chords, segments, arcs and tangents never have equal
  or parallel partners. Circles carry no parallel arrows.

On top of that, two sides of different shapes that coincide (same ends, either direction) are
one segment and inherit each other's relations, so a triangle sitting on a square's side may be
marked together with the square's sides. A group is only valid with at least two distinct
segments, so that something is actually being compared.
"""

from typing import Any

from geostudio.model.annotations import SideMark
from geostudio.model.document import Diagram
from geostudio.model.geometry import Point, distance, dot
from geostudio.model.shapes import (
    AngleSetup,
    Circle,
    ElementKind,
    LineShape,
    ParallelSet,
    Polygon,
    QuadKind,
    Quadrilateral,
    RegularPolygon,
    Shape,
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

Node = tuple[str, int]
# (shape id, index). The index is a polygon's side, a ray of an angle, a line of a parallel
# set (the last is the transversal), a circle's element, or 0 for a single line.
SAME_SEGMENT = 0.5  # mm: sides this close at both ends are the same segment
RADII_KINDS = {
    ElementKind.RADIUS: 1,
    ElementKind.DIAMETER: 2,  # two halves, each a radius
    ElementKind.SECTOR: 2,  # two bounding radii
}

Ends = tuple[Point, Point]


def mark_of(shape: Shape, index: int) -> SideMark | None:
    """The marks of part `index` of a shape, or None if that part cannot carry marks."""
    if isinstance(shape, Polygon):
        return shape.sides[index]
    if isinstance(shape, LineShape):
        return shape.mark
    if isinstance(shape, AngleSetup):
        return shape.rays[index].mark
    if isinstance(shape, ParallelSet):
        return shape.lines[index]
    if isinstance(shape, Circle):
        return shape.elements[index].mark
    return None


def _ends(shape: Shape, index: int) -> Ends | None:
    """Where the part lies, for the parts that are a straight segment on their own."""
    if isinstance(shape, Polygon):
        return shape.side_ends(index)
    if isinstance(shape, LineShape):
        return shape.start, shape.end
    if isinstance(shape, ParallelSet):
        return shape.line_ends(index)
    return None


def _weight(shape: Shape, index: int) -> int:
    """How many radii a circle element stands for (0 for anything else)."""
    if isinstance(shape, Circle):
        return RADII_KINDS.get(shape.elements[index].kind, 0)
    return 0


def _within(shape: Shape, index: int, name: str) -> list[int]:
    """Parts of the same shape that its type ties to part `index` for this kind of mark."""
    ticks = name == "ticks"
    if isinstance(shape, Polygon):
        return equal_partners(shape, index) if ticks else parallel_partners(shape, index)
    if isinstance(shape, ParallelSet) and index < shape.count:
        return [i for i in range(shape.count) if i != index]
    if isinstance(shape, Circle) and ticks and _weight(shape, index):
        return [i for i in range(len(shape.elements)) if i != index and _weight(shape, i)]
    return []


def _same_segment(a: Ends, b: Ends) -> bool:
    forward = distance(a[0], b[0]) <= SAME_SEGMENT and distance(a[1], b[1]) <= SAME_SEGMENT
    backward = distance(a[0], b[1]) <= SAME_SEGMENT and distance(a[1], b[0]) <= SAME_SEGMENT
    return forward or backward


def _parts(shape: Shape) -> int:
    if isinstance(shape, Polygon):
        return shape.count
    if isinstance(shape, AngleSetup):
        return len(shape.rays)
    if isinstance(shape, ParallelSet):
        return len(shape.lines)
    if isinstance(shape, Circle):
        return len(shape.elements)
    return 1 if isinstance(shape, LineShape) else 0


def group_for(diagram: Diagram, shape_id: str, index: int, name: str) -> list[Node]:
    """Every part that must carry the same `name` mark ("ticks", "arrows" or
    "reverse_arrows") as part `index` of the shape, or [] when nothing can match it.
    """
    start: Node = (shape_id, index)
    found, queue = [start], [start]
    while queue:
        here_id, i = queue.pop()
        here = diagram.shape(here_id)
        near: list[Node] = [(here_id, j) for j in _within(here, i, name)]
        mine = _ends(here, i)
        if mine is not None:
            for other in diagram.shapes:
                if other.id == here_id:
                    continue
                for j in range(_parts(other)):
                    theirs = _ends(other, j)
                    if theirs is not None and _same_segment(mine, theirs):
                        near.append((other.id, j))
        for node in near:
            if node not in found:
                found.append(node)
                queue.append(node)
    segments: list[Ends] = []
    distinct = 0
    for node_id, i in found:
        shape = diagram.shape(node_id)
        ends = _ends(shape, i)
        if ends is None:
            distinct += _weight(shape, i) if name == "ticks" else 0
        elif not any(_same_segment(ends, known) for known in segments):
            segments.append(ends)
    return found if distinct + len(segments) >= 2 else []


def parallel_group(diagram: Diagram, shape_id: str, side: int) -> list[Node]:
    """Every part that must carry the same parallel arrows as this one, or [] if none can."""
    return group_for(diagram, shape_id, side, "arrows")


def equal_group(diagram: Diagram, shape_id: str, side: int) -> list[Node]:
    """Every part that must carry the same equal-side marks as this one, or [] if none can."""
    return group_for(diagram, shape_id, side, "ticks")


def set_group_mark(diagram: Diagram, shape_id: str, index: int, name: str, value: Any) -> None:
    """Set a mark on a part and on every part tied to it, in one go.

    Arrows on the others are pointed the same way as the first. Raises ValueError, with a
    message for the user, when no part matches this one. Taking marks off always works.
    """
    group = group_for(diagram, shape_id, index, name)
    origin_shape = diagram.shape(shape_id)
    origin = mark_of(origin_shape, index)
    assert origin is not None
    if not group and value in (0, False):
        setattr(origin, name, value)
        return
    if not group:
        raise ValueError(NEEDS_EQUAL if name == "ticks" else NEEDS_PARALLEL)
    setattr(origin, name, value)
    mine = _ends(origin_shape, index)
    for other_id, i in group:
        other_shape = diagram.shape(other_id)
        other = mark_of(other_shape, i)
        assert other is not None
        if name == "ticks":
            other.ticks = value
            continue
        other.arrows = origin.arrows
        theirs = _ends(other_shape, i)
        opposed = (
            mine is not None
            and theirs is not None
            and (dot(mine[1] - mine[0], theirs[1] - theirs[0]) < 0)
        )
        other.reverse_arrows = origin.reverse_arrows != opposed
