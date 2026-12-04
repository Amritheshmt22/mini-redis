"""A minimal blocking client for the minikv server."""

import socket

from .protocol import encode


class MiniKVError(Exception):
    pass


class Client:
    def __init__(self, host="127.0.0.1", port=6380, timeout=5.0):
        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._file = self._sock.makefile("rb")

    def call(self, *args):
        self._sock.sendall(encode([str(a) for a in args]))
        return self._read_reply()

    def _read_reply(self):
        line = self._file.readline().rstrip(b"\r\n")
        kind, payload = line[:1], line[1:]
        if kind == b"+":
            return payload.decode()
        if kind == b"-":
            raise MiniKVError(payload.decode())
        if kind == b":":
            return int(payload)
        if kind == b"$":
            size = int(payload)
            if size == -1:
                return None
            data = self._file.read(size + 2)[:-2]
            return data.decode()
        if kind == b"*":
            return [self._read_reply() for _ in range(int(payload))]
        raise MiniKVError("bad reply: %r" % line)

    def close(self):
        self._file.close()
        self._sock.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
