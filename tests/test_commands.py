import unittest

from minikv.commands import CommandHandler
from minikv.protocol import ErrorReply
from minikv.store import Store


class CommandTests(unittest.TestCase):
    def setUp(self):
        self.h = CommandHandler(Store())

    def run_cmd(self, line):
        return self.h.execute(line.split())

    def test_ping_echo(self):
        self.assertEqual(self.run_cmd("PING"), "PONG")
        self.assertEqual(self.run_cmd("PING hi"), "hi")
        self.assertEqual(self.run_cmd("ECHO yo"), "yo")

    def test_case_insensitive(self):
        self.run_cmd("set a 1")
        self.assertEqual(self.run_cmd("GeT a"), "1")

    def test_set_get_del(self):
        self.assertEqual(self.run_cmd("SET a 1"), "OK")
        self.assertEqual(self.run_cmd("EXISTS a"), 1)
        self.assertEqual(self.run_cmd("DEL a b"), 1)
        self.assertIsNone(self.run_cmd("GET a"))

    def test_set_with_ex(self):
        self.run_cmd("SET a 1 EX 30")
        ttl = self.run_cmd("TTL a")
        self.assertTrue(0 < ttl <= 30)

    def test_set_bad_options(self):
        self.assertIsInstance(self.run_cmd("SET a 1 EX"), ErrorReply)
        self.assertIsInstance(self.run_cmd("SET a 1 EX 0"), ErrorReply)
        self.assertIsInstance(self.run_cmd("SET a 1 ZZ 5"), ErrorReply)

    def test_counters(self):
        self.assertEqual(self.run_cmd("INCR n"), 1)
        self.assertEqual(self.run_cmd("INCRBY n 9"), 10)
        self.assertEqual(self.run_cmd("DECR n"), 9)

    def test_incr_error(self):
        self.run_cmd("SET n abc")
        self.assertIsInstance(self.run_cmd("INCR n"), ErrorReply)

    def test_list_commands(self):
        self.assertEqual(self.run_cmd("RPUSH l a b c"), 3)
        self.assertEqual(self.run_cmd("LPUSH l z"), 4)
        self.assertEqual(self.run_cmd("LRANGE l 0 -1"), ["z", "a", "b", "c"])
        self.assertEqual(self.run_cmd("LPOP l"), "z")
        self.assertEqual(self.run_cmd("RPOP l"), "c")
        self.assertEqual(self.run_cmd("LLEN l"), 2)

    def test_wrong_type_reply(self):
        self.run_cmd("SET s x")
        reply = self.run_cmd("LPUSH s a")
        self.assertIsInstance(reply, ErrorReply)
        self.assertIn("WRONGTYPE", reply)

    def test_arity_errors(self):
        self.assertIsInstance(self.run_cmd("GET"), ErrorReply)
        self.assertIsInstance(self.run_cmd("DEL"), ErrorReply)
        self.assertIsInstance(self.run_cmd("LPUSH l"), ErrorReply)

    def test_unknown_and_empty(self):
        self.assertIsInstance(self.run_cmd("NOPE"), ErrorReply)
        self.assertIsInstance(self.h.execute([]), ErrorReply)

    def test_keys_flush(self):
        self.run_cmd("SET user:1 a")
        self.run_cmd("SET user:2 b")
        self.assertEqual(self.run_cmd("KEYS user:*"), ["user:1", "user:2"])
        self.assertEqual(self.run_cmd("FLUSHALL"), "OK")
        self.assertEqual(self.run_cmd("KEYS"), [])

    def test_save_without_persistence(self):
        self.assertIsInstance(self.run_cmd("SAVE"), ErrorReply)


if __name__ == "__main__":
    unittest.main()
