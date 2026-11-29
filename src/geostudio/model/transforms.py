"""Moving, rotating and flipping whole shapes."""

from geostudio.model.geometry import Point, centroid
from geostudio.model.shapes import Triangle


def translate(triangle: Triangle, delta: Point) -> None:
    """Move the shape by `delta`."""
    triangle.points = [p + delta for p in triangle.points]


def rotate(triangle: Triangle, degrees: float) -> None:
    """Rotate anticlockwise about the centroid."""
    centre = centroid(triangle.points)
    triangle.points = [p.rotated(degrees, centre) for p in triangle.points]
    _reset_offsets(triangle)


def flip(triangle: Triangle, horizontal: bool = True) -> None:
    """Mirror left-right, or top-bottom when `horizontal` is False."""
    centre = centroid(triangle.points)
    if horizontal:
        triangle.points = [Point(2 * centre.x - p.x, p.y) for p in triangle.points]
    else:
        triangle.points = [Point(p.x, 2 * centre.y - p.y) for p in triangle.points]
    _reset_offsets(triangle)


def _reset_offsets(triangle: Triangle) -> None:
    """Manual label nudges no longer make sense once the shape has turned."""
    zero = Point(0.0, 0.0)
    for vertex in triangle.vertices:
        vertex.offset = zero
    for angle in triangle.angles:
        angle.offset = zero
    for side in triangle.sides:
        side.offset = zero
