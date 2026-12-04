"""A tiny subset of the Redis RESP wire protocol.

Requests are RESP arrays of bulk strings, or plain "inline" text lines
(handy for telnet/netcat). Replies are encoded as RESP.
"""


class ProtocolError(Exception):
    pass


class SimpleString(str):
    """Marks a reply that must be sent as +OK style simple string."""


class ErrorReply(str):
    """Marks a reply that must be sent as an error."""


def encode(value):
    if value is None:
        return b"$-1\r\n"
    if isinstance(value, ErrorReply):
        return b"-" + str(value).encode() + b"\r\n"
    if isinstance(value, SimpleString):
        return b"+" + str(value).encode() + b"\r\n"
    if isinstance(value, bool):
        return b":" + (b"1" if value else b"0") + b"\r\n"
    if isinstance(value, int):
        return b":" + str(value).encode() + b"\r\n"
    if isinstance(value, (list, tuple)):
        return b"*" + str(len(value)).encode() + b"\r\n" + b"".join(encode(v) for v in value)
    data = str(value).encode()
    return b"$" + str(len(data)).encode() + b"\r\n" + data + b"\r\n"


def parse_request(buffer):
    """Parse one request from bytes.

    Returns (list_of_str_arguments, bytes_consumed), or (None, 0) if the
    buffer does not yet hold a full request.
    """
    if not buffer:
        return None, 0
    if buffer[:1] == b"*":
        return _parse_array(buffer)
    end = buffer.find(b"\n")
    if end == -1:
        return None, 0
    line = buffer[:end].decode(errors="replace").strip()
    return line.split(), end + 1


def _read_line(buffer, pos):
    end = buffer.find(b"\r\n", pos)
    if end == -1:
        return None, pos
    return buffer[pos:end], end + 2


def _parse_array(buffer):
    line, pos = _read_line(buffer, 0)
    if line is None:
        return None, 0
    try:
        count = int(line[1:])
    except ValueError:
        raise ProtocolError("invalid array length")
    args = []
    for _ in range(count):
        header, pos = _read_line(buffer, pos)
        if header is None:
            return None, 0
        if header[:1] != b"$":
            raise ProtocolError("expected bulk string")
        try:
            size = int(header[1:])
        except ValueError:
            raise ProtocolError("invalid bulk length")
        if len(buffer) < pos + size + 2:
            return None, 0
        args.append(buffer[pos:pos + size].decode(errors="replace"))
        pos += size + 2
    return args, pos
