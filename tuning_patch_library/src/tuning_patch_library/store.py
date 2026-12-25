"""Workspace-local canonical patch store. Definitions are inert until explicitly installed."""
from __future__ import print_function
import hashlib
import json
import os
import tempfile
import time
from urllib.parse import quote, unquote
from .patches import validate_document, PatchError

FORMAT = 'sims4-tuning-patch-library-store'
STORE_VERSION = 1


def canonical(document):
    validate_document(document)
    return json.dumps(document, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def digest(document):
    return hashlib.sha256(canonical(document).encode('utf-8')).hexdigest()


class PatchStore(object):
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.patches_dir = os.path.join(self.root, 'patches')
        self.journal_path = os.path.join(self.root, 'journal.jsonl')

    def _path(self, patch_id):
        # IDs are validated before they become path components.
        if not patch_id or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._:-' for c in patch_id):
            raise PatchError('invalid patch id')
        filename = quote(patch_id, safe='-_.') + '.json'
        path = os.path.abspath(os.path.join(self.patches_dir, filename))
        if os.path.dirname(path) != self.patches_dir:
            raise PatchError('patch path escaped store')
        return path

    def _atomic_write(self, path, text):
        if not os.path.isdir(os.path.dirname(path)):
            os.makedirs(os.path.dirname(path))
        fd, tmp = tempfile.mkstemp(prefix='.tpl-', suffix='.tmp', dir=os.path.dirname(path))
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(text.encode('utf-8'))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)

    def _read_path(self, path):
        with open(path, 'rb') as f:
            raw = f.read(65537)
        if len(raw) > 65536:
            raise PatchError('stored document too large: ' + os.path.basename(path))
        from .patches import loads
        return loads(raw.decode('utf-8'))

    def register(self, document):
        validate_document(document)
        if len(document['patches']) != 1:
            raise PatchError('register expects exactly one patch')
        patch = document['patches'][0]
        path = self._path(patch['id'])
        expected = canonical(document)
        if os.path.exists(path):
            current = self._read_path(path)
            if canonical(current) != expected:
                raise PatchError('patch id already stored with different content')
            return {'status': 'already_registered', 'id': patch['id'], 'sha256': digest(document)}
        # Refuse a pre-existing corrupt or conflicting definition with the same id.
        for entry in self.list():
            if entry['id'] == patch['id']:
                raise PatchError('duplicate or corrupt stored patch id')
        self._atomic_write(path, expected + '\n')
        self.record('register', patch['id'], 'stored', {'sha256': digest(document)})
        return {'status': 'registered', 'id': patch['id'], 'sha256': digest(document)}

    def list(self):
        if not os.path.isdir(self.patches_dir):
            return []
        result, seen = [], set()
        for name in sorted(os.listdir(self.patches_dir)):
            if not name.endswith('.json'):
                continue
            path = os.path.join(self.patches_dir, name)
            try:
                doc = self._read_path(path)
                if len(doc['patches']) != 1:
                    raise PatchError('expected one patch')
                p = doc['patches'][0]
                if quote(p['id'], safe='-_.') + '.json' != name:
                    raise PatchError('stored filename/identity mismatch')
                if p['id'] in seen:
                    raise PatchError('duplicate id')
                seen.add(p['id'])
                result.append({'id': p['id'], 'sha256': digest(doc), 'target': p['target'],
                               'field': p['field_path'][0], 'status': 'stored_definition', 'desired_status': 'registered'})
            except Exception as exc:
                result.append({'id': unquote(name[:-5]), 'status': 'corrupt', 'error': type(exc).__name__})
        return result

    def get(self, patch_id):
        path = self._path(patch_id)
        if not os.path.exists(path):
            raise PatchError('patch not found: ' + patch_id)
        doc = self._read_path(path)
        if len(doc['patches']) != 1 or doc['patches'][0]['id'] != patch_id:
            raise PatchError('stored identity mismatch')
        return doc

    def remove(self, patch_id):
        path = self._path(patch_id)
        doc = self.get(patch_id)
        os.remove(path)
        self.record('remove', patch_id, 'definition_removed', {'sha256': digest(doc)})
        return {'status': 'removed', 'id': patch_id}

    def record(self, operation, patch_id, status, detail=None):
        if not os.path.isdir(self.root):
            os.makedirs(self.root)
        item = {'time': int(time.time()), 'operation': operation, 'patch_id': patch_id,
                'status': status, 'detail': detail or {}}
        line = json.dumps(item, sort_keys=True, separators=(',', ':')) + '\n'
        with open(self.journal_path, 'ab') as f:
            f.write(line.encode('utf-8'))
            f.flush()
            os.fsync(f.fileno())
        return item

    def journal(self, limit=100):
        if not os.path.exists(self.journal_path):
            return []
        with open(self.journal_path, 'rb') as f:
            lines = f.readlines()[-max(1, min(int(limit), 500)):]
        result = []
        for line in lines:
            try:
                result.append(json.loads(line.decode('utf-8')))
            except Exception:
                result.append({'status': 'corrupt_journal_line'})
        return result
