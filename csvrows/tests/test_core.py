import json
import os
import random
import sys
import tracemalloc

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from csvrows import CsvRows


def _raises(fn, kind=Exception):
    try:
        fn()
    except kind:
        return True
    except Exception:
        return False
    return False


def _peak(data, cls):
    tracemalloc.start()
    p = cls()
    for i in range(0, len(data), 256):
        p.feed(data[i:i + 256])
    p.close()
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    return peak


def _run(chunks, cls):
    p = cls()
    out = []
    for c in chunks:
        out.extend(p.feed(c))
    p.close()
    return out


def _split(data, cuts, cls):
    parts = []
    prev = 0
    for c in cuts:
        parts.append(data[prev:c])
        prev = c
    parts.append(data[prev:])
    return _run(parts, cls)


def _ref(chunks):
    data = b"".join(chunks).decode("utf-8")
    rows = []
    field = 0
    cols = 1
    in_q = False
    i = 0
    while i < len(data):
        ch = data[i]
        if ch == '"':
            in_q = not in_q
        elif ch == "," and not in_q:
            cols += 1
        elif ch == "\n" and not in_q:
            rows.append(float(cols))
            cols = 1
        i += 1
    return rows


DATA = b'a,b\n1,2\n"x,y",z\n'
BIG = b"".join(b"%d,%d,%d\n" % (i, i + 1, i + 2) for i in range(4000))


CASES = [
    ("shape", lambda: _run([DATA], CsvRows) == _ref([DATA])),
    ("whole", lambda: _run([DATA], CsvRows) == _ref([DATA])),
    ("byte_by_byte", lambda: _split(DATA, list(range(1, len(DATA))), CsvRows) == _ref([DATA])),
    ("two_halves", lambda: _split(DATA, [len(DATA) // 2], CsvRows) == _ref([DATA])),
    ("random_splits", lambda: all(_split(DATA, sorted(random.Random(s).sample(range(1, len(DATA)), 5)), CsvRows) == _ref([DATA]) for s in range(5))),
    ("empty_chunk", lambda: _run([b"", DATA], CsvRows) == _ref([DATA])),
    ("bad_type", lambda: _raises(lambda: CsvRows().feed("x"), ValueError)),
    ("cost_budget", lambda: (lambda p: (p.feed(DATA), p.cost())[1] <= 6 * len(DATA))(CsvRows())),
    ("cost_big", lambda: (lambda p: (p.feed(BIG), p.cost())[1] <= 6 * len(BIG))(CsvRows())),
    ("mem_big", lambda: _peak(BIG, CsvRows) <= 4096),
    ("mem_small", lambda: _peak(DATA, CsvRows) <= 4096),
    ("deterministic", lambda: _run([DATA], CsvRows) == _run([DATA], CsvRows)),
    ("close_idempotent", lambda: (lambda p: (p.close(), p.close(), True)[2])(CsvRows())),
    ("special", lambda: _run([DATA[:3], DATA[3:]], CsvRows) == _ref([DATA])),
    ("tradeoff", lambda: (_split(DATA, [1, 2, 3], CsvRows) == _ref([DATA])) and (_peak(BIG, CsvRows) <= 4096)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
