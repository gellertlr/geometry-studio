"""The application's main window."""

from PySide6.QtWidgets import QMainWindow, QWidget


class MainWindow(QMainWindow):
    """Top-level window. The gallery, canvas and property panel arrive in milestone 3."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Geometry Studio")
        self.resize(1200, 700)
