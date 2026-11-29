"""A diagram and its JSON form."""

from dataclasses import asdict, dataclass, field
from typing import Any

from geostudio.model.annotations import (
    AngleMark,
    AngleStyle,
    Construction,
    ConstructionKind,
    ExteriorAngle,
    LineStyle,
    Note,
    SideMark,
    VertexMark,
)
from geostudio.model.formatting import DEFAULT_SEPARATOR
from geostudio.model.geometry import Point
from geostudio.model.shapes import Triangle, TriangleKind

SCHEMA_VERSION = 1


@dataclass
class Diagram:
    """Everything on one canvas."""

    shapes: list[Triangle] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    decimal_separator: str = DEFAULT_SEPARATOR

    def shape(self, shape_id: str) -> Triangle:
        """The shape with this id."""
        for shape in self.shapes:
            if shape.id == shape_id:
                return shape
        raise KeyError(shape_id)

    def new_id(self) -> str:
        """An id no shape is using."""
        used = {shape.id for shape in self.shapes}
        number = 1
        while f"shape{number}" in used:
            number += 1
        return f"shape{number}"

    def used_labels(self) -> set[str]:
        """Vertex letters already on the canvas."""
        return {mark.label for shape in self.shapes for mark in shape.vertices if mark.label}


def to_dict(diagram: Diagram) -> dict[str, Any]:
    """A JSON-ready dictionary."""
    return {
        "schema": SCHEMA_VERSION,
        "decimal_separator": diagram.decimal_separator,
        "shapes": [{"type": "triangle", **asdict(shape)} for shape in diagram.shapes],
        "notes": [asdict(note) for note in diagram.notes],
    }


def from_dict(data: dict[str, Any]) -> Diagram:
    """Rebuild a diagram written by `to_dict`."""
    schema = data.get("schema")
    if schema != SCHEMA_VERSION:
        raise ValueError(f"Unsupported file version: {schema!r}")
    shapes = []
    for item in data["shapes"]:
        if item["type"] != "triangle":
            raise ValueError(f"Unknown shape type: {item['type']!r}")
        shapes.append(_triangle(item))
    notes = [
        Note(n["text"], None if n["position"] is None else _point(n["position"]))
        for n in data["notes"]
    ]
    return Diagram(shapes, notes, data["decimal_separator"])


def _point(data: dict[str, float]) -> Point:
    return Point(data["x"], data["y"])


def _angle_mark(data: dict[str, Any]) -> AngleMark:
    return AngleMark(
        **{**data, "style": AngleStyle(data["style"]), "offset": _point(data["offset"])}
    )


def _triangle(data: dict[str, Any]) -> Triangle:
    return Triangle(
        id=data["id"],
        points=[_point(p) for p in data["points"]],
        kind=TriangleKind(data["kind"]),
        special_vertex=data["special_vertex"],
        vertices=[VertexMark(**{**m, "offset": _point(m["offset"])}) for m in data["vertices"]],
        angles=[_angle_mark(m) for m in data["angles"]],
        sides=[
            SideMark(
                **{**m, "line_style": LineStyle(m["line_style"]), "offset": _point(m["offset"])}
            )
            for m in data["sides"]
        ],
        constructions=[
            Construction(**{**c, "kind": ConstructionKind(c["kind"])})
            for c in data["constructions"]
        ],
        exterior_angles=[
            ExteriorAngle(**{**e, "mark": _angle_mark(e["mark"])}) for e in data["exterior_angles"]
        ],
    )
