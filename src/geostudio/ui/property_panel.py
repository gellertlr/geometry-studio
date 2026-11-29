"""Right-hand panel: exact values and every marking of the selected shape."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFormLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from geostudio.model import constraints
from geostudio.model.annotations import Note
from geostudio.model.editing import flip, rotate
from geostudio.model.shapes import AngleSetup, Circle, LineShape, ParallelSet, Shape, Triangle
from geostudio.ui.circle_panel import CircleFields
from geostudio.ui.editor import Editor
from geostudio.ui.fields import check_box, combo_box, text_field
from geostudio.ui.line_panel import AngleSetupFields, LineFields, ParallelFields
from geostudio.ui.polygon_panel import PolygonFields

NOT_TO_SCALE = "Not drawn to scale"


class PropertyPanel(QScrollArea):
    """Rebuilt from the model whenever the diagram or selection changes."""

    def __init__(self, editor: Editor, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.editor = editor
        self._tab = 0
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
        self.setWidget(body)
        self.verticalScrollBar().setValue(scroll)

    # Nothing selected ----------------------------------------------------------------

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
            check_box(
                f'Add "{NOT_TO_SCALE}"', current, lambda on: set_notes(on, free), "not_to_scale"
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
            label.setStyleSheet("color: #a15c00;")
            label.setWordWrap(True)
            layout.addWidget(label)

        tabs = QTabWidget()
        for name, build in fields.tabs():
            page = QWidget()
            page_layout = QVBoxLayout(page)
            build(page_layout)
            page_layout.addStretch()
            tabs.addTab(page, name)
        tabs.setCurrentIndex(min(self._tab, tabs.count() - 1))
        tabs.currentChanged.connect(lambda index: setattr(self, "_tab", index))
        layout.addWidget(tabs)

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
