"""The application's main window."""

from collections.abc import Callable

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import QHBoxLayout, QMainWindow, QSplitter, QToolBar, QWidget

from geostudio.ui.canvas import Canvas
from geostudio.ui.editor import Editor
from geostudio.ui.property_panel import PropertyPanel
from geostudio.ui.shape_gallery import ShapeGallery


class MainWindow(QMainWindow):
    """Gallery on the left, canvas in the middle, properties on the right."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Geometry Studio")
        self.resize(1300, 720)
        self.editor = Editor(self)
        self.gallery = ShapeGallery(self.editor)
        self.canvas = Canvas(self.editor)
        self.panel = PropertyPanel(self.editor)

        splitter = QSplitter()
        splitter.addWidget(self.canvas)
        splitter.addWidget(self.panel)
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([740, 360])
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.gallery)
        layout.addWidget(splitter, 1)
        self.setCentralWidget(central)

        self.toolbar = QToolBar("Main")
        self.toolbar.setMovable(False)
        self.addToolBar(self.toolbar)
        history = self.editor.history
        self.undo_action = self._action("Undo", history.undo, [QKeySequence("Ctrl+Z")])
        self.redo_action = self._action(
            "Redo", history.redo, [QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")]
        )
        self.delete_action = self._action(
            "Delete", self.editor.delete_selected, [QKeySequence("Delete")]
        )
        self.toolbar.addSeparator()
        self.grid_action = self._action("Grid", self._toggle_grid, [QKeySequence("Ctrl+G")])
        self.grid_action.setCheckable(True)
        self._action("Zoom in", lambda: self.canvas.zoom(1.25), [QKeySequence("Ctrl++")])
        self._action("Zoom out", lambda: self.canvas.zoom(0.8), [QKeySequence("Ctrl+-")])
        self._action("Fit", self.canvas.fit, [QKeySequence("Ctrl+0")])

        self.editor.changed.connect(self._update_actions)
        self.editor.selection_changed.connect(self._update_actions)
        self.editor.message.connect(lambda text: self.statusBar().showMessage(text, 8000))
        self._update_actions()
        self.statusBar().showMessage("Click a shape on the left to add it.")

    def _action(
        self, title: str, slot: Callable[[], None], shortcuts: list[QKeySequence]
    ) -> QAction:
        action = QAction(title, self)
        action.setShortcuts(shortcuts)
        action.setToolTip(f"{title} ({shortcuts[0].toString()})")
        action.triggered.connect(lambda _=False: slot())
        self.toolbar.addAction(action)
        return action

    def _toggle_grid(self) -> None:
        self.canvas.show_grid = self.grid_action.isChecked()
        self.canvas.update()

    def _update_actions(self) -> None:
        self.undo_action.setEnabled(self.editor.history.can_undo)
        self.redo_action.setEnabled(self.editor.history.can_redo)
        self.delete_action.setEnabled(self.editor.selected is not None)
