"""Narrow live adapter for the one empirically exercised tuning field."""
from __future__ import print_function

from .dryrun import _same_typed

BUFF_ID = 32943
BUFF_NAME = 'Buff_Near_MyChild'
SUPPORTED = {('buff', 'BUFF', BUFF_ID, 'ui_sort_order'): 'integer'}


class LiveAdapter(object):
    """Resolve an exact declared field and provide checked read/write/restore."""
    def __init__(self, services_api, types_module, owner_check):
        self.services_api = services_api
        self.types_module = types_module
        self.owner_check = owner_check

    def _owner(self):
        if not self.owner_check():
            raise RuntimeError('operation must run on the game thread')

    def _resolve(self, manager_name, tuning_type, tuning_id, field):
        self._owner()
        try:
            numeric_id = int(tuning_id, 16) if isinstance(tuning_id, str) else int(tuning_id)
        except Exception:
            return None, 'invalid tuning id'
        key = (manager_name, tuning_type, numeric_id, field)
        if key not in SUPPORTED:
            return None, 'exact target/field is not enabled by live policy'
        manager = self.services_api.get_instance_manager(getattr(self.types_module, tuning_type))
        if manager is None:
            return None, 'manager unavailable'
        tuning = manager.get(numeric_id)
        if tuning is None:
            return None, 'tuning not found'
        if numeric_id == BUFF_ID:
            try:
                target_name = tuning.tuning_name if type(tuning).__name__ == 'TuningBlueprint' else type(tuning).__name__
            except Exception:
                return None, 'target identity name is unavailable'
            if target_name != BUFF_NAME:
                return None, 'target identity name does not match allowlisted Buff'
        try:
            # Blueprint instances expose tuned declarations through get_tunables.
            declarations = tuning.get_tunables()
            if field not in declarations:
                return None, 'field is not declared by target'
            value = getattr(tuning, field)
        except Exception:
            return None, 'declared field is not readable'
        if type(value) is not int:
            return None, 'live value type does not match supported integer'
        return (tuning, value), None

    def read_exact(self, manager, tuning_type, tuning_id, public_attribute):
        resolved, error = self._resolve(manager, tuning_type, tuning_id, public_attribute)
        if error:
            return {'status': 'not_supported' if 'not enabled' in error else 'unknown', 'reason': error}
        return {'status': 'known', 'value': {'type': 'integer', 'value': resolved[1]}}

    def snapshot_exact(self, manager, tuning_type, tuning_id, public_attribute):
        return self.read_exact(manager, tuning_type, tuning_id, public_attribute)

    def write_exact(self, manager, tuning_type, tuning_id, public_attribute, typed_value):
        self._owner()
        expected_type = SUPPORTED.get((manager, tuning_type, int(tuning_id, 16), public_attribute))
        if expected_type != 'integer' or not isinstance(typed_value, dict) or typed_value.get('type') != 'integer':
            raise ValueError('unsupported target or exact integer value required')
        value = typed_value.get('value')
        if type(value) is not int or not 0 <= value <= 2147483647:
            raise ValueError('ui_sort_order must be a nonnegative signed 32-bit integer')
        resolved, error = self._resolve(manager, tuning_type, tuning_id, public_attribute)
        if error:
            raise ValueError(error)
        setattr(resolved[0], public_attribute, value)
        return self.read_exact(manager, tuning_type, tuning_id, public_attribute)

    def restore_exact(self, manager, tuning_type, tuning_id, public_attribute, snapshot, expected_current):
        current = self.read_exact(manager, tuning_type, tuning_id, public_attribute)
        if current.get('status') != 'known' or not _same_typed(current['value'], expected_current):
            return {'status': 'restore_drift', 'current': current}
        restored = self.write_exact(manager, tuning_type, tuning_id, public_attribute, snapshot)
        if restored.get('status') != 'known' or not _same_typed(restored['value'], snapshot):
            return {'status': 'restore_verification_failed', 'current': restored}
        return {'status': 'restored', 'value': restored['value']}
