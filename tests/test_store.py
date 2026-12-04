import unittest

from minikv.store import Store, WrongTypeError


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.store = Store(clock=self.clock)

    def test_set_get(self):
        self.store.set("a", "1")
        self.assertEqual(self.store.get("a"), "1")
        self.assertIsNone(self.store.get("missing"))

    def test_ttl_expiry(self):
        self.store.set("a", "1", ttl=10)
        self.assertEqual(self.store.ttl("a"), 10)
        self.clock.now += 11
        self.assertIsNone(self.store.get("a"))
        self.assertEqual(self.store.ttl("a"), -2)

    def test_ttl_no_expiry(self):
        self.store.set("a", "1")
        self.assertEqual(self.store.ttl("a"), -1)

    def test_set_clears_old_ttl(self):
        self.store.set("a", "1", ttl=5)
        self.store.set("a", "2")
        self.clock.now += 100
        self.assertEqual(self.store.get("a"), "2")

    def test_incr(self):
        self.assertEqual(self.store.incr("n"), 1)
        self.assertEqual(self.store.incr("n", 5), 6)
        self.assertEqual(self.store.incr("n", -2), 4)

    def test_incr_non_integer(self):
        self.store.set("n", "abc")
        with self.assertRaises(ValueError):
            self.store.incr("n")

    def test_lists(self):
        self.assertEqual(self.store.push("l", ["a", "b"]), 2)
        self.assertEqual(self.store.push("l", ["z"], left=True), 3)
        self.assertEqual(self.store.lrange("l", 0, -1), ["z", "a", "b"])
        self.assertEqual(self.store.pop("l", left=True), "z")
        self.assertEqual(self.store.pop("l", left=False), "b")
        self.assertEqual(self.store.llen("l"), 1)

    def test_empty_list_removed(self):
        self.store.push("l", ["a"])
        self.store.pop("l")
        self.assertFalse(self.store.exists("l"))

    def test_lrange_negative_indexes(self):
        self.store.push("l", ["a", "b", "c", "d"])
        self.assertEqual(self.store.lrange("l", -2, -1), ["c", "d"])
        self.assertEqual(self.store.lrange("l", 1, 2), ["b", "c"])

    def test_wrong_type(self):
        self.store.set("s", "x")
        with self.assertRaises(WrongTypeError):
            self.store.push("s", ["a"])
        self.store.push("l", ["a"])
        with self.assertRaises(WrongTypeError):
            self.store.get("l")

    def test_delete_exists(self):
        self.store.set("a", "1")
        self.store.set("b", "2")
        self.assertEqual(self.store.delete(["a", "b", "c"]), 2)
        self.assertFalse(self.store.exists("a"))

    def test_expire_existing_and_missing(self):
        self.store.set("a", "1")
        self.assertTrue(self.store.expire("a", 3))
        self.assertFalse(self.store.expire("nope", 3))
        self.clock.now += 4
        self.assertFalse(self.store.exists("a"))

    def test_keys_pattern(self):
        for k in ("user:1", "user:2", "post:1"):
            self.store.set(k, "x")
        self.assertEqual(self.store.keys("user:*"), ["user:1", "user:2"])
        self.assertEqual(len(self.store.keys()), 3)

    def test_export_import_roundtrip(self):
        self.store.set("a", "1", ttl=50)
        self.store.push("l", ["x", "y"])
        other = Store(clock=self.clock)
        other.import_state(self.store.export_state())
        self.assertEqual(other.get("a"), "1")
        self.assertEqual(other.lrange("l", 0, -1), ["x", "y"])
        self.assertEqual(other.ttl("a"), 50)


if __name__ == "__main__":
    unittest.main()
