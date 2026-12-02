from __future__ import annotations

import argparse
from offerforge.server import create_server


def main() -> int:
    p = argparse.ArgumentParser(prog="offerforge", description="OfferForge Local Studio")
    sub = p.add_subparsers(dest="cmd", required=True)
    ps = sub.add_parser("serve", help="Start local OfferForge web server")
    ps.add_argument("--host", default="127.0.0.1")
    ps.add_argument("--port", type=int, default=8092)
    args = p.parse_args()
    if args.cmd == "serve":
        srv = create_server(args.host, args.port)
        print(f"OfferForge listening on http://{args.host}:{args.port}")
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
