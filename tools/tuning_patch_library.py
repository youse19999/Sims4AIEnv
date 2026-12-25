"""Repository-root launcher for the offline Tuning Patch Library CLI."""
from __future__ import print_function

import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, 'tuning_patch_library', 'src')
sys.path.insert(0, SOURCE)

from tuning_patch_library.cli import main

if __name__ == '__main__':
    sys.exit(main())
