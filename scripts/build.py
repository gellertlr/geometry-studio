"""Build a standalone copy of Geometry Studio, test it and package it.

Run from the project folder:

    uv run --group build python scripts/build.py              # build, smoke-test, archive
    uv run --group build python scripts/build.py --appimage   # Linux: also make an AppImage

The same steps run on GitHub when a version tag is pushed. Output goes to `dist/`.
"""

import argparse
import os
import platform
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
WORK = ROOT / "build"
APP = "GeometryStudio"
APPIMAGETOOL_URL = (
    "https://github.com/AppImage/appimagetool/releases/download/continuous/"
    "appimagetool-x86_64.AppImage"
)


def version() -> str:
    """The version written in `src/geostudio/__init__.py`."""
    text = (ROOT / "src" / "geostudio" / "__init__.py").read_text(encoding="utf-8")
    found = re.search(r'__version__ = "([^"]+)"', text)
    if found is None:
        raise SystemExit("Could not find __version__.")
    return found.group(1)


def run(command: list[str | Path], timeout: float | None = None, **kwargs: object) -> None:
    """Run a command, echoing it, and stop the build if it fails or takes too long."""
    print("+", " ".join(str(part) for part in command), flush=True)
    try:
        subprocess.run(  # type: ignore[call-overload]
            [str(part) for part in command], check=True, timeout=timeout, **kwargs
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(f"Timed out after {timeout:g} s: {command[0]}") from None


def make_icons() -> tuple[Path, Path]:
    """Write the icon as PNG and ICO into `build/`, drawn by the app's own icon code."""
    WORK.mkdir(exist_ok=True)
    png, ico = WORK / "icon.png", WORK / "icon.ico"
    code = (
        "import sys; from geostudio.app import create_application; "
        "from geostudio.ui.app_icon import icon_image; create_application([]); "
        "image = icon_image(256); "
        "ok = image.save(sys.argv[1]) and image.save(sys.argv[2]); "
        "sys.exit(0 if ok else 1)"
    )
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen", "PYTHONPATH": str(ROOT / "src")}
    run([sys.executable, "-c", code, png, ico], env=env)
    return png, ico


def build_app(icon: Path) -> Path:
    """Run PyInstaller and return the folder holding the app."""
    separator = ";" if platform.system() == "Windows" else ":"
    resources = ROOT / "src" / "geostudio" / "resources"
    run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--windowed",
            "--name",
            APP,
            "--icon",
            icon,
            "--paths",
            ROOT / "src",
            "--add-data",
            f"{resources}{separator}geostudio/resources",
            "--distpath",
            DIST,
            "--workpath",
            WORK / "pyinstaller",
            "--specpath",
            WORK,
            ROOT / "scripts" / "entry.py",
        ]
    )
    return DIST / APP


def executable(folder: Path) -> Path:
    """The program inside a built folder."""
    return folder / (f"{APP}.exe" if platform.system() == "Windows" else APP)


def smoke_test(folder: Path) -> None:
    """Start the built program with --self-test and check it drew a PNG."""
    output = WORK / "self-test.png"
    output.unlink(missing_ok=True)
    env = {**os.environ, "QT_QPA_PLATFORM": "offscreen"}
    run([executable(folder), "--self-test", output], timeout=120, env=env)
    if not output.exists() or output.stat().st_size < 1000:
        raise SystemExit("Smoke test failed: the built app did not write a PNG.")
    print(f"Smoke test passed ({output.stat().st_size} bytes).")


def archive(folder: Path) -> Path:
    """A zip (Windows) or tar.gz (Linux, macOS) of the built folder."""
    if platform.system() == "Windows":
        target = DIST / f"{APP}-{version()}-windows-x64.zip"
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as bundle:
            for path in sorted(folder.rglob("*")):
                bundle.write(path, Path(APP) / path.relative_to(folder))
        return target
    target = DIST / f"{APP}-{version()}-linux-x86_64.tar.gz"
    with tarfile.open(target, "w:gz") as bundle:
        bundle.add(folder, arcname=APP)
    return target


def appimage(folder: Path, png: Path) -> Path:
    """An AppImage: one file that runs on most Linux desktops."""
    appdir = WORK / f"{APP}.AppDir"
    shutil.rmtree(appdir, ignore_errors=True)
    shutil.copytree(folder, appdir / "usr" / "bin")
    shutil.copy(png, appdir / "geometry-studio.png")
    (appdir / "geometry-studio.desktop").write_text(
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=Geometry Studio\n"
        "Comment=Draw geometry diagrams for maths papers\n"
        f"Exec={APP}\n"
        "Icon=geometry-studio\n"
        "Categories=Education;Science;\n",
        encoding="utf-8",
    )
    launcher = appdir / "AppRun"
    launcher.write_text(
        f'#!/bin/sh\nHERE="$(dirname "$(readlink -f "$0")")"\nexec "$HERE/usr/bin/{APP}" "$@"\n',
        encoding="utf-8",
    )
    launcher.chmod(0o755)

    tool = Path(os.environ.get("APPIMAGETOOL", WORK / "appimagetool"))
    if not tool.exists():
        print(f"Downloading appimagetool to {tool}")
        urllib.request.urlretrieve(APPIMAGETOOL_URL, tool)  # noqa: S310
        tool.chmod(tool.stat().st_mode | stat.S_IEXEC)
    target = DIST / f"{APP}-{version()}-linux-x86_64.AppImage"
    env = {**os.environ, "ARCH": "x86_64"}
    run([tool, "--appimage-extract-and-run", appdir, target], env=env)
    return target


def main() -> None:
    """Build, test and package."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--appimage", action="store_true", help="also build an AppImage (Linux)")
    parser.add_argument("--skip-test", action="store_true", help="do not run the smoke test")
    args = parser.parse_args()

    shutil.rmtree(DIST, ignore_errors=True)
    png, ico = make_icons()
    folder = build_app(ico)
    if not args.skip_test:
        smoke_test(folder)
    made = [archive(folder)]
    if args.appimage:
        if platform.system() != "Linux":
            raise SystemExit("AppImages can only be built on Linux.")
        made.append(appimage(folder, png))
    print("\nBuilt:")
    for path in made:
        print(f"  {path}  ({path.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
