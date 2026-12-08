"""ndjsonlines"""

import json


class NdjsonLines:
    def __init__(self):
        raise NotImplementedError

    def feed(self, chunk):
        raise NotImplementedError

    def close(self):
        raise NotImplementedError

    def cost(self):
        raise NotImplementedError
