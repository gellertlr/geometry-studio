"""Start-up file for the packaged app (PyInstaller needs a script, not a module name)."""

import os
import sys

from geostudio.app import main

if __name__ == "__main__":
    code = main()
    if "--self-test" in sys.argv:
        # A headless check has nothing to tidy up. Skipping Qt's shutdown avoids a crash seen
        # on some Linux machines after the work is done.
        # A windowed Windows program has no console, so these streams can be None.
        for stream in (sys.stdout, sys.stderr):
            if stream is not None:
                stream.flush()
        os._exit(code)
    sys.exit(code)
