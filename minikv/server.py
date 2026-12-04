"""Threaded TCP server that speaks the RESP subset."""

import socketserver
import threading

from .commands import CommandHandler
from .persistence import load_snapshot, save_snapshot
from .protocol import ErrorReply, ProtocolError, SimpleString, encode, parse_request
from .store import Store


class _ClientHandler(socketserver.BaseRequestHandler):
    def handle(self):
        commands = self.server.commands
        buffer = b""
        while True:
            try:
                chunk = self.request.recv(4096)
            except OSError:
                return
            if not chunk:
                return
            buffer += chunk
            while buffer:
                try:
                    args, used = parse_request(buffer)
                except ProtocolError as exc:
                    self.request.sendall(encode(ErrorReply("ERR protocol error: %s" % exc)))
                    return
                if args is None:
                    break
                buffer = buffer[used:]
                if args and args[0].upper() == "QUIT":
                    self.request.sendall(encode(SimpleString("OK")))
                    return
                self.request.sendall(encode(commands.execute(args)))


class MiniKVServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self, host="127.0.0.1", port=6380, snapshot_path=None, store=None):
        super().__init__((host, port), _ClientHandler)
        self.store = store or Store()
        self.snapshot_path = snapshot_path
        if snapshot_path:
            load_snapshot(self.store, snapshot_path)
        self.commands = CommandHandler(self.store, on_save=self.save if snapshot_path else None)

    def save(self):
        if self.snapshot_path:
            save_snapshot(self.store, self.snapshot_path)

    def start_background(self):
        thread = threading.Thread(target=self.serve_forever, daemon=True)
        thread.start()
        return thread

    def shutdown_and_save(self):
        self.shutdown()
        self.save()
        self.server_close()
