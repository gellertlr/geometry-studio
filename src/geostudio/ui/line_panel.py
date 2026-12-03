"""Property tabs for angle setups, parallel lines and single lines."""

from functools import partial
from typing import Any

from PySide6.QtWidgets import QFormLayout, QGroupBox, QPushButton, QVBoxLayout

from geostudio.model.constraints import ConstraintError
from geostudio.model.geometry import distance
from geostudio.model.lines import (
    MIN_LENGTH,
    PAIR_NAMES,
    PairKind,
    add_ray,
    mark_pair,
    pair_options,
    remove_ray,
    set_angle_type,
    set_parallel_angle,
    set_sector,
    set_transversal,
)
from geostudio.model.shapes import (
    MAX_PARALLELS,
    AngleSetup,
    AngleSetupKind,
    AngleType,
    LineKind,
    LineShape,
    ParallelSet,
)
from geostudio.ui.fields import ShapeFields, combo_box, count_box, item, whole

SETUP_NAMES = {
    AngleSetupKind.ON_LINE: "Angles on a straight line",
    AngleSetupKind.AT_POINT: "Angles around a point",
    AngleSetupKind.VERTICALLY_OPPOSITE: "Vertically opposite angles",
    AngleSetupKind.PERPENDICULAR: "Perpendicular lines",
}
LINE_NAMES = {LineKind.SEGMENT: "Line segment", LineKind.RAY: "Ray", LineKind.LINE: "Line"}
QUADRANTS = ("above, right", "above, left", "below, left", "below, right")


def _length(centimetres: float) -> float:
    if centimetres * 10 < MIN_LENGTH:
        raise ConstraintError(f"The length must be at least {MIN_LENGTH / 10:.1f} cm.")
    return centimetres * 10


class AngleSetupFields(ShapeFields):
    """Tabs for rays from a point."""

    def __init__(self, editor: Any, shape: AngleSetup) -> None:
        super().__init__(editor, shape)
        self.shape = shape

    def title(self) -> str:
        """Heading."""
        if self.shape.kind == AngleSetupKind.SINGLE:
            return f"{self.shape.angle_type.value.title()} angle"
        return SETUP_NAMES[self.shape.kind]

    def tabs(self) -> list[tuple[str, Any]]:
        """(title, builder) pairs."""
        return [
            ("Shape and size", self.shape_tab),
            ("Mark the angles", self.angle_tab),
            ("Name the ends of the rays", self.arm_tab),
        ]

    def _ray_name(self, index: int) -> str:
        return self.shape.rays[index].end.label or f"arm {index + 1}"

    def _sector_name(self, index: int) -> str:
        following = (index + 1) % len(self.shape.rays)
        centre = self.shape.vertex_mark.label
        return f"∠ {self._ray_name(index)} {centre} {self._ray_name(following)}"

    def shape_tab(self, layout: QVBoxLayout) -> None:
        """Type, exact angles and the vertex."""
        setup = self.shape
        form = QFormLayout()
        if setup.kind == AngleSetupKind.SINGLE:
            form.addRow(
                "Type",
                combo_box(
                    [(t.value.title(), t) for t in AngleType],
                    setup.angle_type,
                    lambda t: self.edit(lambda s: set_angle_type(s, t)),
                    "angle_type",
                ),
            )
        form.addRow(
            "Vertex label",
            self.text(lambda s: s.vertex_mark, "label", setup.vertex_mark.label, "vertex_label"),
        )
        form.addRow(
            self.check(
                "Dot at vertex",
                lambda s: s.vertex_mark,
                "dot",
                setup.vertex_mark.dot,
                "vertex_dot",
            )
        )
        layout.addLayout(form)
        box = QGroupBox("Angles (degrees)")
        angles = QFormLayout(box)
        for i in range(setup.sector_count):
            field = self.number(
                setup.sector(i)[1], partial(_set_sector, i), f"degrees{i}", decimals=1
            )
            field.setReadOnly(setup.kind == AngleSetupKind.PERPENDICULAR)
            angles.addRow(self._sector_name(i), field)
        layout.addWidget(box)
        if setup.kind in (AngleSetupKind.ON_LINE, AngleSetupKind.AT_POINT):
            add = QPushButton("Add a ray")
            add.setObjectName("add_ray")
            add.clicked.connect(lambda _=False: self.edit(add_ray))
            layout.addWidget(add)

    def angle_tab(self, layout: QVBoxLayout) -> None:
        """Markings of each angle."""
        for i, mark in enumerate(self.shape.angles):
            box = QGroupBox(self._sector_name(i))
            self.angle_mark(QFormLayout(box), mark, item("angles", i), f"angle{i}")
            layout.addWidget(box)

    def arm_tab(self, layout: QVBoxLayout) -> None:
        """Labels, length and style of each arm."""
        setup = self.shape
        removable = setup.kind in (AngleSetupKind.ON_LINE, AngleSetupKind.AT_POINT)
        for i, ray in enumerate(setup.rays):
            box = QGroupBox(f"Arm {i + 1}")
            form = QFormLayout(box)

            def end(s: AngleSetup, i: int = i) -> Any:
                return s.rays[i].end

            def arm(s: AngleSetup, i: int = i) -> Any:
                return s.rays[i]

            def mark(s: AngleSetup, i: int = i) -> Any:
                return s.rays[i].mark

            form.addRow("End label", self.text(end, "label", ray.end.label, f"end{i}"))
            form.addRow(self.check("Dot at end", end, "dot", ray.end.dot, f"end_dot{i}"))
            form.addRow(
                "Length (cm)",
                self.number(ray.length / 10, partial(_set_ray_length, i), f"ray_length{i}"),
            )
            form.addRow(self.check("Arrowhead", arm, "arrow", ray.arrow, f"arrow{i}"))
            self.line_mark(form, ray.mark, mark, f"ray{i}")
            if removable:
                remove = QPushButton("Remove this arm")
                remove.setObjectName(f"remove_ray{i}")
                remove.clicked.connect(partial(self._remove, i))
                form.addRow(remove)
            layout.addWidget(box)

    def _remove(self, index: int, _checked: bool = False) -> None:
        self.edit(lambda s: remove_ray(s, index))


def _set_sector(index: int, setup: AngleSetup, degrees: float) -> None:
    set_sector(setup, index, degrees)


def _set_ray_length(index: int, setup: AngleSetup, centimetres: float) -> None:
    setup.rays[index].length = _length(centimetres)


class ParallelFields(ShapeFields):
    """Tabs for parallel lines and a transversal."""

    def __init__(self, editor: Any, shape: ParallelSet) -> None:
        super().__init__(editor, shape)
        self.shape = shape

    def title(self) -> str:
        """Heading."""
        return "Parallel lines and transversal"

    def tabs(self) -> list[tuple[str, Any]]:
        """(title, builder) pairs."""
        return [
            ("Shape and size", self.shape_tab),
            ("Mark the angles", self.angle_tab),
            ("Name the lines", self.line_tab),
        ]

    def shape_tab(self, layout: QVBoxLayout) -> None:
        """Presets and measurements."""
        shape = self.shape
        form = QFormLayout()
        pairs: list[tuple[str, Any]] = [("Choose a pair…", None)]
        pairs += [
            (f"{title} {option + 1}", (kind, option))
            for kind, title in PAIR_NAMES.items()
            for option in range(pair_options(kind))
        ]
        form.addRow("Highlight", combo_box(pairs, None, self._highlight, "pair"))
        form.addRow(
            "Parallel lines",
            count_box(shape.count, 2, MAX_PARALLELS, self._set_count, "line_count"),
        )
        form.addRow(
            "Transversal (°)",
            self.number(shape.transversal, _set_transversal, "transversal", decimals=1),
        )
        for title, attribute in (("Spacing (cm)", "spacing"), ("Line length (cm)", "length")):
            form.addRow(
                title,
                self.number(
                    getattr(shape, attribute) / 10,
                    partial(_set_measure, attribute),
                    attribute,
                ),
            )
        form.addRow(
            "Parallel arrows",
            count_box(shape.arrows, 0, 3, self.put(whole, "arrows"), "parallel_arrows"),
        )
        form.addRow(
            self.check(
                "Show sizes of marked angles",
                whole,
                "show_values",
                shape.show_values,
                "show_values",
            )
        )
        layout.addLayout(form)

    def _highlight(self, chosen: tuple[PairKind, int] | None) -> None:
        if chosen is not None:
            self.edit(lambda s: mark_pair(s, *chosen))

    def _set_count(self, count: int) -> None:
        def change(shape: ParallelSet) -> None:
            shape.count = count
            shape.pad_marks()

        self.edit(change)

    def angle_tab(self, layout: QVBoxLayout) -> None:
        """The four angles at each crossing."""
        for index, mark in enumerate(self.shape.angles):
            line, quadrant = divmod(index, 4)
            box = QGroupBox(f"Line {line + 1}: {QUADRANTS[quadrant]}")
            form = QFormLayout(box)
            form.addRow(
                "Size (°)",
                self.number(
                    self.shape.sector(index)[1],
                    partial(_set_crossing_angle, index),
                    f"degrees{index}",
                    decimals=1,
                ),
            )
            self.angle_mark(form, mark, item("angles", index), f"angle{index}")
            layout.addWidget(box)

    def line_tab(self, layout: QVBoxLayout) -> None:
        """End labels, crossing labels and line markings."""
        shape = self.shape
        for i in range(shape.count + 1):
            box = QGroupBox(f"Line {i + 1}" if i < shape.count else "Transversal")
            form = QFormLayout(box)
            for k, title in ((2 * i, "Start label"), (2 * i + 1, "End label")):
                form.addRow(
                    title,
                    self.text(item("ends", k), "label", shape.ends[k].label, f"end{k}"),
                )
            if i < shape.count:
                form.addRow(
                    "Crossing label",
                    self.text(item("crossings", i), "label", shape.crossings[i].label, f"cross{i}"),
                )
            self.line_mark(form, shape.lines[i], item("lines", i), f"line{i}")
            layout.addWidget(box)


def _set_transversal(shape: ParallelSet, degrees: float) -> None:
    set_transversal(shape, degrees)


def _set_crossing_angle(index: int, shape: ParallelSet, degrees: float) -> None:
    set_parallel_angle(shape, index, degrees)


def _set_measure(attribute: str, shape: ParallelSet, centimetres: float) -> None:
    setattr(shape, attribute, _length(centimetres))


class LineFields(ShapeFields):
    """The tab for a segment, ray or line."""

    def __init__(self, editor: Any, shape: LineShape) -> None:
        super().__init__(editor, shape)
        self.shape = shape

    def title(self) -> str:
        """Heading, e.g. "Ray AB"."""
        return f"{LINE_NAMES[self.shape.kind]} {''.join(m.label for m in self.shape.ends)}"

    def tabs(self) -> list[tuple[str, Any]]:
        """(title, builder) pairs."""
        return [("Line", self.line_tab)]

    def line_tab(self, layout: QVBoxLayout) -> None:
        """Everything about the line."""
        shape = self.shape
        form = QFormLayout()
        form.addRow(
            "Type",
            self.choice(
                [(title, kind) for kind, title in LINE_NAMES.items()],
                whole,
                "kind",
                shape.kind,
                "line_kind",
            ),
        )
        form.addRow(
            "Length (cm)",
            self.number(distance(shape.start, shape.end) / 10, _set_line_length, "length"),
        )
        for i, mark in enumerate(shape.ends):
            form.addRow(
                f"Point {i + 1} label",
                self.text(item("ends", i), "label", mark.label, f"end{i}"),
            )
            form.addRow(self.check("Dot", item("ends", i), "dot", mark.dot, f"end_dot{i}"))
        self.line_mark(form, shape.mark, lambda s: s.mark, "line")
        layout.addLayout(form)


def _set_line_length(shape: LineShape, centimetres: float) -> None:
    along = (shape.end - shape.start).unit()
    shape.end = shape.start + along * _length(centimetres)
