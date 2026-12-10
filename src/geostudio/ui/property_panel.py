"""Right-hand panel: exact values and every marking of the selected shape."""

from functools import partial

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFormLayout,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from geostudio.i18n import tr
from geostudio.model import constraints
from geostudio.model.annotations import Note
from geostudio.model.editing import flip, rotate, set_angle, set_side_length
from geostudio.model.shapes import (
    AngleSetup,
    Circle,
    LineShape,
    ParallelSet,
    Polygon,
    Shape,
    Triangle,
)
from geostudio.model.validation import (
    NOT_TO_SCALE_TEXTS,
    Issue,
    IssueKind,
    angle_in_degrees,
    length_in_mm,
)
from geostudio.ui.circle_panel import CircleFields
from geostudio.ui.editor import Editor
from geostudio.ui.fields import check_box, combo_box, text_field
from geostudio.ui.line_panel import AngleSetupFields, LineFields, ParallelFields
from geostudio.ui.look_panel import LookFields
from geostudio.ui.polygon_panel import PolygonFields
from geostudio.ui.sections import Section
from geostudio.ui.translate import translate_tree

NOT_TO_SCALE = "Not drawn to scale"
SECTION_TONES = ("teal", "violet", "green", "rose")


class PropertyPanel(QScrollArea):
    """Rebuilt from the model whenever the diagram or selection changes."""

    def __init__(self, editor: Editor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editor = editor
        self._open: set[str] = set()  # titles of the sections left open
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setMinimumWidth(340)
        # Rebuild on the next turn of the event loop: a widget must not be destroyed
        # while it is still delivering the signal that caused the change.
        self._pending = ""
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(0)
        self._timer.timeout.connect(self.rebuild)
        editor.changed.connect(self._timer.start)
        editor.selection_changed.connect(self._timer.start)
        editor.focus_part.connect(self.show_section)
        self.rebuild()

    def _remember(self, name: str, opened: bool) -> None:
        self._open.discard(name) if not opened else self._open.add(name)

    def show_section(self, part: str) -> None:
        """Open the section about what was clicked: "angle", "side" or "vertex" (the letters)."""
        word = {"angle": "angle", "side": "side", "vertex": "corner"}.get(part)
        if word is None:
            return
        self._pending = word
        self._timer.start()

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
        self.setWidget(body)
        translate_tree(body)
        self.verticalScrollBar().setValue(scroll)

    # Nothing selected ----------------------------------------------------------------

    def _page_section(self, layout: QVBoxLayout) -> None:
        diagram = self.editor.diagram
        layout.addWidget(QLabel("<b>Diagram</b>"))
        texts = [note.text for note in diagram.notes]
        others = [
            note.text for note in diagram.notes if note.text.lower() not in NOT_TO_SCALE_TEXTS
        ]

        def set_notes(to_scale_note: bool, free: str) -> None:
            notes = [Note(tr(NOT_TO_SCALE))] if to_scale_note else []
            if free.strip():
                notes.append(Note(free.strip()))
            self.editor.set_page(notes, diagram.decimal_separator)

        current = any(t.lower() in NOT_TO_SCALE_TEXTS for t in texts)
        free = others[0] if others else ""
        layout.addWidget(
            check_box(
                tr('Add "Not drawn to scale"'),
                current,
                lambda on: set_notes(on, free),
                "not_to_scale",
            )
        )
        form = QFormLayout()
        form.addRow("Note", text_field(free, lambda text: set_notes(current, text), "note"))
        form.addRow(
            "Decimals",
            combo_box(
                [("Comma (7,5)", ","), ("Point (7.5)", ".")],
                diagram.decimal_separator,
                lambda sep: self.editor.set_page(list(diagram.notes), sep),
                "separator",
            ),
        )
        layout.addLayout(form)
        self._issues(layout, None)
        hint = QLabel("Click a shape to edit it, or add one from the list on the left.")
        hint.setWordWrap(True)
        layout.addWidget(hint)

    # A shape -------------------------------------------------------------------------

    def _shape_section(self, layout: QVBoxLayout, shape: Shape) -> None:
        fields: CircleFields | PolygonFields | AngleSetupFields | ParallelFields | LineFields
        if isinstance(shape, Circle):
            fields = CircleFields(self.editor, shape)
        elif isinstance(shape, AngleSetup):
            fields = AngleSetupFields(self.editor, shape)
        elif isinstance(shape, ParallelSet):
            fields = ParallelFields(self.editor, shape)
        elif isinstance(shape, LineShape):
            fields = LineFields(self.editor, shape)
        else:
            fields = PolygonFields(self.editor, shape)
        title = QLabel(f"<b>{fields.title()}</b>")
        title.setObjectName("title")
        layout.addWidget(title)
        if isinstance(shape, Triangle) and (warning := constraints.type_warning(shape)):
            label = QLabel(f"⚠ {warning}")
            label.setObjectName("warning")
            label.setWordWrap(True)
            layout.addWidget(label)

        self._issues(layout, shape.id)
        hint = QLabel("Type exact sizes below, or drag the blue squares on the diagram.")
        hint.setObjectName("hint")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        titles = [name for name, _ in fields.tabs()]
        asked = [t for t in titles if self._pending and self._pending in t.lower()]
        if asked:
            self._open = set(asked)
        self._pending = ""
        for number, (name, build) in enumerate(fields.tabs()):
            opened = name in self._open or (not self._open and number == 0)
            tone = SECTION_TONES[number % len(SECTION_TONES)]
            section = Section(name, opened, partial(self._remember, name), tone=tone)
            build(section.body_layout)
            section.body_layout.addStretch()
            layout.addWidget(section)

        look = Section(
            "Look of this shape",
            "Look of this shape" in self._open,
            partial(self._remember, "Look of this shape"),
            tone="amber",
        )
        LookFields(self.editor, shape, self.editor.style).build(look.body_layout)
        layout.addWidget(look)

        buttons = QGridLayout()
        turns = (
            ("⟲ 15°", lambda s: rotate(s, 15)),
            ("⟳ 15°", lambda s: rotate(s, -15)),
            ("Flip ↔", lambda s: flip(s, True)),
            ("Flip ↕", lambda s: flip(s, False)),
        )
        for number, (name, change) in enumerate(turns):
            button = QPushButton(name)
            button.clicked.connect(
                lambda _=False, change=change: self.editor.edit(change, shape.id)
            )
            buttons.addWidget(button, number // 2, number % 2)
        layout.addLayout(buttons)
        delete = QPushButton("Delete shape")
        delete.clicked.connect(lambda _=False: self.editor.delete_selected())
        layout.addWidget(delete)

    # Warnings ------------------------------------------------------------------------

    def _issues(self, layout: QVBoxLayout, shape_id: str | None) -> None:
        """Warnings for one shape, or for the whole diagram, each with its fixes."""
        found = [i for i in self.editor.issues() if shape_id is None or i.shape_id == shape_id]
        for issue in found:
            label = QLabel(f"⚠ {tr(issue.message)}")
            label.setWordWrap(True)
            label.setObjectName("warning")
            layout.addWidget(label)
            row = QHBoxLayout()
            if issue.redrawable:
                redraw = QPushButton("Redraw to match")
                redraw.clicked.connect(lambda _=False, issue=issue: self._redraw(issue))
                row.addWidget(redraw)
            if issue.kind != IssueKind.TRIANGLE and issue.kind != IssueKind.ANGLE_SUM:
                note = QPushButton('Add "Not drawn to scale"')
                note.clicked.connect(lambda _=False: self._add_note())
                row.addWidget(note)
            layout.addLayout(row)

    def _redraw(self, issue: Issue) -> None:
        """Change the shape so it agrees with the label that does not match."""
        shape = self.editor.diagram.shape(issue.shape_id)
        if not isinstance(shape, Polygon):
            return
        index = issue.index
        if issue.kind == IssueKind.SIDE_LENGTH:
            wanted = length_in_mm(shape.sides[index].label)
            if wanted is not None:
                self.editor.edit(lambda s: set_side_length(s, index, wanted), issue.shape_id)
        else:
            degrees = angle_in_degrees(shape.angles[index].label)
            if degrees is not None:
                self.editor.edit(lambda s: set_angle(s, index, degrees), issue.shape_id)

    def _add_note(self) -> None:
        diagram = self.editor.diagram
        if all(note.text.lower() not in NOT_TO_SCALE_TEXTS for note in diagram.notes):
            notes = [Note(tr(NOT_TO_SCALE)), *diagram.notes]
            self.editor.set_page(notes, diagram.decimal_separator)
