"""Strict offline patch document parsing and validation (no game access)."""
from __future__ import print_function

import json
import math
import re

MAX_DOCUMENT_BYTES = 65536
MAX_ARRAY_ITEMS = 256
MAX_STRING_LENGTH = 4096
MAX_PATCHES = 128
MAX_INT = 9223372036854775807
MIN_INT = -9223372036854775808
_ID_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$')
_RESOURCE_ID_RE = re.compile(r'^(?:0x)?[0-9A-Fa-f]{1,16}$')
_FIELD_RE = re.compile(r'^[A-Za-z_][A-Za-z0-9_]{0,127}$')
_TOP_KEYS = set(('format', 'version', 'patches'))
_PATCH_KEYS = set(('id', 'target', 'field_path', 'operation', 'expected', 'value', 'provenance', 'compatibility', 'dependencies'))
_TARGET_KEYS = set(('manager', 'tuning_type', 'tuning_id'))
_VALUE_KEYS = set(('type', 'value'))
_PROVENANCE_KEYS = set(('author', 'source', 'created'))
_COMPAT_KEYS = set(('library', 'game'))
_DEPENDENCY_KEYS = set(('patch_id', 'minimum_version'))


class PatchError(ValueError):
    pass


def _pairs_no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PatchError('duplicate JSON key: ' + key)
        result[key] = value
    return result


def _reject_constant(value):
    raise PatchError('non-finite JSON number: ' + value)


def _keys(obj, allowed, required, where):
    if not isinstance(obj, dict):
        raise PatchError(where + ' must be an object')
    unknown = set(obj) - allowed
    missing = required - set(obj)
    if unknown:
        raise PatchError(where + ' has unknown keys: ' + ','.join(sorted(unknown)))
    if missing:
        raise PatchError(where + ' missing keys: ' + ','.join(sorted(missing)))


def _bounded_tree(value, where='value', depth=0):
    if depth > 8:
        raise PatchError(where + ' nesting exceeds 8')
    if isinstance(value, str):
        if len(value) > MAX_STRING_LENGTH:
            raise PatchError(where + ' string too long')
    elif isinstance(value, list):
        if len(value) > MAX_ARRAY_ITEMS:
            raise PatchError(where + ' array too large')
        for item in value:
            _bounded_tree(item, where, depth + 1)
    elif isinstance(value, dict):
        for key, item in value.items():
            if len(key) > 128:
                raise PatchError(where + ' key too long')
            _bounded_tree(item, where, depth + 1)
    elif isinstance(value, float) and not math.isfinite(value):
        raise PatchError(where + ' must be finite')
    elif isinstance(value, int) and not isinstance(value, bool):
        if value < MIN_INT or value > MAX_INT:
            raise PatchError(where + ' integer outside signed 64-bit range')


def decode_value(declaration):
    _keys(declaration, _VALUE_KEYS, _VALUE_KEYS, 'typed value')
    kind, value = declaration['type'], declaration['value']
    if kind == 'null' and value is None:
        return {'type': kind, 'value': None}
    if kind == 'boolean' and isinstance(value, bool):
        return {'type': kind, 'value': value}
    if kind == 'integer' and isinstance(value, int) and not isinstance(value, bool):
        if value < MIN_INT or value > MAX_INT:
            raise PatchError('integer outside signed 64-bit range')
        return {'type': kind, 'value': value}
    if kind == 'number' and (isinstance(value, int) or isinstance(value, float)) and not isinstance(value, bool):
        if not math.isfinite(float(value)):
            raise PatchError('number must be finite')
        return {'type': kind, 'value': value}
    if kind == 'string' and isinstance(value, str):
        if len(value) > MAX_STRING_LENGTH:
            raise PatchError('string too long')
        return {'type': kind, 'value': value}
    if kind == 'array' and isinstance(value, list):
        if len(value) > MAX_ARRAY_ITEMS:
            raise PatchError('array too large')
        # Arrays are JSON scalar lists only; no recursive arbitrary object graphs.
        if any(isinstance(x, (dict, list)) for x in value):
            raise PatchError('array items must be scalar')
        for x in value:
            if isinstance(x, float) and not math.isfinite(x):
                raise PatchError('array number must be finite')
            if isinstance(x, int) and not isinstance(x, bool) and not MIN_INT <= x <= MAX_INT:
                raise PatchError('array integer outside signed 64-bit range')
            if isinstance(x, str) and len(x) > MAX_STRING_LENGTH:
                raise PatchError('array string too long')
        return {'type': kind, 'value': value}
    if kind == 'reference':
        _keys(value, set(('manager', 'tuning_type', 'tuning_id')), set(('manager', 'tuning_type', 'tuning_id')), 'reference')
        for key in ('manager', 'tuning_type'):
            if not isinstance(value[key], str) or not _ID_RE.match(value[key]):
                raise PatchError('reference ' + key + ' invalid')
        if not isinstance(value['tuning_id'], str) or not _RESOURCE_ID_RE.match(value['tuning_id']):
            raise PatchError('reference tuning_id must be a 64-bit hex string')
        return {'type': kind, 'value': dict(value)}
    raise PatchError('value does not match declared type: ' + str(kind))


def validate_document(document):
    _keys(document, _TOP_KEYS, _TOP_KEYS, 'document')
    if document['format'] != 'sims4-tuning-patch-library' or document['version'] != 1:
        raise PatchError('unsupported format or version')
    patches = document['patches']
    if not isinstance(patches, list) or not 1 <= len(patches) <= MAX_PATCHES:
        raise PatchError('patches must contain 1..128 entries')
    seen = set()
    for index, patch in enumerate(patches):
        where = 'patches[%d]' % index
        _keys(patch, _PATCH_KEYS, _PATCH_KEYS - set(('dependencies',)), where)
        if 'dependencies' in patch and not isinstance(patch['dependencies'], list):
            raise PatchError(where + '.dependencies must be an array')
        patch_id = patch['id']
        if not isinstance(patch_id, str) or not _ID_RE.match(patch_id):
            raise PatchError(where + '.id invalid')
        if patch_id in seen:
            raise PatchError('duplicate patch id: ' + patch_id)
        seen.add(patch_id)
        target = patch['target']
        _keys(target, _TARGET_KEYS, _TARGET_KEYS, where + '.target')
        for key in ('manager', 'tuning_type'):
            if not isinstance(target[key], str) or not _ID_RE.match(target[key]):
                raise PatchError(where + '.target.' + key + ' invalid')
        if not isinstance(target['tuning_id'], str) or not _RESOURCE_ID_RE.match(target['tuning_id']):
            raise PatchError(where + '.target.tuning_id must be a 64-bit hex string')
        if not isinstance(patch['field_path'], list) or len(patch['field_path']) != 1:
            raise PatchError(where + '.field_path must contain exactly one public attribute')
        field = patch['field_path'][0]
        if not isinstance(field, str) or not _FIELD_RE.match(field) or field.startswith('_'):
            raise PatchError(where + '.field_path attribute invalid')
        if patch['operation'] != 'replace':
            raise PatchError(where + '.operation must be replace')
        decode_value(patch['expected'])
        decode_value(patch['value'])
        _keys(patch['provenance'], _PROVENANCE_KEYS, _PROVENANCE_KEYS, where + '.provenance')
        for key in _PROVENANCE_KEYS:
            if not isinstance(patch['provenance'][key], str) or len(patch['provenance'][key]) > MAX_STRING_LENGTH:
                raise PatchError(where + '.provenance.' + key + ' invalid')
        _keys(patch['compatibility'], _COMPAT_KEYS, _COMPAT_KEYS, where + '.compatibility')
        for key in _COMPAT_KEYS:
            if not isinstance(patch['compatibility'][key], str) or len(patch['compatibility'][key]) > 128:
                raise PatchError(where + '.compatibility.' + key + ' invalid')
        dependencies = patch.get('dependencies', [])
        if len(dependencies) > MAX_PATCHES:
            raise PatchError(where + '.dependencies too large')
        for dep in dependencies:
            _keys(dep, _DEPENDENCY_KEYS, _DEPENDENCY_KEYS, where + '.dependency')
            if not isinstance(dep['patch_id'], str) or not _ID_RE.match(dep['patch_id']):
                raise PatchError(where + '.dependency.patch_id invalid')
            if not isinstance(dep['minimum_version'], str) or len(dep['minimum_version']) > 128:
                raise PatchError(where + '.dependency.minimum_version invalid')
    return document


def loads(text):
    if not isinstance(text, str) or len(text.encode('utf-8')) > MAX_DOCUMENT_BYTES:
        raise PatchError('document exceeds 65536 bytes')
    try:
        document = json.loads(text, object_pairs_hook=_pairs_no_duplicates, parse_constant=_reject_constant)
    except PatchError:
        raise
    except Exception as exc:
        raise PatchError('invalid JSON: ' + type(exc).__name__)
    _bounded_tree(document)
    return validate_document(document)
