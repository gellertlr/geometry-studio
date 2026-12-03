"""Application entry point."""

import sys

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication

from geostudio import __version__
from geostudio.ui.main_window import MainWindow
from geostudio.ui.theme import apply_theme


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
    settings = QSettings("GeometryStudio", "GeometryStudio")
    apply_theme(app, str(settings.value("appearance", "auto")))
    window = MainWindow(settings=settings)
    window.show()
    if not settings.value("tour_done", False, type=bool):

        def tour() -> None:
            window.start_tour().finished.connect(lambda: settings.setValue("tour_done", True))

        QTimer.singleShot(500, tour)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
