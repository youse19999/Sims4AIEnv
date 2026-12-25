# -*- coding: utf-8 -*-
"""Sims 4 Python 3.7 static decompile helper. Does not import input code."""
from __future__ import print_function
import argparse
import importlib.util
import marshal
import os
import struct
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DECOMPILER = os.path.join(ROOT, 'tools', 'unpyc3_all_phase.py')

def safe_join(base, rel):
    rel = rel.replace('\\', '/')
    if rel.startswith('/') or (len(rel) > 1 and rel[1] == ':') or '..' in rel.split('/'):
        raise ValueError('unsafe archive path: ' + rel)
    path = os.path.abspath(os.path.join(base, *rel.split('/')))
    if os.path.commonpath([os.path.abspath(base), path]) != os.path.abspath(base):
        raise ValueError('path escapes output directory')
    return path

def normalized_archive_name(name):
    """Return a portable key for detecting Windows path collisions."""
    return '/'.join(part for part in name.replace('\\', '/').split('/') if part not in ('', '.')).casefold()

def main():
    ap = argparse.ArgumentParser(description='Build or statically decompile Sims 4 Python 3.7 script archives.')
    sub = ap.add_subparsers(dest='command')
    b = sub.add_parser('build', help='compile src/*.py to .pyc and package a .ts4script')
    b.add_argument('-o', '--output', default=os.path.join(ROOT, 'dist', 'SampleMod.ts4script'))
    b.add_argument('--layout', choices=('root', 'scripts'), default='root',
                   help='archive path for compiled modules (default: root)')
    b.add_argument('--exclude', action='append', default=[],
                   help='exclude a source-relative .py path; may be repeated')
    v = sub.add_parser('verify', help='inspect archive paths and Python bytecode magic')
    v.add_argument('archive')
    d = sub.add_parser('decompile', help='statically decompile a .pyc or .ts4script/.zip archive')
    d.add_argument('input')
    d.add_argument('-o', '--output', required=True, help='new output directory; must not already exist')
    args = ap.parse_args()
    if args.command == 'build':
        return build(args.output, args.layout, args.exclude)
    if args.command == 'decompile':
        return decompile(args.input, args.output)
    if args.command == 'verify':
        return verify_archive(args.archive)
    ap.print_help()
    return 2

def build(output, layout='root', exclude=()):
    src = os.path.join(ROOT, 'src')
    excluded = set(x.replace('\\', '/').casefold() for x in exclude)
    files = []
    for current, dirs, names in os.walk(src):
        dirs[:] = sorted(x for x in dirs if x not in ('.venv37', '__pycache__'))
        for name in sorted(names):
            if name.endswith('.py'):
                full = os.path.join(current, name)
                rel = os.path.relpath(full, src).replace(os.sep, '/')
                if rel.casefold() in excluded:
                    continue
                prefix = 'Scripts/' if layout == 'scripts' else ''
                files.append((full, prefix + rel[:-3] + '.pyc'))
    if not files:
        print('No Python source files found under src.', file=sys.stderr)
        return 2
    out = os.path.abspath(output)
    if os.path.exists(out):
        print('Refusing to overwrite existing output: ' + out, file=sys.stderr)
        return 2
    if sys.version_info[:2] != (3, 7):
        print('Build requires CPython 3.7.x; got ' + sys.version, file=sys.stderr)
        return 2
    os.makedirs(os.path.dirname(out), exist_ok=True)
    magic = importlib.util.MAGIC_NUMBER
    now = int(time.time())
    with zipfile.ZipFile(out, 'x', zipfile.ZIP_DEFLATED) as zf:
        for full, arcname in files:
            with open(full, 'rb') as f:
                source = f.read()
            code = compile(source, full, 'exec')
            pyc = magic + struct.pack('<I', 0) + struct.pack('<I', now) + struct.pack('<I', len(source)) + marshal.dumps(code)
            zf.writestr(arcname, pyc)
            print('compiled ' + arcname)
    print('created ' + out)
    return 0

def verify_archive(archive):
    """Verify safe member names and bytecode magic without loading bytecode."""
    path = os.path.abspath(archive)
    if not os.path.isfile(path) or not path.lower().endswith(('.zip', '.ts4script')):
        print('Input must be an existing .zip or .ts4script archive.', file=sys.stderr)
        return 2
    seen = set()
    pycs = []
    with zipfile.ZipFile(path, 'r') as zf:
        for info in zf.infolist():
            name = info.filename
            key = normalized_archive_name(name)
            parts = name.replace('\\', '/').split('/')
            if (name.startswith(('/', '\\')) or (len(name) > 1 and name[1] == ':')
                    or any(part == '..' for part in parts)):
                raise ValueError('unsafe archive path: ' + name)
            if key in seen:
                raise ValueError('archive member path collision: ' + name)
            seen.add(key)
            if name.lower().endswith('.pyc'):
                raw = zf.read(info)
                if len(raw) < 16 or raw[:4] != importlib.util.MAGIC_NUMBER:
                    print('BAD_MAGIC %s: got %s expected %s' %
                          (name, raw[:4].hex(), importlib.util.MAGIC_NUMBER.hex()))
                    return 1
                pycs.append(name)
    if not pycs:
        print('No .pyc members found.', file=sys.stderr)
        return 1
    print('OK archive=%s pyc_members=%d magic=%s' %
          (path, len(pycs), importlib.util.MAGIC_NUMBER.hex()))
    for name in pycs:
        print('PYc ' + name)
    return 0

def decompile(input_path, output):
    if sys.version_info[:2] != (3, 7):
        print('Decompile requires CPython 3.7.x; got ' + sys.version, file=sys.stderr)
        return 2
    source = os.path.abspath(input_path)
    out = os.path.abspath(output)
    if not os.path.isfile(source):
        print('Input file not found: ' + source, file=sys.stderr)
        return 2
    if not source.lower().endswith(('.pyc', '.zip', '.ts4script')):
        print('Input must be .pyc, .zip, or .ts4script', file=sys.stderr)
        return 2
    if os.path.exists(out):
        print('Refusing to overwrite existing output directory: ' + out, file=sys.stderr)
        return 2
    items = []
    if os.path.basename(source).lower().endswith(('.zip', '.ts4script')):
        with zipfile.ZipFile(source, 'r') as zf:
            seen = {}
            for info in zf.infolist():
                name = info.filename
                if not name.lower().endswith('.pyc'):
                    continue
                key = normalized_archive_name(name)
                if not key or name.startswith(('/', '\\')) or any(part == '..' for part in name.replace('\\', '/').split('/')) or ':' in key.split('/')[0]:
                    raise ValueError('unsafe archive path: ' + name)
                if key in seen:
                    raise ValueError('archive member path collision: ' + seen[key] + ' and ' + name)
                seen[key] = name
                # Use the ZipInfo object: duplicate raw names must not alias silently.
                items.append((name, zf.read(info)))
    else:
        with open(source, 'rb') as f:
            items = [(os.path.basename(source), f.read())]
    # Preflight both successful and failure destinations before creating anything.
    targets = set()
    for name, unused_raw in items:
        rel = name[:-4] + '.py'
        target_key = normalized_archive_name('converted/' + rel)
        if target_key in targets:
            raise ValueError('converted output path collision: ' + name)
        targets.add(target_key)
        safe_join(out, os.path.join('converted', rel))
    if os.path.exists(out):
        print('Refusing to overwrite existing output directory: ' + out, file=sys.stderr)
        return 2
    os.makedirs(out)
    good = bad = empty = 0
    for index, (name, raw) in enumerate(items):
        try:
            if len(raw) < 16 or raw[:4] != importlib.util.MAGIC_NUMBER:
                raise ValueError('unsupported or truncated pyc header (expected magic ' + importlib.util.MAGIC_NUMBER.hex() + ')')
            code = marshal.loads(raw[16:])
            if not hasattr(code, 'co_code'):
                raise ValueError('payload is not a code object')
            sys.path.insert(0, os.path.dirname(DECOMPILER))
            from unpyc3_all_phase import decompile as decompile_code
            result = decompile_code(code)
            if result is None:
                result = ''
            else:
                result = str(result)
            rel = name[:-4] + '.py'
            target = safe_join(out, os.path.join('converted', rel))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, 'w', encoding='utf-8', newline='') as f:
                f.write(result)
            good += 1
            if not result.strip():
                empty += 1
                print('EMPTY ' + name + ' -> ' + target)
            else:
                print('OK ' + name + ' -> ' + target)
        except Exception as exc:
            bad += 1
            err = safe_join(out, os.path.join('failures', '%06d.txt' % index))
            os.makedirs(os.path.dirname(err), exist_ok=True)
            with open(err, 'w', encoding='utf-8') as f:
                f.write(type(exc).__name__ + ': ' + str(exc) + '\n')
            print('FAIL ' + name + ': ' + str(exc), file=sys.stderr)
    print('Summary: inputs=%d converted=%d empty=%d failed=%d' % (len(items), good, empty, bad))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main())


