"""The application's main window."""

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QToolBar,
    QWidget,
)

from geostudio.io.export import ExportOptions, clipboard_data, export
from geostudio.model.snapping import SnapSettings
from geostudio.ui.canvas import Canvas
from geostudio.ui.editor import Editor
from geostudio.ui.export_dialog import ExportDialog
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
        self.duplicate_action = self._action("Duplicate", self._duplicate, [QKeySequence("Ctrl+D")])
        self.toolbar.addSeparator()
        self.grid_action = self._action("Grid", self._toggle_grid, [QKeySequence("Ctrl+G")])
        self.grid_action.setCheckable(True)
        self.snap_action = self._action("Snap to objects", self._set_snap, [QKeySequence("Ctrl+B")])
        self.snap_action.setCheckable(True)
        self.snap_action.setChecked(True)
        self.snap_action.setToolTip("Snap to other objects' points and lines (hold Shift to skip)")
        self.grid_snap = self._choice("Snap grid", [("Off", 0.0), ("1 mm", 1.0), ("5 mm", 5.0)])
        self.angle_snap = self._choice("Angle", [("1°", 1), ("5°", 5), ("15°", 15)])
        self._action("Zoom in", lambda: self.canvas.zoom(1.25), [QKeySequence("Ctrl++")])
        self._action("Zoom out", lambda: self.canvas.zoom(0.8), [QKeySequence("Ctrl+-")])
        self._action("Fit", self.canvas.fit, [QKeySequence("Ctrl+0")])
        self.toolbar.addSeparator()
        self.export_options = ExportOptions()
        # A focused text field takes Ctrl+C for itself, so this only copies the picture
        # when no text is being edited.
        self.copy_action = self._action("Copy picture", self.copy_picture, [QKeySequence("Ctrl+C")])
        self.export_action = self._action("Export…", self.export_dialog, [QKeySequence("Ctrl+E")])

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

    def _duplicate(self) -> None:
        self.editor.duplicate_selected()

    def _choice(self, title: str, options: list[tuple[str, float]]) -> QComboBox:
        """A labelled drop-down on the toolbar whose data are the values."""
        box = QComboBox()
        for text, value in options:
            box.addItem(text, value)
        box.setToolTip(f"{title} (hold Shift while dragging to skip snapping)")
        box.currentIndexChanged.connect(lambda _=0: self._set_snap())
        self.toolbar.addWidget(QLabel(f" {title}: "))
        self.toolbar.addWidget(box)
        return box

    def _set_snap(self) -> None:
        self.canvas.snap = SnapSettings(
            points=self.snap_action.isChecked(),
            grid=float(self.grid_snap.currentData()),
            angle=int(self.angle_snap.currentData()),
        )

    def _toggle_grid(self) -> None:
        self.canvas.show_grid = self.grid_action.isChecked()
        self.canvas.update()

    def _update_actions(self) -> None:
        self.undo_action.setEnabled(self.editor.history.can_undo)
        self.redo_action.setEnabled(self.editor.history.can_redo)
        self.delete_action.setEnabled(self.editor.selected is not None)
        self.duplicate_action.setEnabled(self.editor.selected is not None)

    def copy_picture(self) -> None:
        """Put the whole diagram on the clipboard as an image, on white."""
        options = replace(self.export_options, shape_id=None, transparent=False)
        try:
            data = clipboard_data(self.editor.diagram, options, self.editor.style)
        except ValueError as error:
            self.statusBar().showMessage(str(error), 8000)
            return
        QApplication.clipboard().setMimeData(data)
        self.statusBar().showMessage(
            f"Copied at {options.dpi} DPI. Paste into your document.", 8000
        )

    def export_dialog(self) -> None:
        """Ask for the options and a file name, then export."""
        selected = self.editor.selected
        dialog = ExportDialog(self.export_options, selected.id if selected else None, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.export_options = dialog.options()
        suffix = self.export_options.format.value
        name, _ = QFileDialog.getSaveFileName(
            self, "Export", f"diagram.{suffix}", f"{suffix.upper()} files (*.{suffix})"
        )
        if name:
            path = Path(name)
            if path.suffix.lower() != f".{suffix}":
                path = path.with_name(f"{path.name}.{suffix}")
                if path.exists() and not self._confirm_overwrite(path):
                    return
            self.export_to(path)

    def _confirm_overwrite(self, path: Path) -> bool:
        answer = QMessageBox.question(self, "Export", f"{path.name} already exists. Replace it?")
        return answer == QMessageBox.StandardButton.Yes

    def export_to(self, path: Path) -> None:
        """Export with the current options, reporting any problem."""
        try:
            export(self.editor.diagram, path, self.export_options, self.editor.style)
        except (ValueError, OSError, RuntimeError) as error:
            QMessageBox.warning(self, "Export failed", str(error))
            return
        self.statusBar().showMessage(f"Saved {path}", 8000)
