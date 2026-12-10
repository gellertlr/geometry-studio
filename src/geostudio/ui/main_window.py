"""The application's main window."""

from collections.abc import Callable
from dataclasses import replace
from functools import partial
from pathlib import Path

from PySide6.QtCore import QSettings, QSize, QStandardPaths, Qt
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QDialog,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSplitter,
    QToolBar,
    QToolButton,
    QWidget,
    QWidgetAction,
)

from geostudio import __version__
from geostudio.i18n import LANGUAGES, language, set_language, tr
from geostudio.io.export import ExportOptions, clipboard_data, export
from geostudio.io.presets import load_presets, save_presets
from geostudio.io.project import SUFFIX, Project, ProjectError, load_project, save_project
from geostudio.model.annotations import Note
from geostudio.model.document import Diagram
from geostudio.model.editing import flip, rotate
from geostudio.model.snapping import SnapSettings
from geostudio.model.templates import TEMPLATES
from geostudio.model.validation import NOT_TO_SCALE, NOT_TO_SCALE_TEXTS
from geostudio.render.style import PRESETS, Style
from geostudio.ui.canvas import Canvas
from geostudio.ui.combo import Combo
from geostudio.ui.editor import Editor
from geostudio.ui.export_dialog import ExportDialog
from geostudio.ui.fields import check_box, combo_box
from geostudio.ui.icons import icon
from geostudio.ui.property_panel import PropertyPanel
from geostudio.ui.shape_bar import ShapeBar
from geostudio.ui.shape_gallery import GalleryPanel, ShapeGallery
from geostudio.ui.style_dialog import StyleDialog
from geostudio.ui.theme import apply_theme
from geostudio.ui.tour import Step, Tour
from geostudio.ui.translate import translate_tree
from geostudio.ui.welcome import WelcomeCard

RECENT_LIMIT = 8
PANEL_WIDTH = 360

# Windows opened by a language change have no other owner, so they are kept here.
_KEEP: set["MainWindow"] = set()


class MainWindow(QMainWindow):
    """Gallery on the left, canvas in the middle, properties on the right."""

    def __init__(
        self,
        parent: QWidget | None = None,
        presets_path: Path | None = None,
        settings: QSettings | None = None,
        editor: Editor | None = None,
    ) -> None:
        """`editor` carries a diagram, with its undo history, over from another window."""
        super().__init__(parent)
        self._replaced = False
        if presets_path is None:
            folder = QStandardPaths.writableLocation(
                QStandardPaths.StandardLocation.AppConfigLocation
            )
            presets_path = Path(folder) / "presets.json"
        self.presets_path = presets_path
        self.settings = settings
        self._recent_here: list[Path] = []
        self._icon_users: list[tuple[QAbstractButton | QAction, str]] = []
        self.custom_presets = load_presets(presets_path)
        self.resize(1300, 720)
        self.editor = editor or Editor(self)
        self.editor.setParent(self)
        self.tour: Tour | None = None
        self.gallery = ShapeGallery(self.editor)
        self.gallery_panel = GalleryPanel(self.gallery)
        self.canvas = Canvas(self.editor)
        self.panel = PropertyPanel(self.editor)

        self.splitter = splitter = QSplitter()
        splitter.addWidget(self.canvas)
        splitter.addWidget(self.panel)
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([740, 360])
        self.panel.setVisible(False)  # the home page has no panel: it shows with a shape
        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.gallery_panel)
        layout.addWidget(splitter, 1)
        self.setCentralWidget(central)

        self.toolbar = QToolBar("Main")
        self.toolbar.setMovable(False)
        self.toolbar.setIconSize(QSize(22, 22))
        self.toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        self.addToolBar(self.toolbar)
        self.new_action = self._action("New", self.new_diagram, [QKeySequence("Ctrl+N")], "new")
        self.open_action = self._action("Open", self.open_dialog, [QKeySequence("Ctrl+O")], "open")
        self.save_action = self._action("Save", self.save, [QKeySequence("Ctrl+S")], "save")
        self.save_as_action = self._action(
            "Save as…", self.save_as, [QKeySequence("Ctrl+Shift+S")], on_toolbar=False
        )
        self.toolbar.addSeparator()
        history = self.editor.history
        self.undo_action = self._action("Undo", history.undo, [QKeySequence("Ctrl+Z")], "undo")
        self.redo_action = self._action(
            "Redo", history.redo, [QKeySequence("Ctrl+Y"), QKeySequence("Ctrl+Shift+Z")], "redo"
        )
        self.toolbar.addSeparator()
        self.export_options = ExportOptions()
        # A focused text field takes Ctrl+C for itself, so this only copies the picture
        # when no text is being edited.
        self.copy_action = self._action(
            "Copy for Word", self.copy_picture, [QKeySequence("Ctrl+C")], "copy"
        )
        self.copy_action.setToolTip("Copy the diagram, then paste it into Word (Ctrl+C)")
        self.export_action = self._action(
            "Save picture", self.export_dialog, [QKeySequence("Ctrl+E")], "export"
        )
        self.export_action.setToolTip("Save the diagram as a picture file (Ctrl+E)")

        # Actions without a toolbar button: they live on the shape's own bar and in menus.
        self.delete_action = self._action(
            "Delete", self.editor.delete_selected, [QKeySequence("Delete")], on_toolbar=False
        )
        self.duplicate_action = self._action(
            "Duplicate", self._duplicate, [QKeySequence("Ctrl+D")], on_toolbar=False
        )
        self.grid_action = self._action(
            "Show grid", self._toggle_grid, [QKeySequence("Ctrl+G")], on_toolbar=False
        )
        self.grid_action.setCheckable(True)
        self.snap_action = self._action(
            "Stick to other shapes", self._set_snap, [QKeySequence("Ctrl+B")], on_toolbar=False
        )
        self.snap_action.setCheckable(True)
        self.snap_action.setChecked(True)
        self.snap_action.setToolTip("Corners jump onto other shapes' points and lines (Ctrl+B)")
        self.zoom_in = self._action(
            "Zoom in", lambda: self.canvas.zoom(1.25), [QKeySequence("Ctrl++")], on_toolbar=False
        )
        self.zoom_out = self._action(
            "Zoom out", lambda: self.canvas.zoom(0.8), [QKeySequence("Ctrl+-")], on_toolbar=False
        )
        self.fit_action = self._action(
            "Fit", self.canvas.fit, [QKeySequence("Ctrl+0")], on_toolbar=False
        )
        self.grid_snap = self._choice([("Off", 0.0), ("1 mm", 1.0), ("5 mm", 5.0)])
        self.angle_snap = self._choice([("1°", 1), ("5°", 5), ("15°", 15)])
        self.style_box = Combo()
        self.style_box.setToolTip("How the diagram is drawn")
        self._fill_styles()
        self.style_box.activated.connect(lambda _=0: self._choose_style())

        spacer = QWidget()
        spacer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.toolbar.addWidget(spacer)
        self.toolbar.addWidget(self._settings_button())

        self._build_menus()
        examples: list[tuple[str, Callable[[], object]]] = [
            (label, partial(self.new_from_template, TEMPLATES[name]))
            for label, name in (
                ("Isosceles triangle: find x", "Find x: isosceles triangle"),
                ("Right triangle with altitude", "Right-angled triangle with altitude"),
                ("Parallel lines", "Parallel lines: alternate angles"),
                ("Circle with tangent", "Circle with tangent"),
                ("Rectangle with diagonals", "Rectangle with diagonals"),
                ("Exterior angle", "Exterior angle of a triangle"),
            )
        ]
        self.welcome = WelcomeCard(examples, self.open_dialog)
        self.shape_bar = ShapeBar(
            self._duplicate,
            lambda: self.editor.edit(lambda s: flip(s, True)),
            lambda: self.editor.edit(lambda s: rotate(s, 15)),
            self.editor.delete_selected,
        )
        self.canvas.attach_overlays(self.welcome, self.shape_bar)
        self.warning_label = QLabel()
        self.statusBar().addPermanentWidget(self.warning_label)
        self.editor.changed.connect(self._update_actions)
        self.editor.shape_added.connect(self.canvas.fit_if_cut_off)
        self.editor.selection_changed.connect(self._update_actions)
        self.editor.message.connect(lambda text: self.statusBar().showMessage(tr(text), 8000))
        self._update_actions()
        self.hint_label = QLabel()
        self.statusBar().addWidget(self.hint_label, 1)
        self.editor.selection_changed.connect(self._update_hint)
        self.editor.selection_changed.connect(self._show_panel)
        self.editor.changed.connect(self._update_hint)
        self._update_hint()
        translate_tree(self)

    def _action(
        self,
        title: str,
        slot: Callable[[], object],
        shortcuts: list[QKeySequence],
        icon_name: str = "",
        on_toolbar: bool = True,
    ) -> QAction:
        action = QAction(title, self)
        if icon_name:
            action.setIcon(icon(icon_name))
            self._icon_users.append((action, icon_name))
        action.setShortcuts(shortcuts)
        action.setToolTip(f"{title} ({shortcuts[0].toString()})")
        action.triggered.connect(lambda _=False: slot())
        if on_toolbar:
            self.toolbar.addAction(action)
        else:
            self.addAction(action)  # keeps its shortcut working
        return action

    def _settings_button(self) -> QToolButton:
        """A "Settings" button whose pop-up holds snapping, grid and style choices."""
        panel = QWidget()
        form = QFormLayout(panel)
        form.setContentsMargins(12, 10, 12, 10)
        self._add_page_settings(form)
        form.addRow("Snap to grid", self.grid_snap)
        form.addRow("Turn in steps of", self.angle_snap)
        form.addRow("Look of diagram", self.style_box)
        self.appearance_box = Combo()
        for text, mode in (("Automatic", "auto"), ("Light", "light"), ("Dark", "dark")):
            self.appearance_box.addItem(text, mode)
        saved = str(self.settings.value("appearance", "auto")) if self.settings else "auto"
        self.appearance_box.setCurrentIndex(max(0, self.appearance_box.findData(saved)))
        self.appearance_box.activated.connect(lambda _=0: self.set_appearance())
        form.addRow("Colour scheme", self.appearance_box)
        self.language_box = Combo()
        self.language_box.setMinimumWidth(200)
        for code, name in LANGUAGES.items():
            self.language_box.addItem(name, code)
        self.language_box.setCurrentIndex(max(0, self.language_box.findData(language())))
        self.language_box.activated.connect(lambda _=0: self.set_language_choice())
        form.addRow("Language", self.language_box)
        buttons = QHBoxLayout()
        customise = QPushButton("Customise…")
        customise.clicked.connect(lambda _=False: self.customise_style())
        keep = QPushButton("Keep this look…")
        keep.clicked.connect(lambda _=False: self.save_preset())
        buttons.addWidget(customise)
        buttons.addWidget(keep)
        form.addRow(buttons)
        hint = QLabel("Hold Shift while dragging to switch snapping off.")
        hint.setObjectName("hint")
        form.addRow(hint)

        menu = QMenu(self)
        menu.addAction(self.snap_action)
        menu.addAction(self.grid_action)
        menu.addSeparator()
        holder = QWidgetAction(menu)
        holder.setDefaultWidget(panel)
        menu.addAction(holder)
        button = QToolButton()
        button.setText("Settings")
        button.setIcon(icon("settings"))
        self._icon_users.append((button, "settings"))
        button.setIconSize(QSize(22, 22))
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        button.setMenu(menu)
        button.setToolTip("Snapping, grid and look of the diagram")
        button.setObjectName("settings_button")
        return button

    def _add_page_settings(self, form: QFormLayout) -> None:
        """ "This diagram": the decimal separator and the note under the picture."""
        heading = QLabel("<b>This diagram</b>")
        form.addRow(heading)
        self.separator_box = combo_box(
            [("Comma (7,5)", ","), ("Point (7.5)", ".")],
            self.editor.diagram.decimal_separator,
            lambda sep: self.editor.set_page(list(self.editor.diagram.notes), sep),
            "separator",
        )
        form.addRow("Decimals", self.separator_box)
        self.scale_box = check_box(
            'Add "Not drawn to scale"', False, lambda on: self._set_notes(on, None), "not_to_scale"
        )
        form.addRow(self.scale_box)
        self.note_field = QLineEdit()
        self.note_field.setObjectName("note")
        self.note_field.editingFinished.connect(self._note_typed)
        form.addRow("Note", self.note_field)
        self.editor.changed.connect(self.sync_page_settings)
        self.sync_page_settings()

    def _page_notes(self) -> tuple[bool, str]:
        """Whether the "not to scale" note is there, and the other note's text."""
        notes = [n.text for n in self.editor.diagram.notes]
        scale = any(t.lower() in NOT_TO_SCALE_TEXTS for t in notes)
        others = [t for t in notes if t.lower() not in NOT_TO_SCALE_TEXTS]
        return scale, others[0] if others else ""

    def _set_notes(self, scale: bool | None, free: str | None) -> None:
        """Change the notes under the picture; `None` keeps that part as it is."""
        had_scale, had_free = self._page_notes()
        scale = had_scale if scale is None else scale
        free = had_free if free is None else free.strip()
        notes = [Note(tr(NOT_TO_SCALE))] if scale else []
        if free:
            notes.append(Note(free))
        self.editor.set_page(notes, self.editor.diagram.decimal_separator)

    def _note_typed(self) -> None:
        if self.note_field.isModified():
            self.note_field.setModified(False)
            self._set_notes(None, self.note_field.text())

    def sync_page_settings(self) -> None:
        """Show the diagram's own settings in the Settings pop-up (after any change or load)."""
        scale, free = self._page_notes()
        index = self.separator_box.findData(self.editor.diagram.decimal_separator)
        for widget in (self.separator_box, self.scale_box, self.note_field):
            widget.blockSignals(True)
        self.separator_box.setCurrentIndex(max(0, index))
        self.scale_box.setChecked(scale)
        if self.note_field.text() != free:
            self.note_field.setText(free)
        for widget in (self.separator_box, self.scale_box, self.note_field):
            widget.blockSignals(False)

    def set_language_choice(self) -> None:
        """Switch the whole window to the chosen language, keeping the diagram as it is."""
        code = str(self.language_box.currentData())
        if code == language():
            return
        set_language(code)
        if self.settings is not None:
            self.settings.setValue("language", code)
        self._rebuild()

    def _rebuild(self) -> None:
        """Open a new window, built in the current language, on the same diagram.

        The text of every widget is set when it is built, so this is the reliable way to
        change language both ways. The diagram, undo history, selection, style, view and
        settings all carry over.
        """
        editor = self.editor
        editor.detach()
        fresh = MainWindow(presets_path=self.presets_path, settings=self.settings, editor=editor)
        fresh.export_options = self.export_options
        fresh._recent_here = self._recent_here
        fresh.snap_action.setChecked(self.snap_action.isChecked())
        fresh.grid_action.setChecked(self.grid_action.isChecked())
        fresh.grid_snap.setCurrentIndex(self.grid_snap.currentIndex())
        fresh.angle_snap.setCurrentIndex(self.angle_snap.currentIndex())
        fresh._set_snap()
        fresh._toggle_grid()
        if self.isMaximized():
            fresh.showMaximized()
        else:
            fresh.setGeometry(self.geometry())
            fresh.show()
        # Let every view draw the diagram, then restore the zoom and position.
        editor.selection_changed.emit()
        editor.changed.emit()
        fresh.canvas.scale, fresh.canvas.centre = self.canvas.scale, self.canvas.centre
        fresh.canvas.update()
        fresh.canvas.place_overlays()
        _KEEP.add(fresh)
        self._replaced = True
        self.close()
        self.deleteLater()

    def set_appearance(self) -> None:
        """Switch between the light and dark colour schemes and remember the choice."""
        mode = str(self.appearance_box.currentData())
        app = QApplication.instance()
        if isinstance(app, QApplication):
            apply_theme(app, mode)
        if self.settings is not None:
            self.settings.setValue("appearance", mode)
        for target, name in self._icon_users:
            target.setIcon(icon(name))
        for button in self.shape_bar.findChildren(QToolButton):
            button.setIcon(icon(button.objectName()))
        self.gallery.recolour()
        self.canvas.update()

    def start_tour(self) -> Tour:
        """Walk the user round the window, one part at a time."""
        bar = self.toolbar

        def button(action: QAction) -> Callable[[], QWidget | None]:
            return lambda: bar.widgetForAction(action)

        steps = [
            Step(
                "Pick a shape",
                "Click any shape in the list to add it to your diagram. "
                "Type in the search box to find one quickly, for example <b>parallel</b>.",
                lambda: self.gallery_panel,
            ),
            Step(
                "Change it",
                "Drag the <b>blue squares</b> to reshape. Drag the shape to move it. "
                "Drag a letter to move it, or double-click a letter to retype it. "
                "Right-click a corner or side for more marks.",
                lambda: self.canvas,
            ),
            Step(
                "Fine-tune",
                "Click a shape and a panel opens on the right. Type exact lengths and angles "
                "there, name the corners, mark equal angles and label the sides. Click a side "
                "or an angle on the diagram to jump to it.",
                lambda: self.canvas,
            ),
            Step(
                "Use it in your paper",
                "Press <b>Copy for Word</b>, then paste into your document. "
                "<b>Save picture</b> makes a file instead.",
                button(self.copy_action),
            ),
            Step(
                "Keep your work",
                "<b>Save</b> keeps the diagram as a file you can open again later.",
                button(self.save_action),
            ),
            Step(
                "Settings",
                "Snapping, the grid and the look of the diagram are here. "
                "Hold <b>Shift</b> while dragging to switch snapping off. "
                "Find this tour again under <b>Help</b>.",
                lambda: self.toolbar.findChild(QToolButton, "settings_button"),
            ),
        ]
        tour = Tour(self, steps)
        translate_tree(tour)
        self.tour = tour
        return tour

    def _build_menus(self) -> None:
        file_menu = self.menuBar().addMenu("&File")
        file_menu.addAction(self.new_action)
        templates = file_menu.addMenu("New from &template")
        for name, make in TEMPLATES.items():
            entry = templates.addAction(name)
            entry.triggered.connect(lambda _=False, make=make: self.new_from_template(make))
        file_menu.addAction(self.open_action)
        self.recent_menu = file_menu.addMenu("Open &recent")
        self._refresh_recent()
        file_menu.addSeparator()
        file_menu.addAction(self.save_action)
        file_menu.addAction(self.save_as_action)
        file_menu.addSeparator()
        file_menu.addAction(self.export_action)
        file_menu.addSeparator()
        view = self.menuBar().addMenu("&View")
        for action in (self.grid_action, self.zoom_in, self.zoom_out, self.fit_action):
            view.addAction(action)
        help_menu = self.menuBar().addMenu("&Help")
        tour_action = help_menu.addAction("Quick tour")
        tour_action.triggered.connect(lambda _=False: self.start_tour())
        about = help_menu.addAction("About Geometry Studio")
        about.triggered.connect(self._about)
        quit_action = file_menu.addAction("&Quit")
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.triggered.connect(self.close)

    # Files ---------------------------------------------------------------------------

    def confirm_discard(self) -> bool:
        """True if it is fine to drop the current diagram: saved, or the user agrees."""
        if not self.editor.dirty:
            return True
        box = QMessageBox(self)
        box.setWindowTitle(tr("Unsaved changes"))
        box.setText(tr("Save your changes to this diagram first?"))
        box.setStandardButtons(
            QMessageBox.StandardButton.Save
            | QMessageBox.StandardButton.Discard
            | QMessageBox.StandardButton.Cancel
        )
        box.setDefaultButton(QMessageBox.StandardButton.Save)
        translate_tree(box)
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
            QMessageBox.warning(self, tr("Open"), tr(str(error)))
            return False
        self.editor.load(project, path)
        self._fill_styles()
        self.canvas.fit()
        self._remember_recent(path)
        return True

    def recent_files(self) -> list[Path]:
        """The last few files opened or saved that still exist, newest first."""
        names: list[str] = [str(p) for p in self._recent_here]
        if self.settings is not None:
            stored = self.settings.value("recent", [])
            if isinstance(stored, str):  # QSettings gives one entry back as plain text
                stored = [stored]
            names = [str(p) for p in stored] if isinstance(stored, list) else []
        return [Path(n) for n in names if Path(n).exists()][:RECENT_LIMIT]

    def _remember_recent(self, path: Path) -> None:
        path = path.resolve()
        files = [path] + [p for p in self.recent_files() if p.resolve() != path]
        files = files[:RECENT_LIMIT]
        self._recent_here = files
        if self.settings is not None:
            self.settings.setValue("recent", [str(p) for p in files])
        self._refresh_recent()

    def _refresh_recent(self) -> None:
        self.recent_menu.clear()
        files = self.recent_files()
        if not files:
            empty = self.recent_menu.addAction(tr("No recent files"))
            empty.setEnabled(False)
        for path in files:
            entry = self.recent_menu.addAction(path.name)
            entry.setToolTip(str(path))
            entry.triggered.connect(lambda _=False, path=path: self._open_recent(path))

    def _open_recent(self, path: Path) -> None:
        if self.confirm_discard():
            self.open_path(path)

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
            QMessageBox.warning(self, tr("Save"), tr(f"Could not save {path.name}: {error}"))
            return False
        self.editor.mark_saved(path)
        self._remember_recent(path)
        self.statusBar().showMessage(tr(f"Saved {path.name}."), 5000)
        return True

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        if self._replaced or self.confirm_discard():
            _KEEP.discard(self)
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
        translate_tree(dialog)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.chosen() != self.editor.style:
            name = self.editor.style_name
            self.editor.set_style(name if name not in PRESETS else "Custom", dialog.chosen())
            self._fill_styles()

    def save_preset(self) -> None:
        """Keep the current style under a name of the user's choice."""
        name, ok = QInputDialog.getText(self, tr("Save style"), tr("Name for this style:"))
        name = name.strip()
        if ok and name:
            self.store_preset(name)

    def store_preset(self, name: str) -> None:
        """Save the current style as a preset called `name`."""
        if name in PRESETS:
            self.statusBar().showMessage(tr("That name belongs to a built-in style."), 8000)
            return
        self.custom_presets[name] = self.editor.style
        try:
            save_presets(self.presets_path, self.custom_presets)
        except OSError as error:
            self.statusBar().showMessage(tr(f"Could not save the style: {error}"), 8000)
        self.editor.set_style(name, self.editor.style)
        self._fill_styles()

    def _duplicate(self) -> None:
        self.editor.duplicate_selected()

    def _choice(self, options: list[tuple[str, float]]) -> Combo:
        """A drop-down whose item data are the values."""
        box = Combo()
        for text, value in options:
            box.addItem(text, value)
        box.currentIndexChanged.connect(lambda _=0: self._set_snap())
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

    def _about(self) -> None:
        QMessageBox.about(
            self,
            tr("About Geometry Studio"),
            f"<b>Geometry Studio {__version__}</b><br>"
            + tr("Print-ready geometry diagrams for maths papers.")
            + "<br>"
            + tr("Free software under the MIT licence."),
        )

    def _show_panel(self) -> None:
        """Show the properties panel while a shape is selected, and keep the drawing in place."""
        wanted = self.editor.selected is not None
        if wanted == self.panel.isVisible():
            return
        self.canvas.keep_view_on_resize()
        self.panel.setVisible(wanted)
        if wanted:
            total = self.splitter.width()
            self.splitter.setSizes([max(200, total - PANEL_WIDTH), PANEL_WIDTH])

    def _update_hint(self) -> None:
        """A plain-language tip for what the user can do now."""
        if self.editor.selected is None:
            text = "Click a shape in the list on the left to add it to your diagram."
        else:
            text = (
                "Drag a blue square to reshape. Drag the shape to move it. "
                "Right-click a corner or side to add marks. Drag a letter to move it."
            )
        self.hint_label.setText(tr(text))

    def _update_actions(self) -> None:
        name = self.editor.path.name if self.editor.path else "Untitled"
        star = "*" if self.editor.dirty else ""
        self.setWindowTitle(f"{tr(name)}{star} - Geometry Studio")
        count = len(self.editor.issues())
        plural = "warning" if count == 1 else "warnings"
        self.warning_label.setText(tr(f"⚠ {count} {plural}") + "  " if count else "")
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
            self.statusBar().showMessage(tr(str(error)), 8000)
            return
        QApplication.clipboard().setMimeData(data)
        self.statusBar().showMessage(
            tr(f"Copied at {options.dpi} DPI. Paste into your document."), 8000
        )

    def export_dialog(self) -> None:
        """Ask for the options and a file name, then export."""
        selected = self.editor.selected
        dialog = ExportDialog(self.export_options, selected.id if selected else None, self)
        translate_tree(dialog)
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
        answer = QMessageBox.question(
            self, tr("Export"), tr(f"{path.name} already exists. Replace it?")
        )
        return answer == QMessageBox.StandardButton.Yes

    def export_to(self, path: Path) -> None:
        """Export with the current options, reporting any problem."""
        try:
            export(self.editor.diagram, path, self.export_options, self.editor.style)
        except (ValueError, OSError, RuntimeError) as error:
            QMessageBox.warning(self, tr("Export failed"), tr(str(error)))
            return
        self.statusBar().showMessage(tr(f"Saved {path}"), 8000)
