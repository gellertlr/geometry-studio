"""Form widgets that write straight back into the selected shape."""

from collections.abc import Callable
from functools import partial
from typing import Any

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QWidget,
)

from geostudio.model.annotations import AngleMark, AngleStyle, LineStyle, Shading, SideMark
from geostudio.model.formatting import format_number, parse_number
from geostudio.model.shapes import Polygon, Shape
from geostudio.model.side_marks import (
    NEEDS_EQUAL,
    NEEDS_PARALLEL,
    equal_group,
    parallel_group,
    set_group_mark,
)
from geostudio.ui.combo import Combo
from geostudio.ui.editor import Editor
from geostudio.ui.wrap_check import WrapCheckBox

# Finds the object to change inside a (copied) shape.
Locate = Callable[[Any], Any]

SHADING_CHOICES = [("None", Shading.NONE), ("Grey", Shading.GREY), ("Hatched", Shading.HATCH)]
LINE_CHOICES = [(style.value.title(), style) for style in LineStyle]


def read_number(text: str) -> float:
    """Parse typed text, with a message a teacher can understand."""
    try:
        return parse_number(text)
    except ValueError:
        raise ValueError(f"“{text}” is not a number.") from None


def text_field(value: str, apply: Callable[[str], Any], name: str) -> QLineEdit:
    """A line edit that calls `apply` when the user finishes changing it."""
    field = QLineEdit(value)
    field.setObjectName(name)

    def commit() -> None:
        if field.isModified():
            field.setModified(False)
            apply(field.text())

    field.editingFinished.connect(commit)
    return field


def lock_while_checked(check: QCheckBox, field: QWidget) -> None:
    """Grey out `field` while `check` is ticked. What is typed in it is kept."""
    field.setEnabled(not check.isChecked())
    check.toggled.connect(lambda on: field.setEnabled(not on))


def check_box(title: str, value: bool, apply: Callable[[bool], Any], name: str) -> QCheckBox:
    """A check box that calls `apply` when toggled."""
    box = WrapCheckBox(title)
    box.setObjectName(name)
    box.setChecked(value)
    box.toggled.connect(apply)
    return box


def combo_box(
    choices: list[tuple[str, Any]], value: Any, apply: Callable[[Any], Any], name: str
) -> QComboBox:
    """A drop-down of (title, value) pairs."""
    combo = Combo()
    combo.setObjectName(name)
    for title, data in choices:
        combo.addItem(title, data)
    combo.setCurrentIndex([data for _, data in choices].index(value))
    combo.activated.connect(lambda index: apply(choices[index][1]))
    return combo


def count_box(value: int, low: int, high: int, apply: Callable[[int], Any], name: str) -> QSpinBox:
    """A whole-number spinner."""
    spin = QSpinBox()
    spin.setObjectName(name)
    spin.setRange(low, high)
    spin.setValue(value)
    # Keeps the number level with the text in the other boxes.
    spin.lineEdit().setTextMargins(5, 0, 0, 0)
    # The theme hides the step buttons; the arrow keys and mouse wheel still step.
    spin.setToolTip(f"Type a number from {low} to {high}")
    spin.valueChanged.connect(apply)
    return spin


class ShapeFields:
    """Builds fields bound to one shape.

    The shape is remembered by id: a field can commit after the selection has moved on, and
    must still change the shape it was showing.
    """

    def __init__(self, editor: Editor, shape: Shape | Polygon) -> None:
        self.editor = editor
        self.shape_id = shape.id
        self.separator = editor.diagram.decimal_separator
        self.whole = shape.whole_numbers

    def edit(self, change: Callable[[Any], None]) -> None:
        """Apply an undoable change to the shape."""
        self.editor.edit(change, self.shape_id)

    def put(self, locate: Locate, attribute: str) -> Callable[[Any], None]:
        """A callback that stores a value in an attribute of `locate(shape)`."""

        def apply(value: Any) -> None:
            self.edit(lambda shape: setattr(locate(shape), attribute, value))

        return apply

    def text(self, locate: Locate, attribute: str, value: str, name: str) -> QLineEdit:
        """Edit a string attribute."""
        return text_field(value, self.put(locate, attribute), name)

    def check(
        self, title: str, locate: Locate, attribute: str, value: bool, name: str
    ) -> QCheckBox:
        """Edit a true/false attribute."""
        return check_box(title, value, self.put(locate, attribute), name)

    def choice(
        self,
        choices: list[tuple[str, Any]],
        locate: Locate,
        attribute: str,
        value: Any,
        name: str,
    ) -> QComboBox:
        """Edit an attribute that takes one of a few values."""
        return combo_box(choices, value, self.put(locate, attribute), name)

    def number(
        self,
        value: float,
        apply: Callable[[Any, float], None],
        name: str,
        decimals: int = 2,
    ) -> QLineEdit:
        """A typed number. `apply(shape, number)` may raise ValueError to refuse it."""

        def commit(text: str) -> None:
            cleaned = text.rstrip("° ")

            def change(shape: Any) -> None:
                number = read_number(cleaned)
                apply(shape, float(round(number)) if self.whole else number)

            self.edit(change)

        shown = format_number(value, 0 if self.whole else decimals, self.separator)
        return text_field(shown, commit, name)

    def mark_put(self, index: int, attribute: str) -> Callable[[Any], None]:
        """A callback that sets a tick or arrow mark of part `index`, and of every part tied
        to it, in one undoable step."""

        def apply(value: Any) -> None:
            self.editor.edit_diagram(
                lambda diagram: set_group_mark(diagram, self.shape_id, index, attribute, value)
            )

        return apply

    def mark_boxes(
        self,
        form: QFormLayout,
        index: int,
        mark: SideMark,
        name: str,
        arrows: bool = True,
        titles: tuple[str, str] = ("Ticks", "Arrows"),
    ) -> None:
        """Rows for equal-side marks and parallel arrows of part `index` of the shape.

        They are greyed out, with a hint, where nothing could be equal or parallel to the part.
        Marks that are already there can still be taken off.
        """
        diagram = self.editor.diagram
        can_equal = bool(equal_group(diagram, self.shape_id, index)) or mark.ticks > 0
        can_parallel = bool(parallel_group(diagram, self.shape_id, index)) or mark.arrows > 0
        ticks = count_box(mark.ticks, 0, 3, self.mark_put(index, "ticks"), f"{name}_ticks")
        ticks.setEnabled(can_equal)
        if not can_equal:
            ticks.setToolTip(NEEDS_EQUAL)
        form.addRow(titles[0], ticks)
        wanted = [] if can_equal else [NEEDS_EQUAL]
        if arrows:
            boxes = count_box(mark.arrows, 0, 3, self.mark_put(index, "arrows"), f"{name}_arrows")
            boxes.setEnabled(can_parallel)
            if not can_parallel:
                boxes.setToolTip(NEEDS_PARALLEL)
                wanted.append(NEEDS_PARALLEL)
            form.addRow(titles[1], boxes)
        if wanted:
            note = QLabel(wanted[0])
            note.setObjectName("hint")
            note.setWordWrap(True)
            form.addRow(note)

    def line_mark(
        self,
        form: QFormLayout,
        mark: SideMark,
        locate: Locate,
        name: str,
        index: int | None = None,
    ) -> None:
        """Label, ticks, arrows and style of a line. Give `index`, the line's place in its
        shape, so that the tick and arrow rows follow the rules for equal and parallel."""
        label_box = self.text(locate, "label", mark.label, f"{name}_label")
        form.addRow("Line label", label_box)
        length_box = self.check(
            "Show length", locate, "show_value", mark.show_value, f"{name}_value"
        )
        form.addRow(length_box)
        lock_while_checked(length_box, label_box)
        if index is not None:
            self.mark_boxes(form, index, mark, name)
        else:
            form.addRow(
                "Ticks", count_box(mark.ticks, 0, 3, self.put(locate, "ticks"), f"{name}_ticks")
            )
            form.addRow(
                "Arrows",
                count_box(mark.arrows, 0, 3, self.put(locate, "arrows"), f"{name}_arrows"),
            )
        form.addRow(
            "Line",
            self.choice(LINE_CHOICES, locate, "line_style", mark.line_style, f"{name}_style"),
        )

    def angle_mark(
        self,
        form: QFormLayout,
        mark: AngleMark,
        locate: Locate,
        name: str,
        degrees: float | None = None,
    ) -> None:
        """All the fields of an angle marking.

        Give the angle's size in `degrees` so that "Right angle" is offered only at 90°.
        """
        styles = [
            ("None", AngleStyle.NONE),
            ("Automatic (arc, square at 90°)", AngleStyle.AUTO),
            ("Arc", AngleStyle.ARC),
        ]
        right = degrees is None or abs(degrees - 90) <= 0.05
        if right:
            styles.append(("Right angle", AngleStyle.RIGHT))
        shown = mark.style if right or mark.style != AngleStyle.RIGHT else AngleStyle.AUTO
        form.addRow("Mark", self.choice(styles, locate, "style", shown, f"{name}_style"))
        form.addRow("Arcs", count_box(mark.arcs, 1, 3, self.put(locate, "arcs"), f"{name}_arcs"))

        def set_label(text: str) -> None:
            def change(shape: Any) -> None:
                locate(shape).label = text
                if text.strip():
                    locate(shape).turn_on()

            self.edit(change)

        label_box = text_field(mark.label, set_label, f"{name}_label")
        form.addRow("Label", label_box)

        def set_radius(text: str) -> None:
            def change(shape: Any) -> None:
                locate(shape).radius = None if not text.strip() else max(1.0, read_number(text))

            self.edit(change)

        radius = "" if mark.radius is None else format_number(mark.radius, 1, self.separator)
        form.addRow("Radius (mm)", text_field(radius, set_radius, f"{name}_radius"))

        def set_show_value(on: bool) -> None:
            def change(shape: Any) -> None:
                locate(shape).show_value = on
                if on:
                    locate(shape).turn_on()

            self.edit(change)

        size_box = check_box("Show size", mark.show_value, set_show_value, f"{name}_value")
        form.addRow(size_box)
        lock_while_checked(size_box, label_box)
        form.addRow(self.check("Shade", locate, "fill", mark.fill, f"{name}_fill"))


def item(path: str, index: int) -> Locate:
    """Locator for `shape.<path>[index]`."""
    return partial(_item, path, index)


def _item(path: str, index: int, shape: Any) -> Any:
    return getattr(shape, path)[index]


def whole(shape: Any) -> Any:
    """Locator for the shape itself."""
    return shape
