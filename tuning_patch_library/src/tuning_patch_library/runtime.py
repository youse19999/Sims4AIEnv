"""Explicit transactional patch calls. No startup or save hooks are installed."""
from __future__ import print_function

import hashlib
import json

from .dryrun import _same_typed
from .patches import decode_value

_installed = {}


def _canonical(patch):
    return json.dumps(patch, sort_keys=True, separators=(',', ':'), ensure_ascii=True)


def _patch_key(patch):
    target = patch['target']
    return (target['manager'], target['tuning_type'], target['tuning_id'].lower(), patch['field_path'][0])


def _order(patches, installed):
    by_id = {p['id']: p for p in patches}
    ordered, active, done = [], set(), set()
    def visit(patch):
        pid = patch['id']
        if pid in active:
            raise ValueError('dependency cycle at ' + pid)
        if pid in done:
            return
        active.add(pid)
        for dep in patch.get('dependencies', []):
            depid = dep['patch_id']
            if depid in by_id:
                visit(by_id[depid])
            elif depid not in installed:
                raise ValueError('unresolved dependency: ' + depid)
        active.remove(pid)
        done.add(pid)
        ordered.append(patch)
    for patch in patches:
        visit(patch)
    return ordered


def install_patch(document, adapter, registry=None):
    """Install validated document on the caller's game thread, transactionally."""
    from .patches import validate_document
    validate_document(document)
    state = _installed if registry is None else registry
    patches = document['patches']
    ordered = _order(patches, state)
    claimed = {}
    plans = []
    # Complete preflight before the first mutation.
    for patch in ordered:
        pid, content = patch['id'], _canonical(patch)
        if pid in state:
            if state[pid]['content'] == content:
                raise ValueError('patch already installed: ' + pid)
            raise ValueError('patch id already registered with different content: ' + pid)
        key = _patch_key(patch)
        for other_id, entry in state.items():
            if entry.get('target_key') == key:
                raise ValueError('target field already claimed by installed patch: ' + other_id)
        if key in claimed:
            raise ValueError('duplicate target field in operation: ' + patch['id'])
        claimed[key] = pid
        target, field = patch['target'], patch['field_path'][0]
        expected, proposed = decode_value(patch['expected']), decode_value(patch['value'])
        observed = adapter.read_exact(target['manager'], target['tuning_type'], target['tuning_id'], field)
        if not isinstance(observed, dict) or observed.get('status') != 'known':
            raise ValueError('preflight read unavailable for ' + pid)
        if expected['type'] != proposed['type'] or not _same_typed(observed['value'], expected):
            raise ValueError('expected current value conflict for ' + pid)
        plans.append((patch, content, observed['value'], proposed))
    changed = []
    try:
        for patch, content, snapshot, proposed in plans:
            target, field = patch['target'], patch['field_path'][0]
            changed.append((patch, content, snapshot, proposed))
            before = adapter.read_exact(target['manager'], target['tuning_type'], target['tuning_id'], field)
            if before.get('status') != 'known' or not _same_typed(before['value'], snapshot):
                raise RuntimeError('value changed after preflight; write skipped for ' + patch['id'])
            result = adapter.write_exact(target['manager'], target['tuning_type'], target['tuning_id'], field, proposed)
            if result.get('status') != 'known' or not _same_typed(result['value'], proposed):
                raise RuntimeError('write verification failed for ' + patch['id'])
        for patch, content, snapshot, proposed in changed:
            state[patch['id']] = {'content': content, 'target_key': _patch_key(patch),
                                  'snapshot': snapshot, 'installed': proposed}
    except Exception as exc:
        rollback = []
        for patch, _content, snapshot, proposed in reversed(changed):
            target, field = patch['target'], patch['field_path'][0]
            try:
                outcome = adapter.restore_exact(target['manager'], target['tuning_type'], target['tuning_id'],
                                                field, snapshot, proposed)
                rollback.append({'patch_id': patch['id'], 'status': outcome.get('status', 'unknown')})
            except Exception as rollback_exc:
                rollback.append({'patch_id': patch['id'], 'status': 'rollback_error:' + type(rollback_exc).__name__})
        return {'status': 'failed', 'error': type(exc).__name__, 'rollback': rollback}
    return {'status': 'installed', 'patch_ids': [x[0]['id'] for x in plans],
            'content_sha256': {x[0]['id']: hashlib.sha256(x[1].encode('utf-8')).hexdigest() for x in plans}}


def uninstall_patch(document, adapter, registry=None):
    """Restore only values still equal to this library's installed value."""
    from .patches import validate_document
    validate_document(document)
    state = _installed if registry is None else registry
    requested = set(p['id'] for p in document['patches'])
    for other_id, entry in state.items():
        if other_id in requested:
            continue
        try:
            other = json.loads(entry['content'])
        except Exception:
            continue
        for dep in other.get('dependencies', []):
            if dep.get('patch_id') in requested:
                raise ValueError('cannot uninstall dependency still required by installed patch: ' + other_id)
    patches = list(reversed(_order(document['patches'], state)))
    # Preflight all identities and drift before restoring any field.
    plans = []
    for patch in patches:
        entry = state.get(patch['id'])
        if entry is None or entry['content'] != _canonical(patch):
            raise ValueError('patch is not installed with identical content: ' + patch['id'])
        target, field = patch['target'], patch['field_path'][0]
        current = adapter.read_exact(target['manager'], target['tuning_type'], target['tuning_id'], field)
        if current.get('status') != 'known' or not _same_typed(current['value'], entry['installed']):
            raise ValueError('restore drift; current value was left untouched: ' + patch['id'])
        plans.append((patch, entry, current['value']))
    restored = []
    for patch, entry, current in plans:
        target, field = patch['target'], patch['field_path'][0]
        outcome = adapter.restore_exact(target['manager'], target['tuning_type'], target['tuning_id'],
                                        field, entry['snapshot'], current)
        if outcome.get('status') != 'restored':
            return {'status': 'partial_restore', 'patch_id': patch['id'], 'detail': outcome,
                    'restored': restored}
        restored.append(patch['id'])
        del state[patch['id']]
    return {'status': 'uninstalled', 'patch_ids': restored}
