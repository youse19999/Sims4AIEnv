"""Build this project's independent Python 3.7 Sims script archive."""
from __future__ import print_function
import importlib.util
import marshal
import os
import struct
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_ROOT = os.path.join(ROOT, 'tuning_patch_library', 'src')
OUTPUT = os.path.join(ROOT, 'dist', 'TuningPatchLibrary-phase1-r2.ts4script')


def main():
    if sys.version_info[:2] != (3, 7):
        print('Build requires CPython 3.7.x; got ' + sys.version, file=sys.stderr)
        return 2
    if os.path.exists(OUTPUT):
        print('Refusing to overwrite existing output: ' + OUTPUT, file=sys.stderr)
        return 2
    files = []
    for current, dirs, names in os.walk(SOURCE_ROOT):
        dirs[:] = sorted(d for d in dirs if d != '__pycache__')
        for name in sorted(names):
            if name.endswith('.py'):
                full = os.path.join(current, name)
                rel = os.path.relpath(full, SOURCE_ROOT).replace(os.sep, '/')
                files.append((full, rel[:-3] + '.pyc'))
    if not files:
        print('No owned source files found.', file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with zipfile.ZipFile(OUTPUT, 'x', zipfile.ZIP_DEFLATED) as archive:
        for path, member in files:
            with open(path, 'rb') as source_file:
                raw = source_file.read()
            code = compile(raw, path, 'exec')
            pyc = (importlib.util.MAGIC_NUMBER + struct.pack('<I', 0)
                   + struct.pack('<I', int(time.time())) + struct.pack('<I', len(raw))
                   + marshal.dumps(code))
            archive.writestr(member, pyc)
            print('compiled ' + member)
    print('created ' + OUTPUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
