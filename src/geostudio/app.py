"""Application entry point."""

import sys

from PySide6.QtWidgets import QApplication

from geostudio import __version__
from geostudio.ui.main_window import MainWindow
from geostudio.ui.theme import apply_light_theme


def create_application(argv: list[str]) -> QApplication:
    """Return the running QApplication, creating it if there is none."""
    existing = QApplication.instance()
    if isinstance(existing, QApplication):
        return existing
    app = QApplication(argv)
    app.setApplicationName("Geometry Studio")
    app.setApplicationVersion(__version__)
    return app


def main() -> int:
    """Open the main window and run until it is closed."""
    app = create_application(sys.argv)
    apply_light_theme(app)
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
