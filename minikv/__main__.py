"""Run the server: python -m minikv --port 6380 --snapshot dump.json"""

import argparse

from .server import MiniKVServer


def main():
    parser = argparse.ArgumentParser(description="minikv: a tiny Redis-style server")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=6380)
    parser.add_argument("--snapshot", default=None, help="JSON file used by SAVE and loaded on start")
    args = parser.parse_args()

    server = MiniKVServer(args.host, args.port, args.snapshot)
    print("minikv listening on %s:%d" % (args.host, args.port))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nshutting down")
    finally:
        server.save()
        server.server_close()


if __name__ == "__main__":
    main()
