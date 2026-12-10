"""Property tabs for a circle and its features."""

from functools import partial
from typing import Any

from PySide6.QtWidgets import QFormLayout, QGroupBox, QLineEdit, QPushButton, QVBoxLayout

from geostudio.model.constraints import ConstraintError
from geostudio.model.editing import MIN_RADIUS
from geostudio.model.factory import new_element
from geostudio.model.shapes import Circle, CircleElement, ElementKind
from geostudio.ui.fields import (
    LINE_CHOICES,
    SHADING_CHOICES,
    Locate,
    ShapeFields,
    combo_box,
    count_box,
    lock_while_checked,
)

ELEMENT_NAMES = {
    ElementKind.RADIUS: "Radius",
    ElementKind.DIAMETER: "Diameter",
    ElementKind.CHORD: "Chord",
    ElementKind.TANGENT: "Tangent",
    ElementKind.ARC: "Arc",
    ElementKind.SECTOR: "Sector",
    ElementKind.SEGMENT: "Segment",
    ElementKind.CENTRAL_ANGLE: "Central angle",
    ElementKind.INSCRIBED_ANGLE: "Inscribed angle",
    ElementKind.CYCLIC_QUADRILATERAL: "Cyclic quadrilateral",
}
# Kinds measured anticlockwise from their first point to their second.
SPANNING = (ElementKind.ARC, ElementKind.SECTOR, ElementKind.SEGMENT, ElementKind.CENTRAL_ANGLE)


def _set_radius(circle: Circle, centimetres: float) -> None:
    if centimetres * 10 < MIN_RADIUS:
        raise ConstraintError(f"The radius must be at least {MIN_RADIUS / 10:.1f} cm.")
    circle.radius = centimetres * 10


class CircleFields(ShapeFields):
    """The tabs shown for a circle."""

    def __init__(self, editor: Any, shape: Circle) -> None:
        super().__init__(editor, shape)
        self.shape = shape

    def title(self) -> str:
        """Heading, e.g. "Circle O"."""
        return f"Circle {self.shape.centre_mark.label}".strip()

    def tabs(self) -> list[tuple[str, Any]]:
        """(title, builder) pairs."""
        return [
            ("Size and name", self.circle_tab),
            ("Add chords, tangents and angles", self.feature_tab),
        ]

    def circle_tab(self, layout: QVBoxLayout) -> None:
        """Radius, outline and centre."""
        circle = self.shape
        form = QFormLayout()
        form.addRow("Radius (cm)", self.number(circle.radius / 10, _set_radius, "radius"))
        form.addRow(
            self.check(
                "Draw the circle",
                lambda c: c,
                "show_circle",
                circle.show_circle,
                "show_circle",
            )
        )
        form.addRow(
            self.check(
                "Show the centre",
                lambda c: c,
                "show_centre",
                circle.show_centre,
                "show_centre",
            )
        )
        mark = circle.centre_mark

        def centre(c: Circle) -> Any:
            return c.centre_mark

        form.addRow(self.check("Dot at the centre", centre, "dot", mark.dot, "centre_dot"))
        form.addRow("Centre label", self.text(centre, "label", mark.label, "centre_label"))
        layout.addLayout(form)

    def feature_tab(self, layout: QVBoxLayout) -> None:
        """Add, change and remove features."""
        choices: list[tuple[str, Any]] = [("Add a feature…", None)]
        choices += [(title, kind) for kind, title in ELEMENT_NAMES.items()]
        layout.addWidget(combo_box(choices, None, self._add, "add_feature"))
        for number, element in enumerate(self.shape.elements):
            layout.addWidget(self._element_box(number, element))

    def _add(self, kind: ElementKind | None) -> None:
        if kind is None:
            return
        used = self.editor.diagram.used_labels()
        self.edit(lambda c: c.elements.append(new_element(kind, used)))

    def _remove(self, number: int) -> None:
        self.edit(lambda c: c.elements.pop(number))

    def _element_box(self, number: int, element: CircleElement) -> QGroupBox:
        box = QGroupBox(ELEMENT_NAMES[element.kind])
        form = QFormLayout(box)
        name = f"e{number}"

        def at_element(c: Circle) -> Any:
            return c.elements[number]

        def at_mark(c: Circle) -> Any:
            return c.elements[number].mark

        for i, (angle, point) in enumerate(zip(element.at, element.points, strict=True)):

            def at_point(c: Circle, i: int = i) -> Any:
                return c.elements[number].points[i]

            form.addRow(
                f"Point {i + 1} label",
                self.text(at_point, "label", point.label, f"{name}_point{i}"),
            )
            form.addRow(
                f"Point {i + 1} at (°)",
                self.number(
                    angle % 360,
                    partial(_set_position, number, i),
                    f"{name}_at{i}",
                    decimals=1,
                ),
            )
            form.addRow(self.check("Dot", at_point, "dot", point.dot, f"{name}_dot{i}"))

        if element.kind in SPANNING:
            span = (element.at[1] - element.at[0]) % 360
            form.addRow(
                "Angle at centre (°)",
                self.number(span, partial(_set_span, number), f"{name}_span", decimals=1),
            )

        mark = element.mark
        line_label: QLineEdit | None = None
        if element.kind not in (ElementKind.INSCRIBED_ANGLE, ElementKind.CENTRAL_ANGLE):
            line_label = self.text(at_mark, "label", mark.label, f"{name}_label")
            form.addRow("Line label", line_label)
        if element.kind in (
            ElementKind.RADIUS,
            ElementKind.DIAMETER,
            ElementKind.CHORD,
            ElementKind.SEGMENT,
            ElementKind.SECTOR,
        ):
            show_length = self.check(
                "Show length", at_mark, "show_value", mark.show_value, f"{name}_value"
            )
            form.addRow(show_length)
            if line_label is not None:
                lock_while_checked(show_length, line_label)
            form.addRow(
                "Ticks",
                count_box(mark.ticks, 0, 3, self.put(at_mark, "ticks"), f"{name}_ticks"),
            )
        form.addRow(
            "Line",
            self.choice(LINE_CHOICES, at_mark, "line_style", mark.line_style, f"{name}_line"),
        )
        if element.kind in (ElementKind.SECTOR, ElementKind.SEGMENT):
            form.addRow(
                "Shading",
                self.choice(
                    SHADING_CHOICES, at_element, "shading", element.shading, f"{name}_shading"
                ),
            )
        if element.kind == ElementKind.TANGENT:
            form.addRow(
                "Half length (mm)",
                self.number(
                    element.length,
                    lambda c, value: setattr(c.elements[number], "length", max(2.0, value)),
                    f"{name}_length",
                    decimals=1,
                ),
            )
            form.addRow(
                self.check(
                    "Radius and right angle",
                    at_element,
                    "show_radius",
                    element.show_radius,
                    f"{name}_radius",
                )
            )
        for i, angle_mark in enumerate(element.angles):
            locate: Locate = partial(_angle_at, number, i)
            self.angle_mark(form, angle_mark, locate, f"{name}_angle{i}")

        remove = QPushButton("Remove")
        remove.setObjectName(f"{name}_remove")
        remove.clicked.connect(lambda _=False: self._remove(number))
        form.addRow(remove)
        return box


def _set_position(number: int, index: int, circle: Circle, degrees: float) -> None:
    circle.elements[number].at[index] = degrees % 360


def _set_span(number: int, circle: Circle, degrees: float) -> None:
    if not 1 <= degrees <= 359:
        raise ConstraintError("The angle must be between 1° and 359°.")
    element = circle.elements[number]
    element.at[1] = (element.at[0] + degrees) % 360


def _angle_at(number: int, index: int, circle: Circle) -> Any:
    return circle.elements[number].angles[index]
