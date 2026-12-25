"""Pure dry-run planning. The adapter interface has no mutation operation."""
from __future__ import print_function

import json

from .patches import PatchError, decode_value


class ReadOnlyAdapter(object):
    """Adapter contract: read_exact returns {status, value?}; never writes."""
    def read_exact(self, manager, tuning_type, tuning_id, public_attribute):
        raise NotImplementedError


class MappingAdapter(ReadOnlyAdapter):
    """Offline fixture adapter keyed by a complete explicit target tuple."""
    def __init__(self, values):
        self.values = values

    def read_exact(self, manager, tuning_type, tuning_id, public_attribute):
        key = '|'.join((manager, tuning_type, tuning_id.lower(), public_attribute))
        if key not in self.values:
            return {'status': 'unknown', 'reason': 'no explicit current value supplied'}
        return {'status': 'known', 'value': self.values[key]}


def _same_typed(left, right):
    if left['type'] != right['type']:
        return False
    # Type-sensitive equality: bool is not accepted as integer/number.
    a, b = left['value'], right['value']
    if left['type'] == 'number':
        return type(a) in (int, float) and type(b) in (int, float) and float(a) == float(b)
    return type(a) is type(b) and a == b


def dry_run(document, adapter):
    """Return machine-readable plans; never mutates adapter or game state."""
    plans = []
    for patch in document['patches']:
        target = patch['target']
        field = patch['field_path'][0]
        old = decode_value(patch['expected'])
        new = decode_value(patch['value'])
        item = {'patch_id': patch['id'], 'status': 'unknown',
                'target': dict(target), 'field_path': list(patch['field_path']),
                'operation': 'replace'}
        if old['type'] == 'reference' or new['type'] == 'reference':
            item.update(status='not_supported', reason='reference resolution is not implemented')
            plans.append(item)
            continue
        try:
            observed = adapter.read_exact(target['manager'], target['tuning_type'], target['tuning_id'], field)
        except Exception as exc:
            item.update(status='unknown', reason='adapter read failed: ' + type(exc).__name__)
            plans.append(item)
            continue
        if not isinstance(observed, dict) or observed.get('status') != 'known' or 'value' not in observed:
            status = observed.get('status', 'unknown') if isinstance(observed, dict) else 'unknown'
            if status not in ('unknown', 'not_supported'):
                status = 'unknown'
            item.update(status=status, reason=(observed.get('reason', 'current value unavailable') if isinstance(observed, dict) else 'invalid adapter response'))
            plans.append(item)
            continue
        try:
            current = decode_value(observed['value'])
        except PatchError:
            item.update(status='unknown', reason='adapter returned an invalid typed value')
            plans.append(item)
            continue
        item['current'] = current
        item['expected'] = old
        item['proposed'] = new
        if not _same_typed(current, old):
            item.update(status='conflict', reason='current value differs from expected old value')
        elif current['type'] != new['type']:
            item.update(status='not_supported', reason='type-changing replacement is not supported')
        else:
            item.update(status='ready_for_review', reason='dry-run only; no write performed')
        plans.append(item)
    return {'format': 'sims4-tuning-patch-dry-run', 'version': 1,
            'mutations_performed': False, 'plans': plans}


def dump_result(result):
    return json.dumps(result, ensure_ascii=True, sort_keys=True, separators=(',', ':'))
