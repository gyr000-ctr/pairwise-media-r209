"""Streaming decoder for one-byte-length-prefixed frames.

Wire format (identical semantics to the whole-block reference parse)::

    [n][n payload bytes]            # n is a single byte in 0..255

Each complete frame yields ``float(sum(payload))``.

The decoder keeps only the unfinished tail of the byte stream: at most one
partial frame (its length byte plus fewer than ``n`` payload bytes, i.e.
<= 255 bytes).  Every frame that is fully present is consumed immediately,
so the buffered footprint is bounded by the maximum frame size and is
independent of the total input size.  Because parsing is driven purely by
the length prefix and never by chunk boundaries, every possible split of the
input yields the same frame sequence as one contiguous parse.
"""


class LenFrame:
    __slots__ = ("_buf", "_cost", "_closed")

    def __init__(self):
        # Unconsumed bytes: always the trailing partial frame of the stream.
        self._buf = bytearray()
        # Number of byte inspections accumulated across all feeds.
        self._cost = 0
        self._closed = False

    def feed(self, chunk):
        """Append a bytes-like ``chunk`` and return the frames completed now.

        The return value is a list of ``float`` payload sums, one per frame
        whose full length-prefixed body is available after appending.  A
        ``str`` chunk is rejected with ``ValueError`` (the wire is bytes).
        """
        if isinstance(chunk, str):
            raise ValueError("chunk must be bytes, bytearray or memoryview, "
                             "not str")
        if self._closed:
            raise ValueError("cannot feed a closed LenFrame")

        self._buf.extend(chunk)

        frames = []
        buf = self._buf
        scans = self._cost

        # Drain every frame that is fully present.  The loop stops at the
        # first incomplete trailing frame, which stays in ``buf`` for the
        # next feed.
        while buf:
            n = buf[0]
            scans += 1  # inspect the length byte once per parse attempt
            frame_size = n + 1
            if len(buf) < frame_size:
                # Length known but the payload has not fully arrived yet.
                break

            payload = buf[1:frame_size]
            scans += n  # each payload byte is summed exactly once
            frames.append(float(sum(payload)))

            # Drop the consumed frame; the remaining tail shifts to front.
            del buf[:frame_size]

        self._cost = scans
        return frames

    def close(self):
        """Mark the stream finished and flush a possible trailing fragment.

        Idempotent.  A trailing partial frame is decoded with exactly the
        whole-block rule: take the length byte and sum whatever payload
        bytes are present (the reference slice simply stops at EOF).
        Returns the list of frames emitted by this finalization (empty when
        the stream ended on a frame boundary).
        """
        if self._closed:
            return []
        self._closed = True

        frames = []
        buf = self._buf
        if buf:
            n = buf[0]
            self._cost += 1
            payload = buf[1:1 + n]
            self._cost += len(payload)
            frames.append(float(sum(payload)))
            del buf[:]
        return frames

    def cost(self):
        """Cumulative count of byte inspections performed by this decoder."""
        return self._cost
