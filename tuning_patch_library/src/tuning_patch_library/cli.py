"""Workspace CLI for stored definitions and safe offline operations."""
from __future__ import print_function
import argparse
import json
import os
import sys
from .patches import loads
from .store import PatchStore
from .dryrun import MappingAdapter
from .api import validate_patch, preview_patch, list_status
from . import runtime


def _json(value):
    print(json.dumps(value, sort_keys=True, separators=(',', ':')))


def main(argv=None):
    parser = argparse.ArgumentParser(prog='tuning-patch-library')
    parser.add_argument('--store', default=os.path.abspath('tuning_patch_library_store'), help='workspace-owned definitions and journal directory')
    sub = parser.add_subparsers(dest='command')
    for cmd in ('register', 'validate'):
        p = sub.add_parser(cmd); p.add_argument('patch_file')
    p = sub.add_parser('list')
    p = sub.add_parser('show'); p.add_argument('patch_id')
    p = sub.add_parser('remove'); p.add_argument('patch_id')
    p = sub.add_parser('journal'); p.add_argument('--limit', type=int, default=100)
    p = sub.add_parser('preview'); p.add_argument('patch_file'); p.add_argument('--current-json', required=True)
    p = sub.add_parser('dry-run'); p.add_argument('patch_file'); p.add_argument('--current-json')
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_usage(sys.stderr); return 2
    try:
        store = PatchStore(args.store)
        if args.command in ('register', 'validate', 'preview', 'dry-run'):
            with open(args.patch_file, 'rb') as f: doc = loads(f.read(65537).decode('utf-8'))
            if args.command == 'register': _json(store.register(doc))
            elif args.command == 'validate': _json(validate_patch(doc))
            else:
                values = {}
                if args.current_json:
                    with open(args.current_json, 'rb') as f: values = json.loads(f.read(65537).decode('utf-8'))
                _json(preview_patch(doc, MappingAdapter(values)))
        elif args.command == 'list': _json(list_status(store, runtime._installed))
        elif args.command == 'show': _json(store.get(args.patch_id))
        elif args.command == 'remove': _json(store.remove(args.patch_id))
        elif args.command == 'journal': _json({'items': store.journal(args.limit)})
        return 0
    except Exception as exc:
        _json({'status': 'error', 'error': str(exc)[:500]}); return 2

if __name__ == '__main__':
    sys.exit(main())
