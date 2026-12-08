"""csvrows: streaming CSV row-shape parser.

Emits the column count of each completed row as chunks arrive, matching
whole-block parse semantics under arbitrary chunk splits.

Only three bytes are significant: '"', ',', '\n'. All are ASCII, and UTF-8
continuation bytes never alias ASCII, so scanning raw bytes is safe even
when a multi-byte character straddles a chunk boundary.

State is O(1) (current column count + in-quote flag): each byte is scanned
exactly once and nothing per-byte is retained, so cost stays at 1 scan/byte
and buffer peak stays flat regardless of input size.
"""

_QUOTE = 0x22  # "
_COMMA = 0x2C  # ,
_NEWLINE = 0x0A  # \n


class CsvRows:
    def __init__(self):
        self._cols = 1
        self._in_quotes = False
        self._cost = 0
        self._closed = False

    def feed(self, chunk):
        if isinstance(chunk, (bytearray, memoryview)):
            chunk = bytes(chunk)
        if not isinstance(chunk, bytes):
            raise ValueError("chunk must be bytes")
        rows = []
        cols = self._cols
        in_quotes = self._in_quotes
        for b in chunk:
            if b == _QUOTE:
                in_quotes = not in_quotes
            elif not in_quotes:
                if b == _COMMA:
                    cols += 1
                elif b == _NEWLINE:
                    rows.append(float(cols))
                    cols = 1
        self._cols = cols
        self._in_quotes = in_quotes
        self._cost += len(chunk)
        return rows

    def close(self):
        self._closed = True
        return []

    def cost(self):
        return self._cost
