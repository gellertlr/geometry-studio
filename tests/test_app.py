"""Smoke tests for the application shell."""

from geostudio.app import create_application
from geostudio.ui.main_window import MainWindow


def test_main_window_opens() -> None:
    app = create_application([])
    window = MainWindow()
    window.show()
    app.processEvents()

    assert window.isVisible()
    assert window.windowTitle() == "Untitled - Geometry Studio"

    window.close()
