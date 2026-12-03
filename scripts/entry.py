"""Start-up file for the packaged app (PyInstaller needs a script, not a module name)."""

import sys

from geostudio.app import main

if __name__ == "__main__":
    sys.exit(main())
