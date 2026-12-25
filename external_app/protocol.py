"""Versioned UTF-8 NDJSON helpers shared by the external app."""
import json

PROTOCOL_VERSION = 1
MAX_FRAME_BYTES = 65536


def encode(message):
    payload = json.dumps(message, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    if len(payload) > MAX_FRAME_BYTES:
        raise ValueError('frame exceeds configured limit')
    return payload + b'\n'


def decode_line(line):
    if len(line) > MAX_FRAME_BYTES:
        raise ValueError('frame exceeds configured limit')
    message = json.loads(line.decode('utf-8'))
    if not isinstance(message, dict) or message.get('v') != PROTOCOL_VERSION:
        raise ValueError('unsupported protocol message')
    return message
