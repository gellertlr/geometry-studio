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
    AngleSetup,
    AngleSetupKind,
    AngleType,
    Circle,
    CircleElement,
    ElementKind,
    LineKind,
    LineShape,
    ParallelSet,
    QuadKind,
    Quadrilateral,
    Ray,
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
    AngleSetup: "angle_setup",
    ParallelSet: "parallels",
    LineShape: "line",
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
        return {m.label for shape in self.shapes for m in point_marks(shape) if m.label}


def point_marks(shape: Shape) -> list[VertexMark]:
    """Every mark that names a point of a shape."""
    if isinstance(shape, Circle):
        return [shape.centre_mark, *(m for element in shape.elements for m in element.points)]
    if isinstance(shape, AngleSetup):
        return [shape.vertex_mark, *(ray.end for ray in shape.rays)]
    if isinstance(shape, ParallelSet):
        return [*shape.ends, *shape.crossings]
    if isinstance(shape, LineShape):
        return list(shape.ends)
    return list(shape.vertices)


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

    if kind in ("angle_setup", "parallels", "line"):
        return _line_shape(kind, data)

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
        old = data.pop("show_radii", None)
        if old is not None:  # files from before radii could be chosen one by one
            data["radii"] = [bool(old)] * len(data["points"])
        old_angle = data.pop("central_angle", None)
        if old_angle is not None:
            data["central_angles"] = [_angle_mark(old_angle)]
        else:
            data["central_angles"] = [_angle_mark(m) for m in data.get("central_angles", [])]
        return RegularPolygon(**data)
    raise ValueError(f"Unknown shape type: {kind!r}")


def _ray(data: dict[str, Any]) -> Ray:
    return Ray(**{**data, "end": _vertex_mark(data["end"]), "mark": _side_mark(data["mark"])})


def _line_shape(kind: str, data: dict[str, Any]) -> Shape:
    if kind == "angle_setup":
        return AngleSetup(
            **{
                **data,
                "kind": AngleSetupKind(data["kind"]),
                "vertex": _point(data["vertex"]),
                "rays": [_ray(r) for r in data["rays"]],
                "angles": [_angle_mark(m) for m in data["angles"]],
                "vertex_mark": _vertex_mark(data["vertex_mark"]),
                "angle_type": AngleType(data["angle_type"]),
            }
        )
    if kind == "parallels":
        return ParallelSet(
            **{
                **data,
                "middle": _point(data["middle"]),
                "ends": [_vertex_mark(m) for m in data["ends"]],
                "crossings": [_vertex_mark(m) for m in data["crossings"]],
                "angles": [_angle_mark(m) for m in data["angles"]],
                "lines": [_side_mark(m) for m in data["lines"]],
            }
        )
    return LineShape(
        **{
            **data,
            "kind": LineKind(data["kind"]),
            "start": _point(data["start"]),
            "end": _point(data["end"]),
            "ends": [_vertex_mark(m) for m in data["ends"]],
            "mark": _side_mark(data["mark"]),
        }
    )
