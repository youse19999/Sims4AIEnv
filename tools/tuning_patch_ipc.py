"""Interactive external controller for the opt-in TPL localhost IPC."""
from __future__ import print_function

import os
import sys
import json
import argparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tuning_patch_library', 'host'))
from ipc_server import IpcServer


def main(argv=None):
    parser = argparse.ArgumentParser(description='Interactive authenticated localhost controller for Tuning Patch Library IPC.')
    parser.parse_args(argv)
    server = IpcServer().start()
    print('Tuning Patch Library IPC listener: 127.0.0.1:%d' % server.port)
    print('One-session token (keep private): %s' % server.token)
    print('In the game console, enter: tuning_patch_library.ipc_start %s' % server.token)
    print('Then use :status, api <JSON>, exec <Python>, or exec followed by lines and a single .')
    print('Structured API JSON: {"operation":"inspect_tuning","payload":{"manager":"buff",...}}')
    print('Use :quit to stop this listener. Game code runs with game-process privileges.')
    try:
        while True:
            try:
                line = input('tpl-ipc> ')
            except EOFError:
                break
            if line.strip() == ':quit':
                break
            if line.strip() == ':status':
                print('connected' if server.connected.is_set() else 'waiting for game')
                if server.error:
                    print('transport error: ' + server.error)
                continue
            if line.startswith('api '):
                try:
                    command = json.loads(line[4:])
                    if not isinstance(command, dict) or not isinstance(command.get('operation'), str):
                        raise ValueError('expected an object with string operation')
                    payload = command.get('payload', {})
                    if not isinstance(payload, dict):
                        raise ValueError('payload must be an object')
                    result = server.send_api(command['operation'], payload)
                    print('result: ' + json.dumps(result, ensure_ascii=False, sort_keys=True))
                except Exception as exc:
                    print('%s: %s' % (type(exc).__name__, str(exc)))
                continue
            if line.startswith('exec '):
                code = line[5:]
            elif line.strip() == 'exec':
                print('Enter Python; finish with a line containing only .')
                lines = []
                while True:
                    part = input('... ')
                    if part == '.':
                        break
                    lines.append(part)
                code = '\n'.join(lines)
            else:
                print('Use :status, api <JSON>, exec <Python>, exec, or :quit.')
                continue
            try:
                result = server.send_code(code)
                print('result: ' + __import__('json').dumps(result, ensure_ascii=False,
                                                           sort_keys=True))
            except Exception as exc:
                print('%s: %s' % (type(exc).__name__, str(exc)))
    except KeyboardInterrupt:
        print('\nstopping listener')
    finally:
        server.stop()
    return 0


if __name__ == '__main__':
    sys.exit(main())
