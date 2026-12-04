import unittest

from minikv.protocol import ErrorReply, ProtocolError, SimpleString, encode, parse_request


class ProtocolTests(unittest.TestCase):
    def test_encode_types(self):
        self.assertEqual(encode(None), b"$-1\r\n")
        self.assertEqual(encode(SimpleString("OK")), b"+OK\r\n")
        self.assertEqual(encode(ErrorReply("ERR bad")), b"-ERR bad\r\n")
        self.assertEqual(encode(42), b":42\r\n")
        self.assertEqual(encode("hey"), b"$3\r\nhey\r\n")
        self.assertEqual(encode(["a", 1]), b"*2\r\n$1\r\na\r\n:1\r\n")

    def test_parse_array(self):
        raw = b"*2\r\n$3\r\nGET\r\n$1\r\nk\r\n"
        self.assertEqual(parse_request(raw), (["GET", "k"], len(raw)))

    def test_parse_incomplete(self):
        self.assertEqual(parse_request(b"*2\r\n$3\r\nGE"), (None, 0))
        self.assertEqual(parse_request(b"PING"), (None, 0))
        self.assertEqual(parse_request(b""), (None, 0))

    def test_parse_inline(self):
        self.assertEqual(parse_request(b"SET a 1\r\n"), (["SET", "a", "1"], 9))

    def test_parse_two_requests_in_buffer(self):
        raw = b"PING\r\nPING\r\n"
        args, used = parse_request(raw)
        self.assertEqual(args, ["PING"])
        self.assertEqual(parse_request(raw[used:])[0], ["PING"])

    def test_bad_array(self):
        with self.assertRaises(ProtocolError):
            parse_request(b"*x\r\n")
        with self.assertRaises(ProtocolError):
            parse_request(b"*1\r\n+oops\r\n")

    def test_roundtrip_with_spaces(self):
        raw = encode(["SET", "k", "hello world"])
        self.assertEqual(parse_request(raw)[0], ["SET", "k", "hello world"])


if __name__ == "__main__":
    unittest.main()
