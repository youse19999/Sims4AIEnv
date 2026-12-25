"""External panel entry point. Defaults to a UI; --headless supports fixtures."""
import argparse
import os
import secrets

from external_app.server import OverlayServer
from external_app.state import State


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument('--host', default='127.0.0.1')
    parser.add_argument('--port', type=int, default=47631)
    parser.add_argument('--token', default=os.environ.get('S4_OVERLAY_TOKEN'))
    parser.add_argument('--headless', action='store_true')
    parser.add_argument('--hud', action='store_true',
                        help='opt in to a transparent HUD that can follow the Sims window')
    args = parser.parse_args(argv)
    token = args.token or secrets.token_urlsafe(24)
    print('Overlay server: %s:%d; token configured.' % (args.host, args.port))
    state = State()
    server = OverlayServer(state, token, host=args.host, port=args.port)
    server.start()
    try:
        if args.headless:
            import time
            while True: time.sleep(1)
        else:
            from external_app.webview_host import run_panel
            run_panel(state, server, hud_enabled=args.hud)
    finally:
        server.stop()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
