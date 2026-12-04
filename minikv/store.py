"""In-memory data store with strings, lists, counters and key expiry (TTL)."""

import fnmatch
import threading
import time


class WrongTypeError(Exception):
    """Raised when a command is used on a key holding a different type."""


class Store:
    def __init__(self, clock=time.time):
        self._data = {}      # key -> (type_name, value)
        self._expires = {}   # key -> absolute expiry time
        self._clock = clock
        self._lock = threading.RLock()

    # -- internal helpers -------------------------------------------------
    def _purge_if_expired(self, key):
        deadline = self._expires.get(key)
        if deadline is not None and deadline <= self._clock():
            self._data.pop(key, None)
            self._expires.pop(key, None)

    def _get_typed(self, key, type_name):
        self._purge_if_expired(key)
        entry = self._data.get(key)
        if entry is None:
            return None
        if entry[0] != type_name:
            raise WrongTypeError("WRONGTYPE operation against a key holding the wrong kind of value")
        return entry[1]

    # -- strings ----------------------------------------------------------
    def set(self, key, value, ttl=None):
        with self._lock:
            self._data[key] = ("string", value)
            self._expires.pop(key, None)
            if ttl is not None:
                self._expires[key] = self._clock() + ttl

    def get(self, key):
        with self._lock:
            return self._get_typed(key, "string")

    def incr(self, key, amount=1):
        with self._lock:
            current = self._get_typed(key, "string")
            try:
                number = int(current) if current is not None else 0
            except ValueError:
                raise ValueError("value is not an integer")
            number += amount
            keep = self._expires.get(key)
            self._data[key] = ("string", str(number))
            if keep is not None:
                self._expires[key] = keep
            return number

    # -- lists ------------------------------------------------------------
    def push(self, key, values, left=False):
        with self._lock:
            items = self._get_typed(key, "list")
            if items is None:
                items = []
                self._data[key] = ("list", items)
            for v in values:
                if left:
                    items.insert(0, v)
                else:
                    items.append(v)
            return len(items)

    def pop(self, key, left=True):
        with self._lock:
            items = self._get_typed(key, "list")
            if not items:
                return None
            value = items.pop(0) if left else items.pop()
            if not items:
                self.delete([key])
            return value

    def lrange(self, key, start, stop):
        with self._lock:
            items = self._get_typed(key, "list") or []
            n = len(items)
            if start < 0:
                start = max(n + start, 0)
            if stop < 0:
                stop = n + stop
            return list(items[start:stop + 1])

    def llen(self, key):
        with self._lock:
            return len(self._get_typed(key, "list") or [])

    # -- keys -------------------------------------------------------------
    def delete(self, keys):
        with self._lock:
            removed = 0
            for key in keys:
                self._purge_if_expired(key)
                if key in self._data:
                    del self._data[key]
                    self._expires.pop(key, None)
                    removed += 1
            return removed

    def exists(self, key):
        with self._lock:
            self._purge_if_expired(key)
            return key in self._data

    def expire(self, key, seconds):
        with self._lock:
            if not self.exists(key):
                return False
            self._expires[key] = self._clock() + seconds
            return True

    def ttl(self, key):
        """Seconds left, -1 if no expiry, -2 if the key does not exist."""
        with self._lock:
            if not self.exists(key):
                return -2
            deadline = self._expires.get(key)
            if deadline is None:
                return -1
            return max(int(round(deadline - self._clock())), 0)

    def keys(self, pattern="*"):
        with self._lock:
            for key in list(self._data):
                self._purge_if_expired(key)
            return sorted(k for k in self._data if fnmatch.fnmatch(k, pattern))

    def flush(self):
        with self._lock:
            self._data.clear()
            self._expires.clear()

    # -- snapshots --------------------------------------------------------
    def export_state(self):
        with self._lock:
            for key in list(self._data):
                self._purge_if_expired(key)
            return {
                "data": {k: [t, v] for k, (t, v) in self._data.items()},
                "expires": dict(self._expires),
            }

    def import_state(self, state):
        with self._lock:
            self._data = {k: (t, v) for k, (t, v) in state.get("data", {}).items()}
            self._expires = {k: float(v) for k, v in state.get("expires", {}).items()}
