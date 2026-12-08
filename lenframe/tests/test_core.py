import json
import os
import random
import sys
import tracemalloc

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lenframe import LenFrame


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
    data = b"".join(chunks)
    out = []
    i = 0
    while i < len(data):
        n = data[i]
        i += 1
        out.append(float(sum(data[i:i + n])))
        i += n
    return out


DATA = bytes([2, 1, 2]) + bytes([1, 5]) + bytes([3, 1, 1, 1])
BIG = b"".join(bytes([4]) + bytes([i % 7] * 4) for i in range(8000))


CASES = [
    ("shape", lambda: _run([DATA], LenFrame) == _ref([DATA])),
    ("whole", lambda: _run([DATA], LenFrame) == _ref([DATA])),
    ("byte_by_byte", lambda: _split(DATA, list(range(1, len(DATA))), LenFrame) == _ref([DATA])),
    ("two_halves", lambda: _split(DATA, [len(DATA) // 2], LenFrame) == _ref([DATA])),
    ("random_splits", lambda: all(_split(DATA, sorted(random.Random(s).sample(range(1, len(DATA)), 5)), LenFrame) == _ref([DATA]) for s in range(5))),
    ("empty_chunk", lambda: _run([b"", DATA], LenFrame) == _ref([DATA])),
    ("bad_type", lambda: _raises(lambda: LenFrame().feed("x"), ValueError)),
    ("cost_budget", lambda: (lambda p: (p.feed(DATA), p.cost())[1] <= 6 * len(DATA))(LenFrame())),
    ("cost_big", lambda: (lambda p: (p.feed(BIG), p.cost())[1] <= 6 * len(BIG))(LenFrame())),
    ("mem_big", lambda: _peak(BIG, LenFrame) <= 4096),
    ("mem_small", lambda: _peak(DATA, LenFrame) <= 4096),
    ("deterministic", lambda: _run([DATA], LenFrame) == _run([DATA], LenFrame)),
    ("close_idempotent", lambda: (lambda p: (p.close(), p.close(), True)[2])(LenFrame())),
    ("special", lambda: _run([DATA[:3], DATA[3:]], LenFrame) == _ref([DATA])),
    ("tradeoff", lambda: (_split(DATA, [1, 2, 3], LenFrame) == _ref([DATA])) and (_peak(BIG, LenFrame) <= 4096)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
