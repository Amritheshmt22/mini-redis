import os
import tempfile
import threading
import unittest

from minikv.client import Client, MiniKVError
from minikv.server import MiniKVServer


def start_server(snapshot=None):
    server = MiniKVServer("127.0.0.1", 0, snapshot_path=snapshot)  # port 0 = any free port
    server.start_background()
    return server, server.server_address[1]


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server, self.port = start_server()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()

    def test_roundtrip(self):
        with Client(port=self.port) as c:
            self.assertEqual(c.call("PING"), "PONG")
            self.assertEqual(c.call("SET", "name", "hello world"), "OK")
            self.assertEqual(c.call("GET", "name"), "hello world")
            self.assertIsNone(c.call("GET", "missing"))
            self.assertEqual(c.call("RPUSH", "l", "a", "b"), 2)
            self.assertEqual(c.call("LRANGE", "l", 0, -1), ["a", "b"])

    def test_error_reply_raises(self):
        with Client(port=self.port) as c:
            with self.assertRaises(MiniKVError):
                c.call("BOGUS")

    def test_many_clients_share_state(self):
        def worker():
            with Client(port=self.port) as c:
                for _ in range(50):
                    c.call("INCR", "counter")

        threads = [threading.Thread(target=worker) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        with Client(port=self.port) as c:
            self.assertEqual(c.call("GET", "counter"), "400")

    def test_inline_command(self):
        import socket
        with socket.create_connection(("127.0.0.1", self.port), timeout=3) as s:
            s.sendall(b"PING\r\n")
            self.assertEqual(s.recv(64), b"+PONG\r\n")


class SnapshotTests(unittest.TestCase):
    def test_save_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "dump.json")
            server, port = start_server(path)
            with Client(port=port) as c:
                c.call("SET", "k", "v")
                c.call("RPUSH", "l", "x", "y")
                self.assertEqual(c.call("SAVE"), "OK")
            server.shutdown()
            server.server_close()

            server2, port2 = start_server(path)
            with Client(port=port2) as c:
                self.assertEqual(c.call("GET", "k"), "v")
                self.assertEqual(c.call("LRANGE", "l", 0, -1), ["x", "y"])
            server2.shutdown()
            server2.server_close()


if __name__ == "__main__":
    unittest.main()
