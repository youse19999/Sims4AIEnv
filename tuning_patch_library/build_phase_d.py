"""Build a separate Phase D IPC archive with CPython 3.7 only."""
from __future__ import print_function
import hashlib
import importlib.util
import json
import marshal
import os
import struct
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_ROOT = os.path.join(ROOT, 'tuning_patch_library', 'src')
OUTPUT = os.path.join(ROOT, 'dist', 'TuningPatchLibrary-phase-d-ipc-r2.ts4script')
MANIFEST = OUTPUT + '.manifest.json'


def main():
    if sys.version_info[:2] != (3, 7):
        print('Build requires CPython 3.7.x; got ' + sys.version, file=sys.stderr)
        return 2
    if os.path.exists(OUTPUT) or os.path.exists(MANIFEST):
        print('Refusing to overwrite existing Phase D deliverable.', file=sys.stderr)
        return 2
    files = []
    for current, dirs, names in os.walk(SOURCE_ROOT):
        dirs[:] = sorted(d for d in dirs if d != '__pycache__')
        for name in sorted(names):
            if name.endswith('.py'):
                path = os.path.join(current, name)
                rel = os.path.relpath(path, SOURCE_ROOT).replace(os.sep, '/')
                files.append((path, rel[:-3] + '.pyc'))
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    now = int(time.time())
    with zipfile.ZipFile(OUTPUT, 'x', zipfile.ZIP_DEFLATED) as archive:
        for path, member in files:
            with open(path, 'rb') as source:
                raw = source.read()
            code = compile(raw, path, 'exec')
            pyc = (importlib.util.MAGIC_NUMBER + struct.pack('<I', 0)
                   + struct.pack('<I', now) + struct.pack('<I', len(raw))
                   + marshal.dumps(code))
            archive.writestr(member, pyc)
            print('compiled ' + member)
    with open(OUTPUT, 'rb') as handle:
        digest = hashlib.sha256(handle.read()).hexdigest()
    manifest = {
        'archive': os.path.basename(OUTPUT),
        'sha256': digest,
        'python': sys.version.split()[0],
        'pyc_magic': importlib.util.MAGIC_NUMBER.hex(),
        'members': [member for _path, member in files],
        'purpose': 'opt-in localhost development IPC; no UI; no mutation API',
    }
    with open(MANIFEST, 'w') as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write('\n')
    print('created ' + OUTPUT)
    print('sha256 ' + digest)
    print('manifest ' + MANIFEST)
    return 0


if __name__ == '__main__':
    sys.exit(main())
