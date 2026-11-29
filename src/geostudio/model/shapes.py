"""Shapes. Side `i` of a polygon runs from vertex `i` to vertex `i + 1`."""

from dataclasses import dataclass, field
from enum import StrEnum

from geostudio.model.annotations import (
    AngleMark,
    Construction,
    ExteriorAngle,
    SideMark,
    VertexMark,
)
from geostudio.model.geometry import Point, angle_between, distance, signed_area


class TriangleKind(StrEnum):
    """Triangle type. All but `SCALENE`, `ACUTE` and `OBTUSE` constrain editing."""

    SCALENE = "scalene"
    ISOSCELES = "isosceles"
    EQUILATERAL = "equilateral"
    RIGHT = "right"
    RIGHT_ISOSCELES = "right_isosceles"
    ACUTE = "acute"
    OBTUSE = "obtuse"


@dataclass
class Triangle:
    """A triangle with its markings."""

    id: str
    points: list[Point]
    kind: TriangleKind = TriangleKind.SCALENE
    # The apex of an isosceles triangle, or the right-angle vertex of a right-angled one.
    special_vertex: int = 0
    vertices: list[VertexMark] = field(default_factory=lambda: [VertexMark() for _ in range(3)])
    angles: list[AngleMark] = field(default_factory=lambda: [AngleMark() for _ in range(3)])
    sides: list[SideMark] = field(default_factory=lambda: [SideMark() for _ in range(3)])
    constructions: list[Construction] = field(default_factory=list)
    exterior_angles: list[ExteriorAngle] = field(default_factory=list)

    def side_length(self, index: int) -> float:
        """Length in mm of side `index`."""
        return distance(self.points[index], self.points[(index + 1) % 3])

    def side_lengths(self) -> list[float]:
        """Lengths of the three sides."""
        return [self.side_length(i) for i in range(3)]

    def angle(self, index: int) -> float:
        """Interior angle in degrees at vertex `index`."""
        here = self.points[index]
        return angle_between(self.points[(index + 1) % 3] - here, self.points[index - 1] - here)

    def angle_values(self) -> list[float]:
        """The three interior angles."""
        return [self.angle(i) for i in range(3)]

    def orientation(self) -> int:
        """1 when the vertices run anticlockwise, -1 when clockwise."""
        return 1 if signed_area(self.points) >= 0 else -1
