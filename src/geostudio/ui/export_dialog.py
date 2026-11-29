"""Asks how to export."""

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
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


class ExportDialog(QDialog):
    """Format, resolution, background, margin, width and selection."""

    def __init__(
        self,
        previous: ExportOptions,
        selected_id: str | None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Export")
        self._selected_id = selected_id

        self.format = QComboBox()
        for title, value in (
            ("PNG image", Format.PNG),
            ("SVG drawing", Format.SVG),
            ("PDF document", Format.PDF),
        ):
            self.format.addItem(title, value.value)
        self.format.setCurrentIndex(list(Format).index(previous.format))

        self.dpi = QComboBox()
        for dpi in PNG_DPI_CHOICES:
            self.dpi.addItem(f"{dpi} DPI", dpi)
        self.dpi.setCurrentIndex(PNG_DPI_CHOICES.index(previous.dpi))
        self.transparent = QCheckBox("Transparent background")
        self.transparent.setChecked(previous.transparent)

        self.margin = self._millimetres(0, 50, previous.margin)
        self.fixed_width = QCheckBox("Fixed width")
        self.fixed_width.setChecked(previous.width is not None)
        self.width_mm = self._millimetres(20, 400, previous.width or 80)
        width_row = QHBoxLayout()
        width_row.addWidget(self.fixed_width)
        width_row.addWidget(self.width_mm, 1)

        self.selection_only = QCheckBox("Selected shape only")
        self.selection_only.setEnabled(selected_id is not None)
        self.selection_only.setChecked(selected_id is not None and previous.shape_id is not None)

        form = QFormLayout()
        form.addRow("Format", self.format)
        form.addRow("Resolution", self.dpi)
        form.addRow("", self.transparent)
        form.addRow("Margin", self.margin)
        form.addRow("Width", width_row)
        form.addRow("", self.selection_only)
        note = QLabel("A fixed width resizes the drawing. Text and line thickness stay the same.")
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
