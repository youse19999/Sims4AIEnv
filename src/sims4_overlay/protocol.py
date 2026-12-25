"""Small Python 3.7-compatible NDJSON codec for the game worker."""
import json

VERSION = 1
MAX_FRAME = 65536


def encode(message):
    raw = json.dumps(message, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    if len(raw) > MAX_FRAME:
        raise ValueError('frame too large')
    return raw + b'\n'


def decode(line):
    if len(line) > MAX_FRAME:
        raise ValueError('frame too large')
    message = json.loads(line.decode('utf-8'))
    if not isinstance(message, dict) or message.get('v') != VERSION:
        raise ValueError('unsupported protocol')
    return message
