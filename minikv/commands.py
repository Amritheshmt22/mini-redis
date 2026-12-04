"""Command dispatcher: turns a parsed request into a reply."""

from .protocol import ErrorReply, SimpleString
from .store import WrongTypeError

OK = SimpleString("OK")


class CommandHandler:
    def __init__(self, store, on_save=None):
        self.store = store
        self.on_save = on_save
        self._table = {
            "PING": self.ping, "ECHO": self.echo,
            "SET": self.set, "GET": self.get,
            "DEL": self.delete, "EXISTS": self.exists,
            "INCR": self.incr, "DECR": self.decr, "INCRBY": self.incrby,
            "EXPIRE": self.expire, "TTL": self.ttl, "KEYS": self.keys,
            "LPUSH": self.lpush, "RPUSH": self.rpush,
            "LPOP": self.lpop, "RPOP": self.rpop,
            "LRANGE": self.lrange, "LLEN": self.llen,
            "FLUSHALL": self.flushall, "SAVE": self.save,
        }

    def execute(self, args):
        if not args:
            return ErrorReply("ERR empty command")
        name = args[0].upper()
        handler = self._table.get(name)
        if handler is None:
            return ErrorReply("ERR unknown command '%s'" % args[0])
        try:
            return handler(*args[1:])
        except TypeError:
            return ErrorReply("ERR wrong number of arguments for '%s'" % name.lower())
        except WrongTypeError as exc:
            return ErrorReply(str(exc))
        except ValueError as exc:
            return ErrorReply("ERR %s" % exc)

    # -- handlers ---------------------------------------------------------
    def ping(self, message=None):
        return message if message is not None else SimpleString("PONG")

    def echo(self, message):
        return message

    def set(self, key, value, *options):
        ttl = None
        opts = list(options)
        if opts:
            if len(opts) != 2 or opts[0].upper() not in ("EX", "PX"):
                return ErrorReply("ERR syntax error")
            amount = int(opts[1])
            if amount <= 0:
                return ErrorReply("ERR invalid expire time")
            ttl = amount if opts[0].upper() == "EX" else amount / 1000.0
        self.store.set(key, value, ttl)
        return OK

    def get(self, key):
        return self.store.get(key)

    def delete(self, *keys):
        if not keys:
            raise TypeError
        return self.store.delete(keys)

    def exists(self, key):
        return 1 if self.store.exists(key) else 0

    def incr(self, key):
        return self.store.incr(key, 1)

    def decr(self, key):
        return self.store.incr(key, -1)

    def incrby(self, key, amount):
        return self.store.incr(key, int(amount))

    def expire(self, key, seconds):
        return 1 if self.store.expire(key, int(seconds)) else 0

    def ttl(self, key):
        return self.store.ttl(key)

    def keys(self, pattern="*"):
        return self.store.keys(pattern)

    def lpush(self, key, *values):
        if not values:
            raise TypeError
        return self.store.push(key, values, left=True)

    def rpush(self, key, *values):
        if not values:
            raise TypeError
        return self.store.push(key, values, left=False)

    def lpop(self, key):
        return self.store.pop(key, left=True)

    def rpop(self, key):
        return self.store.pop(key, left=False)

    def lrange(self, key, start, stop):
        return self.store.lrange(key, int(start), int(stop))

    def llen(self, key):
        return self.store.llen(key)

    def flushall(self):
        self.store.flush()
        return OK

    def save(self):
        if self.on_save is None:
            return ErrorReply("ERR persistence is not configured")
        self.on_save()
        return OK
