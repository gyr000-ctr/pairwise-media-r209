"""Streaming NDJSON line parser.

The parser is a split-boundary-safe, single-pass line splitter:

* ``feed`` accepts arbitrary ``bytes`` chunks.  Cuts may land inside a JSON
  token, inside a multibyte UTF-8 sequence, or between ``\\r`` and ``\\n``;
  reassembly is handled by the small carry buffer.
* Every complete, non-blank line is parsed with :mod:`json` and its ``"v"``
  value (as ``float``) is returned by that ``feed`` call.
* The only retained byte storage is the current not-yet-terminated line
  (``_carry``), so buffer peak is independent of total input size.
* Each incoming byte is visited exactly once by the scanner; ``cost()``
  reports the cumulative number of scanner visits and is therefore linear
  in the number of bytes fed regardless of chunk splitting.
* ``close`` flushes a final line that has no trailing newline and is
  idempotent.
"""

import json


class NdjsonLines:
    __slots__ = ("_carry", "_cost", "_closed")

    def __init__(self):
        # Bytes of the current line that arrived in earlier chunks and have
        # not yet seen a line terminator.  This is the only buffered input.
        self._carry = bytearray()
        # Number of byte visits performed by the scanner (one per fed byte).
        self._cost = 0
        self._closed = False

    def feed(self, chunk):
        if isinstance(chunk, str) or not isinstance(
            chunk, (bytes, bytearray, memoryview)
        ):
            raise ValueError("NdjsonLines.feed() requires a bytes-like chunk")

        # A feed after close starts a new stream segment; close() remains
        # idempotent when called repeatedly without intervening feeds.
        self._closed = False

        results = []
        carry = self._carry
        seg_start = 0
        n = len(chunk)

        # Single forward scan over the NEW bytes only.  Carry bytes were
        # already scanned when they arrived and are never revisited here.
        for i in range(n):
            b = chunk[i]
            self._cost += 1
            if b == 0x0A or b == 0x0D:  # '\n' or '\r'
                # Terminator at i: the line is the carried prefix plus the
                # chunk segment [seg_start, i), excluding the terminator.
                line = bytes(carry) + bytes(chunk[seg_start:i])
                self._parse_line(line, results)
                carry.clear()
                seg_start = i + 1
                # A CRLF terminator fires here as CR then LF.  The following
                # LF yields an empty line, which _parse_line skips, exactly
                # like str.splitlines()/strip() on the whole input.

        # Whatever follows the last terminator (or the whole chunk if no
        # terminator was seen) is the prefix of the next partial line.
        carry.extend(chunk[seg_start:])
        return results

    def close(self):
        if self._closed:
            return []
        self._closed = True

        results = []
        if self._carry:
            line = bytes(self._carry)
            self._carry.clear()
            self._parse_line(line, results)
        return results

    def cost(self):
        return self._cost

    @staticmethod
    def _parse_line(line, results):
        # Match the reference pipeline: splitlines() then line.strip() and
        # json.loads(line)["v"] converted to float.  json itself tolerates
        # surrounding whitespace, and bytes input is decoded as UTF-8.
        if not line.strip():
            return
        results.append(float(json.loads(line)["v"]))
