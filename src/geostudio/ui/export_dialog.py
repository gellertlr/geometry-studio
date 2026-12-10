"""Asks how to export."""

from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from geostudio.io.export import PNG_DPI_CHOICES, ExportOptions, Format
from geostudio.ui.combo import Combo

DPI_NAMES = {150: "Draft (150)", 300: "Print quality (300), recommended", 600: "Very high (600)"}


class ExportDialog(QDialog):
    """Format, resolution, background, margin, width and selection."""

    def __init__(
        self,
        previous: ExportOptions,
        selected_id: str | None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Save picture")
        self.setMinimumWidth(420)
        self._selected_id = selected_id

        self.format = Combo()
        for title, value in (
            ("PNG picture (best for Word)", Format.PNG),
            ("SVG drawing (sharp at any size)", Format.SVG),
            ("PDF (sharp at any size)", Format.PDF),
        ):
            self.format.addItem(title, value.value)
        self.format.setCurrentIndex(list(Format).index(previous.format))

        self.dpi = Combo()
        for dpi in PNG_DPI_CHOICES:
            self.dpi.addItem(DPI_NAMES[dpi], dpi)
        self.dpi.setCurrentIndex(PNG_DPI_CHOICES.index(previous.dpi))
        self.transparent = QCheckBox("Transparent background")
        self.transparent.setChecked(previous.transparent)

        self.margin = self._millimetres(0, 50, previous.margin)
        self.fixed_width = QCheckBox("Make it exactly")
        self.fixed_width.setChecked(previous.width is not None)
        self.width_mm = self._millimetres(20, 400, previous.width or 80)
        width_row = QHBoxLayout()
        width_row.addWidget(self.fixed_width)
        width_row.addWidget(self.width_mm, 1)

        self.selection_only = QCheckBox("Only the selected shape")
        self.selection_only.setEnabled(selected_id is not None)
        self.selection_only.setChecked(selected_id is not None and previous.shape_id is not None)

        form = QFormLayout()
        form.addRow("Picture type", self.format)
        form.addRow("Quality", self.dpi)
        form.addRow("", self.transparent)
        form.addRow("Space around it", self.margin)
        form.addRow("Size", width_row)
        form.addRow("", self.selection_only)
        note = QLabel(
            "Not sure? Leave everything as it is: that gives a sharp picture that pastes into "
            "Word at the right size. A fixed width resizes the drawing but keeps the text and "
            "line thickness the same."
        )
        note.setWordWrap(True)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(note)
        layout.addWidget(buttons)

        self.format.currentIndexChanged.connect(self._update_enabled)
        self.fixed_width.toggled.connect(self._update_enabled)
        self._update_enabled()

    @staticmethod
    def _millimetres(low: float, high: float, value: float) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(low, high)
        spin.setDecimals(1)
        spin.setSuffix(" mm")
        spin.setValue(value)
        spin.lineEdit().setTextMargins(5, 0, 0, 0)
        return spin

    def _update_enabled(self) -> None:
        png = self.format.currentData() == Format.PNG.value
        self.dpi.setEnabled(png)
        self.transparent.setEnabled(png)
        self.width_mm.setEnabled(self.fixed_width.isChecked())

    def options(self) -> ExportOptions:
        """What the user chose."""
        return ExportOptions(
            format=Format(self.format.currentData()),
            dpi=self.dpi.currentData(),
            transparent=self.transparent.isChecked(),
            margin=self.margin.value(),
            width=self.width_mm.value() if self.fixed_width.isChecked() else None,
            shape_id=self._selected_id if self.selection_only.isChecked() else None,
        )
