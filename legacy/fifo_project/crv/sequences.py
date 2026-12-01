"""Mode sequencer: decides, cycle by cycle, which mode FifoTxn is randomized in.

The transaction shapes one cycle; the sequencer shapes the run. It works in
phases: each phase is one mode for a random number of cycles, and FILL / DRAIN
end early when they reach their boundary. The next mode is drawn from a table
keyed on where the occupancy is, so the run keeps returning to full and empty
and then *stays* there for a while (HOLD_*), hammers them (BURST_*), or
churns through them (MIXED).

Mid-traffic reset is legal at any time (spec rule 1, synchronous). It is
issued here, not in FifoTxn, because it is not part of a data transfer: with
probability RESET_PCT a phase boundary becomes a reset cycle. Phases end at
full, at empty and mid-range, so resets land in all three occupancy classes.

Profiles:
  closure   the Project 1 stimulus (default)
  baseline  the HW5 shaping (HW5_FILL / HW5_DRAIN switched at the boundaries,
            3% random reversal, unbiased data, no reset) -- the "before" run
            for the convergence argument
"""
from crv.fifo_txn import (FILL, DRAIN, HOLD_FULL, HOLD_EMPTY, MIXED, BURST_WR,
                          BURST_RD, IDLE, HW5_FILL, HW5_DRAIN)

RESET_PCT = 12

# Next-mode weights, by where the occupancy is when a phase ends.
NEXT_AT_FULL = {HOLD_FULL: 3, DRAIN: 3, BURST_RD: 2, MIXED: 2, BURST_WR: 1, IDLE: 1}
NEXT_AT_EMPTY = {HOLD_EMPTY: 3, FILL: 3, BURST_WR: 2, MIXED: 2, BURST_RD: 1, IDLE: 1}
NEXT_MID = {FILL: 3, DRAIN: 3, MIXED: 2, BURST_WR: 1, BURST_RD: 1, IDLE: 1}


class ModeSequencer:
    def __init__(self, rng, depth, profile="closure"):
        assert profile in ("closure", "baseline"), profile
        self.rng = rng
        self.depth = depth
        self.profile = profile
        self.mode = FILL if profile == "closure" else HW5_FILL
        self.left = self._length(self.mode)
        self.phases = 0

    @property
    def bias_data(self):
        return 1 if self.profile == "closure" else 0

    def next(self, count):
        """Return (mode, reset) for the coming cycle, given the pre-edge count."""
        if self.profile == "baseline":
            return self._next_baseline(count), 0

        done = (self.left <= 0
                or (self.mode == FILL and count == self.depth)
                or (self.mode == DRAIN and count == 0))
        reset = 0
        if done:
            self.phases += 1
            reset = int(self.rng.randrange(100) < RESET_PCT)
            post = 0 if reset else count
            table = NEXT_AT_FULL if post == self.depth else NEXT_AT_EMPTY if post == 0 else NEXT_MID
            self.mode = self._pick(table)
            self.left = self._length(self.mode)
        self.left -= 1
        return self.mode, reset

    def _next_baseline(self, count):
        if count == self.depth:
            self.mode = HW5_DRAIN
        elif count == 0:
            self.mode = HW5_FILL
        elif self.rng.random() < 0.03:
            self.mode = HW5_DRAIN if self.mode == HW5_FILL else HW5_FILL
        return self.mode

    def _pick(self, table):
        modes, weights = zip(*table.items())
        return self.rng.choices(modes, weights=weights)[0]

    def _length(self, mode):
        d, r = self.depth, self.rng
        if mode in (FILL, DRAIN):
            return 6 * d                       # usually ends earlier, at the boundary
        if mode in (HOLD_FULL, HOLD_EMPTY):
            return r.randint(d, 3 * d)
        if mode == MIXED:
            return r.randint(2 * d, 6 * d)
        if mode in (BURST_WR, BURST_RD):
            return r.randint(d // 2 + 1, 2 * d)    # spans the "long" bin as well as >= DEPTH
        if mode == IDLE:
            return r.randint(2, 8)
        return 10 ** 9                         # baseline modes: switched by occupancy
