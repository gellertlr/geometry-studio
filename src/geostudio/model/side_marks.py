"""Equal-side marks and parallel arrows that go on more than one side at once.

When a shape's type makes sides parallel or equal (the opposite sides of a rectangle, the
two equal sides of an isosceles triangle, ...), marking one of them marks all of them, so the
diagram never shows an arrow or tick on just one side of a pair.
"""

from typing import Any

from geostudio.model.geometry import dot
from geostudio.model.shapes import (
    Polygon,
    QuadKind,
    Quadrilateral,
    RegularPolygon,
    Triangle,
    TriangleKind,
)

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
