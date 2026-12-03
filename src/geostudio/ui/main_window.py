"""The application's main window."""

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QSplitter,
    QToolBar,
    QWidget,
)

from geostudio.io.export import ExportOptions, clipboard_data, export
from geostudio.io.presets import load_presets, save_presets
from geostudio.io.project import SUFFIX, Project, ProjectError, load_project, save_project
from geostudio.model.document import Diagram
from geostudio.model.snapping import SnapSettings
from geostudio.model.templates import TEMPLATES
from geostudio.render.style import PRESETS, Style
from geostudio.ui.canvas import Canvas
from geostudio.ui.editor import Editor
from geostudio.ui.export_dialog import ExportDialog
from geostudio.ui.property_panel import PropertyPanel
from geostudio.ui.shape_gallery import ShapeGallery
from geostudio.ui.style_dialog import StyleDialog


class MainWindow(QMainWindow):
    """Gallery on the left, canvas in the middle, properties on the right."""

    def __init__(self, parent: QWidget | None = None, presets_path: Path | None = None) -> None:
        super().__init__(parent)
        if presets_path is None:
            folder = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppConfigLocation
            )
            presets_path = Path(folder) / "presets.json"
        self.presets_path = presets_path
        self.custom_presets = load_presets(presets_path)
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
        self.new_action = self._action("New", self.new_diagram, [QKeySequence("Ctrl+N")])
        self.open_action = self._action("Open…", self.open_dialog, [QKeySequence("Ctrl+O")])
        self.save_action = self._action("Save", self.save, [QKeySequence("Ctrl+S")])
        self.save_as_action = self._action(
            "Save as…", self.save_as, [QKeySequence("Ctrl+Shift+S")], on_toolbar=False
        )
        self.toolbar.addSeparator()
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
        self.grid_action = self._action(
            "Grid", self._toggle_grid, [QKeySequence("Ctrl+G")], on_toolbar=False
        )
        self.grid_action.setCheckable(True)
        self.snap_action = self._action("Snap to objects", self._set_snap, [QKeySequence("Ctrl+B")])
        self.snap_action.setCheckable(True)
        self.snap_action.setChecked(True)
        self.snap_action.setToolTip("Snap to other objects' points and lines (hold Shift to skip)")
        self.grid_snap = self._choice("Snap grid", [("Off", 0.0), ("1 mm", 1.0), ("5 mm", 5.0)])
        self.angle_snap = self._choice("Angle", [("1°", 1), ("5°", 5), ("15°", 15)])
        self.zoom_in = self._action(
            "Zoom in", lambda: self.canvas.zoom(1.25), [QKeySequence("Ctrl++")], on_toolbar=False
        )
        self.zoom_out = self._action(
            "Zoom out", lambda: self.canvas.zoom(0.8), [QKeySequence("Ctrl+-")], on_toolbar=False
        )
        self.fit_action = self._action(
            "Fit", self.canvas.fit, [QKeySequence("Ctrl+0")], on_toolbar=False
        )
        self.toolbar.addSeparator()
        self.style_box = QComboBox()
        self.style_box.setToolTip("Drawing style")
        self.toolbar.addWidget(QLabel(" Style: "))
        self.toolbar.addWidget(self.style_box)
        self._style_action("Customise…", self.customise_style)
        self._style_action("Save style…", self.save_preset)
        self._fill_styles()
        self.style_box.activated.connect(lambda _=0: self._choose_style())
        self.toolbar.addSeparator()
        self.export_options = ExportOptions()
        # A focused text field takes Ctrl+C for itself, so this only copies the picture
        # when no text is being edited.
        self.copy_action = self._action("Copy picture", self.copy_picture, [QKeySequence("Ctrl+C")])
        self.export_action = self._action("Export…", self.export_dialog, [QKeySequence("Ctrl+E")])

        self._build_menus()
        self.warning_label = QLabel()
        self.statusBar().addPermanentWidget(self.warning_label)
        self.editor.changed.connect(self._update_actions)
        self.editor.selection_changed.connect(self._update_actions)
        self.editor.message.connect(lambda text: self.statusBar().showMessage(text, 8000))
        self._update_actions()
        self.statusBar().showMessage("Click a shape on the left to add it.")

    def _action(
        self,
        title: str,
        slot: Callable[[], object],
        shortcuts: list[QKeySequence],
        on_toolbar: bool = True,
    ) -> QAction:
        action = QAction(title, self)
        action.setShortcuts(shortcuts)
        action.setToolTip(f"{title} ({shortcuts[0].toString()})")
        action.triggered.connect(lambda _=False: slot())
        if on_toolbar:
            self.toolbar.addAction(action)
        return action

    def _style_action(self, title: str, slot: Callable[[], None]) -> None:
        action = QAction(title, self)
        action.triggered.connect(lambda _=False: slot())
        self.toolbar.addAction(action)

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        file_menu.addAction(self.new_action)
        templates = file_menu.addMenu("New from &template")
        for name, make in TEMPLATES.items():
            entry = templates.addAction(name)
            entry.triggered.connect(lambda _=False, make=make: self.new_from_template(make))
        file_menu.addAction(self.open_action)
        file_menu.addSeparator()
        file_menu.addAction(self.save_action)
        file_menu.addAction(self.save_as_action)
        file_menu.addSeparator()
        file_menu.addAction(self.export_action)
        file_menu.addSeparator()
        view = self.menuBar().addMenu("&View")
        for action in (self.grid_action, self.zoom_in, self.zoom_out, self.fit_action):
            view.addAction(action)
        quit_action = file_menu.addAction("&Quit")
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.triggered.connect(self.close)

    # Files ---------------------------------------------------------------------------

    def confirm_discard(self) -> bool:
        """True if it is fine to drop the current diagram: saved, or the user agrees."""
        if not self.editor.dirty:
            return True
        box = QMessageBox(self)
        box.setWindowTitle("Unsaved changes")
        box.setText("Save your changes to this diagram first?")
        box.setStandardButtons(
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel
        )
        box.setDefaultButton(QMessageBox.StandardButton.Save)
        answer = box.exec()
        if answer == QMessageBox.StandardButton.Save:
            return self.save()
        return answer == QMessageBox.StandardButton.Discard

    def new_diagram(self) -> None:
        """Start an empty diagram."""
        self.new_from_template(Diagram)

    def new_from_template(self, make: Callable[[], Diagram]) -> None:
        """Replace the diagram with a fresh one, after asking about unsaved work."""
        if self.confirm_discard():
            self.editor.load(Project(make(), self.editor.style, self.editor.style_name))
            self.canvas.fit()

    def open_dialog(self) -> None:
        """Ask for a project file and open it."""
        if not self.confirm_discard():
            return
        name, _ = QFileDialog.getOpenFileName(
            self, "Open", "", f"Geometry Studio projects (*{SUFFIX})"
        )
        if name:
            self.open_path(Path(name))

    def open_path(self, path: Path) -> bool:
        """Open a project file, reporting a problem in a box. Returns whether it worked."""
        try:
            project = load_project(path)
        except ProjectError as error:
            QMessageBox.warning(self, "Open", str(error))
            return False
        self.editor.load(project, path)
        self._fill_styles()
        self.canvas.fit()
        return True

    def save(self) -> bool:
        """Save to the current file, or ask for one."""
        if self.editor.path is None:
            return self.save_as()
        return self.save_to(self.editor.path)

    def save_as(self) -> bool:
        """Ask for a file name and save there."""
        start = str(self.editor.path or f"diagram{SUFFIX}")
        name, _ = QFileDialog.getSaveFileName(
            self, "Save", start, f"Geometry Studio projects (*{SUFFIX})"
        )
        if not name:
            return False
        path = Path(name)
        if path.suffix.lower() != SUFFIX:
            path = path.with_name(path.name + SUFFIX)
            if path.exists() and not self._confirm_overwrite(path):
                return False
        return self.save_to(path)

    def save_to(self, path: Path) -> bool:
        """Write the project file. Returns whether it worked."""
        try:
            save_project(path, self.editor.project())
        except OSError as error:
            QMessageBox.warning(self, "Save", f"Could not save {path.name}: {error}")
            return False
        self.editor.mark_saved(path)
        self.statusBar().showMessage(f"Saved {path.name}.", 5000)
        return True

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if self.confirm_discard():
            event.accept()
        else:
            event.ignore()

    # Styles --------------------------------------------------------------------------

    def _styles(self) -> dict[str, Style]:
        styles = {**PRESETS, **self.custom_presets}
        if self.editor.style_name and self.editor.style_name not in styles:
            styles[self.editor.style_name] = self.editor.style
        return styles

    def _fill_styles(self) -> None:
        self.style_box.blockSignals(True)
        self.style_box.clear()
        self.style_box.addItems(list(self._styles()))
        self.style_box.setCurrentText(self.editor.style_name)
        self.style_box.blockSignals(False)

    def _choose_style(self) -> None:
        name = self.style_box.currentText()
        self.editor.set_style(name, self._styles()[name])

    def customise_style(self) -> None:
        """Open the style dialog and apply the result as "Custom"."""
        dialog = StyleDialog(self.editor.style, self)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.chosen() != self.editor.style:
            name = self.editor.style_name
            self.editor.set_style(name if name not in PRESETS else "Custom", dialog.chosen())
            self._fill_styles()

    def save_preset(self) -> None:
        """Keep the current style under a name of the user's choice."""
        name, ok = QInputDialog.getText(self, "Save style", "Name for this style:")
        name = name.strip()
        if ok and name:
            self.store_preset(name)

    def store_preset(self, name: str) -> None:
        """Save the current style as a preset called `name`."""
        if name in PRESETS:
            self.statusBar().showMessage("That name belongs to a built-in style.", 8000)
            return
        self.custom_presets[name] = self.editor.style
        try:
            save_presets(self.presets_path, self.custom_presets)
        except OSError as error:
            self.statusBar().showMessage(f"Could not save the style: {error}", 8000)
        self.editor.set_style(name, self.editor.style)
        self._fill_styles()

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
        name = self.editor.path.name if self.editor.path else "Untitled"
        star = "*" if self.editor.dirty else ""
        self.setWindowTitle(f"{name}{star} - Geometry Studio")
        count = len(self.editor.issues())
        plural = "warning" if count == 1 else "warnings"
        self.warning_label.setText(f"⚠ {count} {plural}  " if count else "")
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
