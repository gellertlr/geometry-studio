"""Right-hand panel: exact values and every marking of the selected shape."""

from collections.abc import Callable
from functools import partial
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geostudio.model import constraints
from geostudio.model.annotations import (
    AngleMark,
    AngleStyle,
    Construction,
    ConstructionKind,
    ExteriorAngle,
    LineStyle,
    Note,
)
from geostudio.model.formatting import format_number, parse_number
from geostudio.model.shapes import Triangle, TriangleKind
from geostudio.model.transforms import flip, rotate
from geostudio.ui.editor import Editor

NOT_TO_SCALE = "Not drawn to scale"

KIND_NAMES = {
    TriangleKind.SCALENE: "Scalene",
    TriangleKind.ISOSCELES: "Isosceles",
    TriangleKind.EQUILATERAL: "Equilateral",
    TriangleKind.RIGHT: "Right-angled",
    TriangleKind.RIGHT_ISOSCELES: "Right-angled isosceles",
    TriangleKind.ACUTE: "Acute",
    TriangleKind.OBTUSE: "Obtuse",
}

CONSTRUCTION_NAMES = {
    ConstructionKind.ALTITUDE: "Altitude",
    ConstructionKind.MEDIAN: "Median",
    ConstructionKind.ANGLE_BISECTOR: "Angle bisector",
}


def change_kind(shape: Triangle, kind: TriangleKind, special: int) -> None:
    """Switch type, reshaping the triangle and its right-angle marker to match."""
    shape.points = constraints.apply_kind(shape, kind, special)
    shape.kind, shape.special_vertex = kind, special
    has_right_angle = kind in (TriangleKind.RIGHT, TriangleKind.RIGHT_ISOSCELES)
    for i, mark in enumerate(shape.angles):
        if has_right_angle and i == special:
            mark.style = AngleStyle.RIGHT
        elif mark.style == AngleStyle.RIGHT and abs(shape.angle(i) - 90) > 0.05:
            mark.style = AngleStyle.NONE


class PropertyPanel(QScrollArea):
    """Rebuilt from the model whenever the diagram or selection changes."""

    def __init__(self, editor: Editor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editor = editor
        self._tab = 0
        # The shape the current fields belong to. A field can commit after the selection has
        # moved on, and must still change the shape it was showing.
        self._shape_id: str | None = None
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumWidth(340)
        # Rebuild on the next turn of the event loop: a widget must not be destroyed
        # while it is still delivering the signal that caused the change.
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(0)
        self._timer.timeout.connect(self.rebuild)
        editor.changed.connect(self._timer.start)
        editor.selection_changed.connect(self._timer.start)
        self.rebuild()

    def rebuild(self) -> None:
        """Replace the panel's contents with fields for the current selection."""
        scroll = self.verticalScrollBar().value()
        body = QWidget()
        layout = QVBoxLayout(body)
        shape = self.editor.selected
        if shape is None:
            self._page_section(layout)
        else:
            self._shape_section(layout, shape)
        layout.addStretch()
        self.setWidget(body)  # may make the old focused field commit
        self._shape_id = None if shape is None else shape.id
        self.verticalScrollBar().setValue(scroll)

    def _edit(self, change: Callable[[Triangle], None]) -> None:
        if self._shape_id is not None:
            self.editor.edit(change, self._shape_id)

    # Small widget builders ---------------------------------------------------------

    def _text(self, value: str, apply: Callable[[str], Any], name: str) -> QLineEdit:
        field = QLineEdit(value)
        field.setObjectName(name)

        def commit() -> None:
            if field.isModified():
                field.setModified(False)
                apply(field.text())

        field.editingFinished.connect(commit)
        return field

    def _check(self, title: str, value: bool, apply: Callable[[bool], Any], name: str) -> QCheckBox:
        box = QCheckBox(title)
        box.setObjectName(name)
        box.setChecked(value)
        box.toggled.connect(apply)
        return box

    def _combo(
        self, choices: list[tuple[str, Any]], value: Any, apply: Callable[[Any], Any], name: str
    ) -> QComboBox:
        combo = QComboBox()
        combo.setObjectName(name)
        for title, data in choices:
            combo.addItem(title, data)
        combo.setCurrentIndex([data for _, data in choices].index(value))
        combo.activated.connect(lambda index: apply(choices[index][1]))
        return combo

    def _count(self, value: int, low: int, apply: Callable[[int], Any], name: str) -> QSpinBox:
        spin = QSpinBox()
        spin.setObjectName(name)
        spin.setRange(low, 3)
        spin.setValue(value)
        spin.valueChanged.connect(apply)
        return spin

    def _setter(self, group: str, index: int, attribute: str) -> Callable[[Any], None]:
        """A callback that stores a value in `shape.<group>[index].<attribute>`."""

        def apply(value: Any) -> None:
            self._edit(lambda s: setattr(getattr(s, group)[index], attribute, value))

        return apply

    # Nothing selected --------------------------------------------------------------

    def _page_section(self, layout: QVBoxLayout) -> None:
        diagram = self.editor.diagram
        layout.addWidget(QLabel("<b>Diagram</b>"))
        texts = [note.text for note in diagram.notes]
        others = [note.text for note in diagram.notes if note.text != NOT_TO_SCALE]

        def set_notes(to_scale_note: bool, free: str) -> None:
            notes = [Note(NOT_TO_SCALE)] if to_scale_note else []
            if free.strip():
                notes.append(Note(free.strip()))
            self.editor.set_page(notes, diagram.decimal_separator)

        current = NOT_TO_SCALE in texts
        free = others[0] if others else ""
        layout.addWidget(
            self._check(
                f'Add "{NOT_TO_SCALE}"', current, lambda on: set_notes(on, free), "not_to_scale"
            )
        )
        form = QFormLayout()
        form.addRow("Note", self._text(free, lambda text: set_notes(current, text), "note"))
        form.addRow(
            "Decimals",
            self._combo(
                [("Comma (7,5)", ","), ("Point (7.5)", ".")],
                diagram.decimal_separator,
                lambda sep: self.editor.set_page(list(diagram.notes), sep),
                "separator",
            ),
        )
        layout.addLayout(form)
        hint = QLabel("Click a shape to edit it, or add one from the list on the left.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

    # A triangle --------------------------------------------------------------------

    def _shape_section(self, layout: QVBoxLayout, shape: Triangle) -> None:
        names = [mark.label or str(i + 1) for i, mark in enumerate(shape.vertices)]
        layout.addWidget(QLabel(f"<b>Triangle {''.join(names)}</b>"))
        warning = constraints.type_warning(shape)
        if warning:
            label = QLabel(f"⚠ {warning}")
            label.setStyleSheet("color: #a15c00;")
            label.setWordWrap(True)
            layout.addWidget(label)

        tabs = QTabWidget()
        for title, builder in (
            ("Shape", self._shape_tab),
            ("Vertices", self._vertex_tab),
            ("Angles", self._angle_tab),
            ("Sides", self._side_tab),
            ("Extras", self._extras_tab),
        ):
            page = QWidget()
            page_layout = QVBoxLayout(page)
            builder(page_layout, shape, names)
            page_layout.addStretch()
            tabs.addTab(page, title)
        tabs.setCurrentIndex(self._tab)
        tabs.currentChanged.connect(lambda index: setattr(self, "_tab", index))
        layout.addWidget(tabs)

    def _shape_tab(self, layout: QVBoxLayout, shape: Triangle, names: list[str]) -> None:
        form = QFormLayout()
        kind, special = shape.kind, shape.special_vertex
        form.addRow(
            "Type",
            self._combo(
                [(title, k) for k, title in KIND_NAMES.items()],
                kind,
                lambda k: self._edit(lambda s: change_kind(s, k, s.special_vertex)),
                "kind",
            ),
        )
        if kind in (TriangleKind.ISOSCELES, TriangleKind.RIGHT, TriangleKind.RIGHT_ISOSCELES):
            title = "Apex" if kind == TriangleKind.ISOSCELES else "Right angle at"
            form.addRow(
                title,
                self._combo(
                    [(name, i) for i, name in enumerate(names)],
                    special,
                    lambda i: self._edit(lambda s: change_kind(s, s.kind, i)),
                    "special",
                ),
            )
        layout.addLayout(form)

        separator = self.editor.diagram.decimal_separator
        lengths = QGroupBox("Side lengths (cm)")
        length_form = QFormLayout(lengths)
        for i in range(3):
            length_form.addRow(
                names[i] + names[(i + 1) % 3],
                self._text(
                    format_number(shape.side_length(i) / 10, 2, separator),
                    partial(self._set_length, i),
                    f"length{i}",
                ),
            )
        layout.addWidget(lengths)

        angles = QGroupBox("Angles (degrees)")
        angle_form = QFormLayout(angles)
        for i in range(3):
            angle_form.addRow(
                f"∠{names[i]}",
                self._text(
                    format_number(shape.angle(i), 1, separator),
                    partial(self._set_angle, i),
                    f"degrees{i}",
                ),
            )
        layout.addWidget(angles)

        buttons = QGridLayout()
        turns: tuple[tuple[str, Callable[[Triangle], None]], ...] = (
            ("⟲ 15°", lambda s: rotate(s, 15)),
            ("⟳ 15°", lambda s: rotate(s, -15)),
            ("Flip ↔", lambda s: flip(s, True)),
            ("Flip ↕", lambda s: flip(s, False)),
        )
        for number, (title, change) in enumerate(turns):
            button = QPushButton(title)
            button.clicked.connect(lambda _=False, change=change: self._edit(change))
            buttons.addWidget(button, number // 2, number % 2)
        layout.addLayout(buttons)
        delete = QPushButton("Delete shape")
        delete.clicked.connect(lambda _=False: self.editor.delete_selected())
        layout.addWidget(delete)

    def _set_length(self, index: int, text: str) -> None:
        def change(shape: Triangle) -> None:
            shape.points = constraints.set_side_length(shape, index, _number(text) * 10)

        self._edit(change)

    def _set_angle(self, index: int, text: str) -> None:
        def change(shape: Triangle) -> None:
            shape.points = constraints.set_angle(shape, index, _number(text.rstrip("° ")))

        self._edit(change)

    def _vertex_tab(self, layout: QVBoxLayout, shape: Triangle, names: list[str]) -> None:
        for i, mark in enumerate(shape.vertices):
            box = QGroupBox(f"Vertex {names[i]}")
            form = QFormLayout(box)
            form.addRow(
                "Label",
                self._text(mark.label, self._setter("vertices", i, "label"), f"vertex{i}"),
            )
            form.addRow(
                self._check(
                    "Italic", mark.italic, self._setter("vertices", i, "italic"), f"italic{i}"
                )
            )
            form.addRow(self._check("Dot", mark.dot, self._setter("vertices", i, "dot"), f"dot{i}"))
            layout.addWidget(box)

    def _angle_tab(self, layout: QVBoxLayout, shape: Triangle, names: list[str]) -> None:
        for i, mark in enumerate(shape.angles):
            box = QGroupBox(f"∠{names[i]}")
            self._angle_fields(QFormLayout(box), mark, self._angle_setter(i), f"angle{i}")
            layout.addWidget(box)

    def _angle_setter(self, index: int) -> Callable[[str], Callable[[Any], None]]:
        return lambda attribute: self._setter("angles", index, attribute)

    def _angle_fields(
        self,
        form: QFormLayout,
        mark: AngleMark,
        setter: Callable[[str], Callable[[Any], None]],
        name: str,
    ) -> None:
        form.addRow(
            "Mark",
            self._combo(
                [
                    ("None", AngleStyle.NONE),
                    ("Arc", AngleStyle.ARC),
                    ("Right angle", AngleStyle.RIGHT),
                ],
                mark.style,
                setter("style"),
                f"{name}_style",
            ),
        )
        form.addRow("Arcs", self._count(mark.arcs, 1, setter("arcs"), f"{name}_arcs"))
        form.addRow("Label", self._text(mark.label, setter("label"), f"{name}_label"))
        radius = "" if mark.radius is None else format_number(mark.radius, 1)

        def set_radius(text: str) -> None:
            try:
                value = None if not text.strip() else max(1.0, _number(text))
            except ValueError as error:
                self.editor.message.emit(str(error))
                return
            setter("radius")(value)

        form.addRow("Radius (mm)", self._text(radius, set_radius, f"{name}_radius"))
        form.addRow(
            self._check("Show size", mark.show_value, setter("show_value"), f"{name}_value")
        )
        form.addRow(self._check("Shade", mark.fill, setter("fill"), f"{name}_fill"))

    def _side_tab(self, layout: QVBoxLayout, shape: Triangle, names: list[str]) -> None:
        for i, mark in enumerate(shape.sides):
            box = QGroupBox(f"Side {names[i]}{names[(i + 1) % 3]}")
            form = QFormLayout(box)
            form.addRow(
                "Label", self._text(mark.label, self._setter("sides", i, "label"), f"side{i}")
            )
            for title, attribute in (
                ("Show length", "show_value"),
                ("Horizontal label", "horizontal"),
            ):
                form.addRow(
                    self._check(
                        title,
                        getattr(mark, attribute),
                        self._setter("sides", i, attribute),
                        f"{attribute}{i}",
                    )
                )
            form.addRow(
                "Ticks",
                self._count(mark.ticks, 0, self._setter("sides", i, "ticks"), f"ticks{i}"),
            )
            form.addRow(
                "Arrows",
                self._count(mark.arrows, 0, self._setter("sides", i, "arrows"), f"arrows{i}"),
            )
            form.addRow(
                self._check(
                    "Reverse arrows",
                    mark.reverse_arrows,
                    self._setter("sides", i, "reverse_arrows"),
                    f"reverse{i}",
                )
            )
            form.addRow(
                "Line",
                self._combo(
                    [(s.value.title(), s) for s in LineStyle],
                    mark.line_style,
                    self._setter("sides", i, "line_style"),
                    f"line{i}",
                ),
            )
            layout.addWidget(box)

    def _extras_tab(self, layout: QVBoxLayout, shape: Triangle, names: list[str]) -> None:
        lines = QGroupBox("Construction lines")
        lines_layout = QVBoxLayout(lines)
        wanted = [
            (f"{title} from {names[i]}", kind, i)
            for kind, title in CONSTRUCTION_NAMES.items()
            for i in range(3)
        ]
        wanted += [
            (
                f"Perpendicular bisector of {names[i]}{names[(i + 1) % 3]}",
                ConstructionKind.PERPENDICULAR_BISECTOR,
                i,
            )
            for i in range(3)
        ]
        for title, kind, i in wanted:
            existing = next(
                (c for c in shape.constructions if c.kind == kind and c.index == i), None
            )
            row = QHBoxLayout()
            row.addWidget(
                self._check(
                    title,
                    existing is not None,
                    partial(self._toggle_construction, kind, i),
                    f"{kind.value}{i}",
                ),
                1,
            )
            if existing is not None:
                position = shape.constructions.index(existing)
                field = self._text(
                    existing.foot_label,
                    self._setter("constructions", position, "foot_label"),
                    f"{kind.value}{i}_foot",
                )
                field.setPlaceholderText("label")
                field.setFixedWidth(48)
                row.addWidget(field)
            lines_layout.addLayout(row)
        layout.addWidget(lines)

        for i in range(3):
            found = next((n for n, e in enumerate(shape.exterior_angles) if e.vertex == i), None)
            box = QGroupBox(f"Exterior angle at {names[i]}")
            form = QFormLayout(box)
            form.addRow(
                self._check(
                    "Show",
                    found is not None,
                    partial(self._toggle_exterior, i),
                    f"exterior{i}",
                )
            )
            if found is not None:
                item = shape.exterior_angles[found]
                form.addRow(
                    "Extend",
                    self._combo(
                        [
                            (f"Side {names[i - 1]}{names[i]}", True),
                            (f"Side {names[(i + 1) % 3]}{names[i]}", False),
                        ],
                        item.extend_previous,
                        self._setter("exterior_angles", found, "extend_previous"),
                        f"extend{i}",
                    ),
                )
                self._angle_fields(form, item.mark, self._exterior_setter(found), f"exterior{i}")
            layout.addWidget(box)

    def _exterior_setter(self, position: int) -> Callable[[str], Callable[[Any], None]]:
        def make(attribute: str) -> Callable[[Any], None]:
            def apply(value: Any) -> None:
                self._edit(lambda s: setattr(s.exterior_angles[position].mark, attribute, value))

            return apply

        return make

    def _toggle_construction(self, kind: ConstructionKind, index: int, on: bool) -> None:
        def change(shape: Triangle) -> None:
            shape.constructions = [
                c for c in shape.constructions if not (c.kind == kind and c.index == index)
            ]
            if on:
                shape.constructions.append(Construction(kind, index))

        self._edit(change)

    def _toggle_exterior(self, vertex: int, on: bool) -> None:
        def change(shape: Triangle) -> None:
            shape.exterior_angles = [e for e in shape.exterior_angles if e.vertex != vertex]
            if on:
                shape.exterior_angles.append(ExteriorAngle(vertex=vertex))

        self._edit(change)


def _number(text: str) -> float:
    try:
        return parse_number(text)
    except ValueError:
        raise ValueError(f"“{text}” is not a number.") from None
