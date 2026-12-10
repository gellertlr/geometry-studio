"""Application entry point."""

import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication

from geostudio import __version__
from geostudio.i18n import set_language
from geostudio.ui.app_icon import app_icon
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


def self_test(output: Path) -> int:
    """Render a sample diagram to a PNG headless and report success.

    Used to check a built copy of the app without a person at the screen.
    """
    from geostudio.io.export import ExportOptions, export
    from geostudio.model.templates import TEMPLATES

    create_application([])
    diagram = TEMPLATES["Find x: isosceles triangle"]()
    export(diagram, output, ExportOptions())
    if not output.exists() or output.stat().st_size < 1000:
        print("self-test failed: the PNG is missing or empty", file=sys.stderr)
        return 1
    print(f"self-test passed: {output} ({output.stat().st_size} bytes)")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Open the main window and run until it is closed.

    `--self-test [file.png]` instead renders a sample diagram and exits; `--version` prints
    the version.
    """
    args = sys.argv[1:] if argv is None else argv
    if "--version" in args:
        print(f"Geometry Studio {__version__}")
        return 0
    if "--self-test" in args:
        rest = [a for a in args if a != "--self-test"]
        return self_test(
            Path(rest[0]) if rest else Path(tempfile.gettempdir()) / "geostudio-test.png"
        )
    app = create_application(sys.argv)
    app.setWindowIcon(app_icon())
    settings = QSettings("GeometryStudio", "GeometryStudio")
    apply_theme(app, str(settings.value("appearance", "light")))
    set_language(str(settings.value("language", "en")))
    window = MainWindow(settings=settings)
    window.show()
    if not settings.value("tour_done", False, type=bool):

        def tour() -> None:
            window.start_tour().finished.connect(lambda: settings.setValue("tour_done", True))

        QTimer.singleShot(500, tour)
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
