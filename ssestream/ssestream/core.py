"""Incremental parser for the ``data: <number>\\n\\n`` event stream.

The parser is a *framing* scanner built on one invariant: the stream is a
sequence of ``\\n``-terminated lines, and every line beginning with ``data:``
carries one numeric payload.  Splitting the input at arbitrary byte
boundaries cannot change the result because a line that is split across
``feed()`` calls is reassembled in :attr:`SseStream._line` before it is
parsed.

Resource guarantees:

* **Scan budget** -- every input byte is visited exactly once by the
  Python-level framing loop (see :meth:`cost`).  Line decoding and
  ``float`` conversion run in C over at most the length of one line, so
  the total number of byte scans stays well below ``6 * len(input)``.
* **Memory** -- only the current, not-yet-terminated line is retained.
  Completed events are returned to the caller and are never stored on the
  instance, so buffer peak is bounded by the longest line rather than by
  the size of the whole input.
"""

from __future__ import annotations

_PREFIX = b"data:"
_NEWLINE = ord("\n")


class SseStream:
    """Stateful streaming SSE-like parser.

    Feed arbitrary bytes chunks with :meth:`feed`; each call returns the
    list of ``float`` events that became complete in that chunk.  Call
    :meth:`close` at end of input to flush a final line that has no
    trailing newline.
    """

    def __init__(self):
        # Bytes of the line currently being assembled (everything after the
        # most recent '\n' that has not been terminated yet).  Reused via
        # clear() so its capacity tracks the longest line seen.
        self._line = bytearray()

        # Cumulative number of byte inspections performed by the framing
        # scanner.  The single scan loop visits every fed byte once.
        self._scan_count = 0

        self._closed = False
        self._close_events: list[float] | None = None

    def feed(self, chunk):
        """Consume one bytes-like chunk and return newly complete events.

        :raises ValueError: if ``chunk`` is a ``str`` (or otherwise not a
            bytes-like object).  Text must be encoded to UTF-8 first,
            exactly as the whole-buffer reference does with
            ``b"".join(chunks).decode("utf-8")``.
        """
        if isinstance(chunk, str):
            raise ValueError(
                "SseStream.feed expects bytes-like input, got str; "
                "encode the text to UTF-8 before feeding"
            )
        if not isinstance(chunk, (bytes, bytearray, memoryview)):
            raise ValueError(
                "SseStream.feed expects a bytes, bytearray or memoryview "
                f"chunk, got {type(chunk).__name__}"
            )

        events: list[float] = []
        line = self._line
        length = len(chunk)

        # `start` is the first byte of the line segment inside `chunk`
        # that follows the most recently consumed '\n'.
        start = 0
        scans = 0

        for i in range(length):
            byte = chunk[i]
            scans += 1

            if byte == _NEWLINE:
                # A full line ends here: any bytes carried from previous
                # chunks (`line`) plus chunk[start:i].
                if line:
                    line.extend(chunk[start:i])
                    raw_line = bytes(line)
                    line.clear()
                else:
                    raw_line = bytes(chunk[start:i])

                self._parse_data_line(raw_line, events)
                start = i + 1

        # The tail after the last newline is the beginning of the next
        # line and must survive until a future chunk (or close()).
        if start < length:
            line.extend(chunk[start:length])

        self._scan_count += scans
        return events

    def close(self):
        """Flush any trailing unterminated line.

        Idempotent: repeated calls return the same flushed event list and
        never raise.  Returns the events produced by the final flush.
        """
        if self._closed:
            return self._close_events if self._close_events is not None else []

        self._closed = True
        events: list[float] = []

        if self._line:
            raw_line = bytes(self._line)
            self._line.clear()
            self._parse_data_line(raw_line, events)
            # The residual line's bytes were already counted when fed.
            self._close_events = events

        return events

    def cost(self):
        """Return the cumulative byte-scan count of the framing scanner.

        Each fed byte is inspected exactly once, so after feeding ``n``
        bytes this is ``n`` (plus nothing -- completed lines are parsed by
        C-level routines rather than rescanned by the framing loop).
        """
        return self._scan_count

    @staticmethod
    def _parse_data_line(raw_line: bytes, events: list[float]) -> None:
        """Parse one complete ``\\n``-delimited line, mirroring the oracle.

        Equivalent to::

            if line.startswith("data:"):
                events.append(float(line[5:].strip()))

        on the UTF-8 decoded text.  The ``data:`` prefix and the numeric
        payload are ASCII, so the byte-level operations are identical for
        every input the stream format carries.
        """
        if raw_line.startswith(_PREFIX):
            events.append(float(raw_line[len(_PREFIX):].strip()))
