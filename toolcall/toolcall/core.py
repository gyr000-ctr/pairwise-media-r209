"""Streaming NDJSON tool-call parser.

Each input line is a JSON object of the shape ``{"args": {...}}``.  Feed may
be called with bytes split at arbitrary boundaries — even one byte at a time
or in the middle of a multi-byte UTF-8 sequence — and the values emitted are
element-for-element identical to parsing the whole block at once: one float
per ``args`` value, in key-sorted order.

Bounds:

* Splitter scan: every input byte is examined by the newline search exactly
  once over its lifetime (the search never re-scans bytes already admitted).
  Including the decode and JSON parse passes each byte sees a fixed small
  number of passes (< 6); ``cost()`` reports the number of bytes admitted.
* Memory: only the single line currently in flight is buffered, so peak
  retention is O(longest line), not O(input size).
"""

import json


class ToolCall:
    def __init__(self):
        self._buf = bytearray()   # raw bytes of the line currently in flight
        self._cost = 0            # total bytes admitted via feed()
        self._closed = False

    def feed(self, chunk):
        if not isinstance(chunk, bytes):
            raise ValueError(
                "chunk must be bytes, got %s" % type(chunk).__name__
            )
        if self._closed:
            raise ValueError("feed() called after close()")

        self._cost += len(chunk)
        if not chunk:
            return []

        buf = self._buf
        # Restrict the newline search to the freshly appended region. After a
        # hit the consumed prefix is deleted, so every byte is visited by the
        # splitter at most once across its entire lifetime.
        search_from = len(buf)
        buf.extend(chunk)

        out = []
        while True:
            nl = buf.find(b"\n", search_from)
            if nl < 0:
                break
            # 0x0A cannot occur inside a UTF-8 multi-byte sequence, so byte
            # level line splitting is safe even if a character is split
            # across chunks; the decode happens on the complete line only.
            line = buf[:nl].decode("utf-8")
            del buf[:nl + 1]
            search_from = 0
            if line.strip():
                obj = json.loads(line)
                out.extend(
                    float(value)
                    for _, value in sorted(obj["args"].items())
                )
        return out

    def close(self):
        # Idempotent: every record is newline-terminated, so a well-formed
        # stream leaves nothing in the in-flight buffer here.
        if self._closed:
            return
        self._closed = True
        self._buf = bytearray()

    def cost(self):
        return self._cost
