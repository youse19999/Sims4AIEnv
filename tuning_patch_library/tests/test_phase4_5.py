from __future__ import print_function

import copy
import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from tuning_patch_library.runtime import install_patch, uninstall_patch
from tuning_patch_library.runtime_adapter import BUFF_ID, LiveAdapter
from tuning_patch_library.patches import loads


def document(patches=None):
    p = {'id': 'test.buff-order', 'target': {'manager': 'buff', 'tuning_type': 'BUFF',
         'tuning_id': '0x00000000000080AF'}, 'field_path': ['ui_sort_order'],
         'operation': 'replace', 'expected': {'type': 'integer', 'value': 1},
         'value': {'type': 'integer', 'value': 2},
         'provenance': {'author': 'fixture', 'source': 'synthetic', 'created': 'test'},
         'compatibility': {'library': 'test', 'game': 'unknown'}, 'dependencies': []}
    return {'format': 'sims4-tuning-patch-library', 'version': 1,
            'patches': patches if patches is not None else [p]}


class FixtureAdapter(object):
    def __init__(self, value=1):
        self.value, self.fail_write, self.fail_restore = value, False, False
    def read_exact(self, manager, tuning_type, tuning_id, field):
        return {'status': 'known', 'value': {'type': 'integer', 'value': self.value}}
    def write_exact(self, manager, tuning_type, tuning_id, field, value):
        if self.fail_write:
            self.fail_write = False
            self.value = 99
            return {'status': 'known', 'value': {'type': 'integer', 'value': 99}}
        self.value = value['value']
        return self.read_exact(manager, tuning_type, tuning_id, field)
    def restore_exact(self, manager, tuning_type, tuning_id, field, snapshot, expected):
        if self.fail_restore:
            return {'status': 'restore_drift'}
        if self.value != expected['value']:
            return {'status': 'restore_drift'}
        self.value = snapshot['value']
        return {'status': 'restored', 'value': snapshot}


class RuntimeTests(unittest.TestCase):
    def test_import_does_not_auto_apply_or_register_a_patch(self):
        from tuning_patch_library import runtime
        self.assertEqual({}, runtime._installed)

    def test_install_and_uninstall_roundtrip(self):
        adapter, state = FixtureAdapter(), {}
        self.assertEqual('installed', install_patch(document(), adapter, state)['status'])
        self.assertEqual(2, adapter.value)
        self.assertEqual('uninstalled', uninstall_patch(document(), adapter, state)['status'])
        self.assertEqual(1, adapter.value)

    def test_expected_conflict_does_not_write(self):
        adapter = FixtureAdapter(3)
        with self.assertRaises(ValueError):
            install_patch(document(), adapter, {})
        self.assertEqual(3, adapter.value)

    def test_verification_failure_attempts_guarded_rollback(self):
        adapter = FixtureAdapter()
        adapter.fail_write = True
        result = install_patch(document(), adapter, {})
        self.assertEqual('failed', result['status'])
        self.assertEqual('restore_drift', result['rollback'][0]['status'])
        self.assertEqual(99, adapter.value)

    def test_uninstall_refuses_restore_drift(self):
        adapter, state = FixtureAdapter(), {}
        install_patch(document(), adapter, state)
        adapter.value = 7
        with self.assertRaisesRegex(ValueError, 'restore drift'):
            uninstall_patch(document(), adapter, state)
        self.assertEqual(7, adapter.value)

    def test_duplicate_target_and_patch_id_rejected(self):
        p = document()['patches'][0]
        other = copy.deepcopy(p)
        other['id'] = 'test.other'
        with self.assertRaisesRegex(ValueError, 'duplicate target'):
            install_patch(document([p, other]), FixtureAdapter(), {})
        state = {'test.buff-order': {'content': 'different'}}
        with self.assertRaisesRegex(ValueError, 'different content'):
            install_patch(document(), FixtureAdapter(), state)

    def test_separate_document_cannot_claim_installed_target(self):
        state, adapter = {}, FixtureAdapter()
        first = document()
        install_patch(first, adapter, state)
        second = copy.deepcopy(first); second['patches'][0]['id'] = 'test.second'
        with self.assertRaisesRegex(ValueError, 'already claimed'):
            install_patch(second, adapter, state)
        self.assertEqual(2, adapter.value)

    def test_dependency_cannot_be_uninstalled_while_dependent_remains(self):
        state, adapter = {}, FixtureAdapter()
        parent = document(); install_patch(parent, adapter, state)
        child = copy.deepcopy(parent); child['patches'][0]['id'] = 'test.child'
        child['patches'][0]['target']['tuning_id'] = '0x80B0'
        child['patches'][0]['dependencies'] = [{'patch_id': 'test.buff-order', 'minimum_version': '1'}]
        # install child with a matching independent fixture state
        class TwoAdapter(FixtureAdapter):
            def read_exact(self, manager, tuning_type, tuning_id, field):
                return {'status': 'known', 'value': {'type': 'integer', 'value': 1 if tuning_id.endswith('AF') else 1}}
            def write_exact(self, manager, tuning_type, tuning_id, field, value): return {'status':'known','value':value}
            def restore_exact(self, manager, tuning_type, tuning_id, field, snapshot, expected): return {'status':'restored','value':snapshot}
        state['test.child'] = {'content': json.dumps(child['patches'][0], sort_keys=True, separators=(',', ':')), 'target_key': ('buff','BUFF','0x80b0','ui_sort_order'), 'snapshot': {'type':'integer','value':1}, 'installed': {'type':'integer','value':2}}
        with self.assertRaisesRegex(ValueError, 'still required'):
            uninstall_patch(parent, adapter, state)

    def test_dependency_cycle_and_unresolved_dependency_rejected(self):
        p = document()['patches'][0]
        p['dependencies'] = [{'patch_id': 'missing', 'minimum_version': '1'}]
        with self.assertRaisesRegex(ValueError, 'unresolved dependency'):
            install_patch(document([p]), FixtureAdapter(), {})
        p['dependencies'] = [{'patch_id': p['id'], 'minimum_version': '1'}]
        with self.assertRaisesRegex(ValueError, 'dependency cycle'):
            install_patch(document([p]), FixtureAdapter(), {})

    def test_integer_type_and_bounds(self):
        FakeTuning = type('Buff_Near_MyChild', (), {'__init__': lambda self, value=1: setattr(self, 'ui_sort_order', value), 'get_tunables': lambda self: {'ui_sort_order': object()}})
        class Manager(object):
            def __init__(self): self.value = FakeTuning()
            def get(self, key): return self.value if key == BUFF_ID else None
        class Services(object):
            def __init__(self): self.manager = Manager()
            def get_instance_manager(self, kind): return self.manager
        types = type('Types', (), {'BUFF': object()})
        adapter = LiveAdapter(Services(), types, lambda: True)
        with self.assertRaisesRegex(ValueError, 'nonnegative'):
            adapter.write_exact('buff', 'BUFF', '0x80AF', 'ui_sort_order', {'type': 'integer', 'value': -1})
        with self.assertRaisesRegex(ValueError, 'integer value required'):
            adapter.write_exact('buff', 'BUFF', '0x80AF', 'ui_sort_order', {'type': 'number', 'value': 2})
        self.assertEqual('not_supported', adapter.read_exact('buff', 'BUFF', '0x80AF', 'visible')['status'])
        self.assertEqual('not_supported', adapter.read_exact('buff', 'BUFF', '0x80B0', 'ui_sort_order')['status'])

    def test_thread_ownership_is_enforced(self):
        adapter = LiveAdapter(None, None, lambda: False)
        with self.assertRaisesRegex(RuntimeError, 'game thread'):
            adapter.read_exact('buff', 'BUFF', '0x80AF', 'ui_sort_order')


if __name__ == '__main__':
    unittest.main()
