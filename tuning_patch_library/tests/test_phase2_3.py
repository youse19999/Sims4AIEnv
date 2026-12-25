from __future__ import print_function

import json
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'src'))
from tuning_patch_library.dryrun import MappingAdapter, dry_run
from tuning_patch_library.patches import PatchError, loads
from tuning_patch_library.commands import counts_text, probe_type_text


def fixture(name):
    with open(os.path.join(ROOT, 'fixtures', name), 'r') as handle:
        return handle.read()


class PatchValidationTests(unittest.TestCase):
    def test_valid_documents(self):
        self.assertEqual(1, len(loads(fixture('patch_minimal.json'))['patches']))
        self.assertEqual(1, len(loads(fixture('patch_reference.json'))['patches']))

    def test_duplicate_json_key_rejected(self):
        with self.assertRaises(PatchError):
            loads('{"format":"a","format":"b"}')

    def test_unknown_key_rejected(self):
        raw = fixture('patch_minimal.json').replace('"version": 1,', '"version": 1, "executable": "no",')
        with self.assertRaises(PatchError):
            loads(raw)

    def test_bool_is_not_integer(self):
        raw = fixture('patch_minimal.json').replace('"type": "integer", "value": 30', '"type": "integer", "value": true')
        with self.assertRaises(PatchError):
            loads(raw)

    def test_nonfinite_rejected(self):
        with self.assertRaises(PatchError):
            loads(fixture('patch_minimal.json').replace('"value": 30', '"value": NaN'))

    def test_nested_path_rejected(self):
        raw = fixture('patch_minimal.json').replace('["duration"]', '["a", "b"]')
        with self.assertRaises(PatchError):
            loads(raw)

    def test_path_traversal_and_private_attribute_rejected(self):
        for field in ('../duration', '_hidden'):
            with self.assertRaises(PatchError):
                loads(fixture('patch_minimal.json').replace('["duration"]', json.dumps([field])))

    def test_oversized_document_rejected(self):
        with self.assertRaises(PatchError):
            loads(' ' * 65537)


class DryRunTests(unittest.TestCase):
    def test_ready_diff_and_no_mutation(self):
        doc = loads(fixture('patch_minimal.json'))
        current = {'interaction|INTERACTION|0x00000000000000a1|duration': {'type': 'integer', 'value': 30}}
        result = dry_run(doc, MappingAdapter(current))
        self.assertEqual('ready_for_review', result['plans'][0]['status'])
        self.assertFalse(result['mutations_performed'])

    def test_unknown_when_current_value_missing(self):
        result = dry_run(loads(fixture('patch_minimal.json')), MappingAdapter({}))
        self.assertEqual('unknown', result['plans'][0]['status'])

    def test_conflict_when_expected_value_differs(self):
        doc = loads(fixture('patch_minimal.json'))
        current = {'interaction|INTERACTION|0x00000000000000a1|duration': {'type': 'integer', 'value': 31}}
        self.assertEqual('conflict', dry_run(doc, MappingAdapter(current))['plans'][0]['status'])

    def test_reference_resolution_not_supported(self):
        result = dry_run(loads(fixture('patch_reference.json')), MappingAdapter({}))
        self.assertEqual('not_supported', result['plans'][0]['status'])

    def test_type_change_not_supported(self):
        doc = loads(fixture('patch_minimal.json'))
        doc['patches'][0]['value'] = {'type': 'string', 'value': '45'}
        current = {'interaction|INTERACTION|0x00000000000000a1|duration': {'type': 'integer', 'value': 30}}
        self.assertEqual('not_supported', dry_run(doc, MappingAdapter(current))['plans'][0]['status'])


class ProbeCommandTests(unittest.TestCase):
    class Key(object):
        instance = 101

    class Tuned(object):
        __name__ = 'FixtureTuning'

    class Manager(object):
        def __init__(self, entries):
            self.types = entries
        def get(self, instance):
            for key, value in self.types.items():
                if key.instance == instance:
                    return value
            return None

    class Service(object):
        def __init__(self, manager):
            self.manager = manager
        def get_instance_manager(self, resource_type):
            return self.manager

    def setUp(self):
        self.types = type('Types', (), {name: name for name in ('INTERACTION', 'STATISTIC', 'BUFF', 'TRAIT', 'SNIPPET')})
        self.manager = self.Manager({self.Key(): self.Tuned})
        self.service = self.Service(self.manager)

    def test_counts_are_compact_and_include_all_allowlisted_types(self):
        result = counts_text(self.types, self.service)
        self.assertLess(len(result), 250)
        for label in ('interaction=', 'statistic=', 'buff=', 'trait=', 'snippet='):
            self.assertIn(label, result)

    def test_probe_type_is_single_sample_and_strict_allowlist(self):
        result = probe_type_text('interaction', self.types, self.service)
        self.assertIn('TPL interaction:', result)
        self.assertIn('lookup=same', result)
        self.assertIn('unsupported type', probe_type_text('OTHER', self.types, self.service))

    def test_unavailable_count_is_explicit(self):
        class MissingService(object):
            def get_instance_manager(self, resource_type):
                raise RuntimeError()
        self.assertIn('interaction=unavailable(RuntimeError)', counts_text(self.types, MissingService()))


if __name__ == '__main__':
    unittest.main()
