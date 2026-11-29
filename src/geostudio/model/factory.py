"""New shapes with sensible default proportions."""

from geostudio.model.annotations import AngleStyle
from geostudio.model.constraints import apply_kind
from geostudio.model.geometry import Point
from geostudio.model.shapes import Triangle, TriangleKind

LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

# Vertices run anticlockwise: A, B, C with BC as the base where that makes sense.
_DEFAULT_POINTS: dict[TriangleKind, list[tuple[float, float]]] = {
    TriangleKind.SCALENE: [(18, 40), (0, 0), (60, 0)],
    TriangleKind.ISOSCELES: [(25, 48), (0, 0), (50, 0)],
    TriangleKind.EQUILATERAL: [(25, 43.30127018922193), (0, 0), (50, 0)],
    TriangleKind.RIGHT: [(0, 36), (0, 0), (52, 0)],
    TriangleKind.RIGHT_ISOSCELES: [(0, 42), (0, 0), (42, 0)],
    TriangleKind.ACUTE: [(24, 42), (0, 0), (56, 0)],
    TriangleKind.OBTUSE: [(-16, 28), (0, 0), (52, 0)],
}


def next_letters(used: set[str], count: int) -> list[str]:
    """The first `count` capital letters that are not in `used`."""
    free = [letter for letter in LETTERS if letter not in used]
    suffix = 1
    while len(free) < count:
        free += [f"{letter}{suffix}" for letter in LETTERS if f"{letter}{suffix}" not in used]
        suffix += 1
    return free[:count]


def new_triangle(
    shape_id: str, kind: TriangleKind = TriangleKind.SCALENE, labels: list[str] | None = None
) -> Triangle:
    """A labelled triangle of the given type."""
    points = [Point(float(x), float(y)) for x, y in _DEFAULT_POINTS[kind]]
    special = 1 if kind in (TriangleKind.RIGHT, TriangleKind.RIGHT_ISOSCELES) else 0
    triangle = Triangle(id=shape_id, points=points, kind=kind, special_vertex=special)
    triangle.points = apply_kind(triangle, kind, special)
    for mark, label in zip(triangle.vertices, labels or ["A", "B", "C"], strict=True):
        mark.label = label
    if kind in (TriangleKind.RIGHT, TriangleKind.RIGHT_ISOSCELES):
        triangle.angles[special].style = AngleStyle.RIGHT
    return triangle
