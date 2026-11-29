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
    Shading,
    SideMark,
    VertexMark,
)
from geostudio.model.formatting import DEFAULT_SEPARATOR
from geostudio.model.geometry import Point
from geostudio.model.shapes import (
    Circle,
    CircleElement,
    ElementKind,
    QuadKind,
    Quadrilateral,
    RegularPolygon,
    Shape,
    Triangle,
    TriangleKind,
)

SCHEMA_VERSION = 1

_TYPE_NAMES: dict[type, str] = {
    Triangle: "triangle",
    Quadrilateral: "quadrilateral",
    RegularPolygon: "regular_polygon",
    Circle: "circle",
}


@dataclass
class Diagram:
    """Everything on one canvas."""

    shapes: list[Shape] = field(default_factory=list)
    notes: list[Note] = field(default_factory=list)
    decimal_separator: str = DEFAULT_SEPARATOR

    def shape(self, shape_id: str) -> Shape:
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
        """Point letters already on the canvas."""
        marks: list[VertexMark] = []
        for shape in self.shapes:
            if isinstance(shape, Circle):
                marks.append(shape.centre_mark)
                for element in shape.elements:
                    marks.extend(element.points)
            else:
                marks.extend(shape.vertices)
        return {mark.label for mark in marks if mark.label}


def to_dict(diagram: Diagram) -> dict[str, Any]:
    """A JSON-ready dictionary."""
    return {
        "schema": SCHEMA_VERSION,
        "decimal_separator": diagram.decimal_separator,
        "shapes": [{"type": _TYPE_NAMES[type(s)], **asdict(s)} for s in diagram.shapes],
        "notes": [asdict(note) for note in diagram.notes],
    }


def from_dict(data: dict[str, Any]) -> Diagram:
    """Rebuild a diagram written by `to_dict`."""
    schema = data.get("schema")
    if schema != SCHEMA_VERSION:
        raise ValueError(f"Unsupported file version: {schema!r}")
    notes = [
        Note(n["text"], None if n["position"] is None else _point(n["position"]))
        for n in data["notes"]
    ]
    return Diagram([_shape(item) for item in data["shapes"]], notes, data["decimal_separator"])


def _point(data: dict[str, float]) -> Point:
    return Point(data["x"], data["y"])


def _vertex_mark(data: dict[str, Any]) -> VertexMark:
    return VertexMark(**{**data, "offset": _point(data["offset"])})


def _angle_mark(data: dict[str, Any]) -> AngleMark:
    return AngleMark(
        **{**data, "style": AngleStyle(data["style"]), "offset": _point(data["offset"])}
    )


def _side_mark(data: dict[str, Any]) -> SideMark:
    return SideMark(
        **{**data, "line_style": LineStyle(data["line_style"]), "offset": _point(data["offset"])}
    )


def _element(data: dict[str, Any]) -> CircleElement:
    return CircleElement(
        **{
            **data,
            "kind": ElementKind(data["kind"]),
            "points": [_vertex_mark(m) for m in data["points"]],
            "mark": _side_mark(data["mark"]),
            "angles": [_angle_mark(m) for m in data["angles"]],
            "shading": Shading(data["shading"]),
        }
    )


def _shape(item: dict[str, Any]) -> Shape:
    data = dict(item)
    kind = data.pop("type")
    if kind == "circle":
        return Circle(
            **{
                **data,
                "middle": _point(data["middle"]),
                "centre_mark": _vertex_mark(data["centre_mark"]),
                "elements": [_element(e) for e in data["elements"]],
            }
        )

    data["points"] = [_point(p) for p in data["points"]]
    data["vertices"] = [_vertex_mark(m) for m in data["vertices"]]
    data["angles"] = [_angle_mark(m) for m in data["angles"]]
    data["sides"] = [_side_mark(m) for m in data["sides"]]
    data["shading"] = Shading(data["shading"])
    data["exterior_angles"] = [
        ExteriorAngle(**{**e, "mark": _angle_mark(e["mark"])}) for e in data["exterior_angles"]
    ]
    if kind == "triangle":
        data["kind"] = TriangleKind(data["kind"])
        data["constructions"] = [
            Construction(**{**c, "kind": ConstructionKind(c["kind"])})
            for c in data["constructions"]
        ]
        return Triangle(**data)
    if kind == "quadrilateral":
        data["kind"] = QuadKind(data["kind"])
        data["diagonal_style"] = LineStyle(data["diagonal_style"])
        return Quadrilateral(**data)
    if kind == "regular_polygon":
        data["central_angle"] = _angle_mark(data["central_angle"])
        return RegularPolygon(**data)
    raise ValueError(f"Unknown shape type: {kind!r}")
