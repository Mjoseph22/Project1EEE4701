"""Integration addition: deterministic mode scheduling around reused pyvsc transactions."""
from crv.fifo_txn import *


class ModeSequencer:
    def __init__(self, rng, depth, profile):
        self.rng, self.depth, self.profile = rng, depth, profile
        self.mode, self.left, self.n = MIXED, 0, 0
        self.bias_data = int(profile != 'baseline')

    def next(self, count):
        self.n += 1
        if self.profile == 'baseline':
            self.mode = HW5_FILL if count < self.depth // 2 else HW5_DRAIN
            return self.mode, 0
        if self.left == 0:
            self.mode = self.rng.choice([FILL, DRAIN, HOLD_FULL, HOLD_EMPTY,
                                         MIXED, BURST_WR, BURST_RD, IDLE])
            self.left = self.rng.choice([1, 2, 4, self.depth + 2, 3 * self.depth])
        self.left -= 1
        # Reset independent of requests, so all enable combinations remain legal.
        return self.mode, int(self.rng.randrange(100) == 0)
