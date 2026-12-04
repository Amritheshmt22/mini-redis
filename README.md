# mini-redis (minikv)

A small Redis-style in-memory key-value server written in pure Python (standard library only, no installs). It speaks a subset of the real Redis wire protocol (RESP), so you can talk to it with the included client or even `netcat`.

## What it does

- Stores strings and lists in memory
- Key expiry (TTL): `SET key value EX 30`, `EXPIRE`, `TTL`
- Counters: `INCR`, `DECR`, `INCRBY`
- Lists: `LPUSH`, `RPUSH`, `LPOP`, `RPOP`, `LRANGE`, `LLEN`
- Keys: `GET`, `SET`, `DEL`, `EXISTS`, `KEYS pattern`, `FLUSHALL`
- Many clients at once (one thread per connection, safe with a lock)
- `SAVE` writes a JSON snapshot; the snapshot is loaded again when the server starts

## How it works (simple explanation)

1. A client connects over TCP and sends a command, for example `SET name Amrithesh`.
2. `protocol.py` reads the bytes and turns them into a list of words. It understands the RESP format and plain text lines.
3. `commands.py` looks at the first word, finds the matching function, and runs it on the store.
4. `store.py` keeps the data in a dictionary. For every key it also remembers when it should expire. A key that is past its time is removed the next time someone touches it (lazy expiry).
5. The result goes back through `protocol.py`, which encodes it as a RESP reply (`+OK`, numbers, text, lists, errors).
6. `persistence.py` saves the whole store to a JSON file. It writes to a temporary file first and then renames it, so a crash cannot leave a broken snapshot.

## Project layout

```
minikv/
  store.py        data structures, TTL, locking
  protocol.py     RESP encoder and parser
  commands.py     command table and argument checks
  persistence.py  atomic JSON snapshots
  server.py       threaded TCP server
  client.py       small blocking client
  __main__.py     command line entry point
tests/            39 unit and integration tests
```

## Run it

```
python -m minikv --port 6380 --snapshot dump.json
```

In another terminal:

```python
from minikv.client import Client

with Client(port=6380) as c:
    c.call("SET", "name", "Amrithesh")
    print(c.call("GET", "name"))       # Amrithesh
    c.call("RPUSH", "queue", "a", "b")
    print(c.call("LRANGE", "queue", 0, -1))  # ['a', 'b']
```

Or with netcat: `printf 'PING\r\n' | nc 127.0.0.1 6380`

## Run the tests

```
python -m unittest discover -v
```

All 39 tests pass on Python 3.10. They cover the store (including expiry with a fake clock), the protocol, the commands, many clients at once, and snapshot save and reload.

## What I learned building it

- How a network protocol is parsed from a byte stream, including half-received messages
- Why shared data needs a lock when many threads touch it
- Lazy key expiry and atomic file writes

## Credits

Built as a daily practice project with AI assistance (Instinct).
