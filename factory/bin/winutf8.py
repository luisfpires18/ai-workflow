"""Import first in every factory script: on Windows, rerun in Python's UTF-8 mode.

Without it, files, pipes and gh output use the ANSI code page and break on
characters like the arrows in the scripts' messages or emoji in issues.
"""

import os
import subprocess
import sys

if os.name == "nt" and not sys.flags.utf8_mode:
    sys.exit(subprocess.call([sys.executable, "-X", "utf8", *sys.argv]))
