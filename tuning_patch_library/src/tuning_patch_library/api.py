"""Explicit AI-facing API facade; no startup auto-apply."""
from __future__ import print_function
import os
from .patches import validate_document, loads
from .store import PatchStore
from .runtime import install_patch, uninstall_patch
from .commands import _safe_identity


def default_store():
    root = os.environ.get('TPL_PATCH_STORE')
    if not root:
        root = os.path.abspath(os.path.join(os.getcwd(), 'tuning_patch_library_store'))
    return PatchStore(root)


def search_tuning(types_module, service_api, query='', tuning_type='BUFF', limit=25):
    """Bounded identity-only search. Never reads arbitrary tunable values."""
    allowed = set(('INTERACTION', 'STATISTIC', 'BUFF', 'TRAIT', 'SNIPPET'))
    kind = str(tuning_type).upper()
    if kind not in allowed:
        return {'status': 'unsupported', 'items': []}
    limit = max(1, min(int(limit), 50))
    manager = service_api.get_instance_manager(getattr(types_module, kind))
    if manager is None:
        return {'status': 'unknown', 'items': []}
    needle = str(query).lower()[:128]
    items = []
    for key, tuning in manager.types.items():
        if len(items) >= limit:
            break
        ident = _safe_identity(manager, key, tuning)
        if needle in ident.lower():
            items.append({'identity': ident})
    return {'status': 'known', 'items': items, 'bounded': True}


def inspect_tuning(adapter, manager, tuning_type, tuning_id, field):
    result = adapter.read_exact(manager, tuning_type, tuning_id, field)
    if result.get('status') == 'known':
        return {'status': 'known', 'value': result['value'], 'safety': 'allowlisted adapter read'}
    return {'status': result.get('status', 'unknown'), 'reason': result.get('reason', 'unavailable')}


def create_patch(patch):
    doc = {'format': 'sims4-tuning-patch-library', 'version': 1, 'patches': [patch]}
    validate_document(doc)
    return doc


def validate_patch(document):
    validate_document(document)
    return {'status': 'valid', 'patch_count': len(document['patches'])}


def preview_patch(document, adapter):
    from .dryrun import dry_run, dump_result
    validate_document(document)
    return {'status': 'preview', 'result': dump_result(dry_run(document, adapter))}


def install_stored(store, patch_ids, adapter, registry, current_game_version='unknown'):
    docs = [store.get(pid) for pid in patch_ids]
    patches = [doc['patches'][0] for doc in docs]
    document = {'format': 'sims4-tuning-patch-library', 'version': 1, 'patches': patches}
    validate_document(document)
    # Stored compatibility is explicit; unknown versions require caller to state exact expected value.
    for p in patches:
        expected = p['compatibility']['game']
        if expected not in ('unknown', current_game_version):
            raise ValueError('game version mismatch for ' + p['id'])
    result = install_patch(document, adapter, registry)
    for p in patches:
        store.record('install', p['id'], result.get('status', 'unknown'), result)
    return result


def uninstall_stored(store, patch_ids, adapter, registry):
    docs = [store.get(pid) for pid in patch_ids]
    document = {'format': 'sims4-tuning-patch-library', 'version': 1,
                'patches': [doc['patches'][0] for doc in docs]}
    result = uninstall_patch(document, adapter, registry)
    for pid in patch_ids:
        store.record('uninstall', pid, result.get('status', 'unknown'), result)
    return result


def list_status(store, registry):
    items = []
    for entry in store.list():
        row = dict(entry)
        row['runtime_status'] = 'installed_in_this_session' if entry.get('id') in registry else 'not_proven_installed'
        items.append(row)
    return {'status': 'known', 'items': items}
