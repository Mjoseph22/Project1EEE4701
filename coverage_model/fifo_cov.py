"""Functional-coverage model for the FIFO (cocotb-coverage). See vplan.md section 3.

Sampling happens once per clock, after the scoreboard has judged the cycle:
  top.occ          pre-edge count, one bin per value 0..DEPTH
  top.zone         pre-edge occupancy class: empty / near_empty / mid / near_full / full
  top.op           requested operation: idle / write / read / simul
  top.zone_x_op    cross -- every operation at every occupancy class (20 bins)
  top.data         class of wr_data on a requested write: zero / ones / alt01 / alt10 / other
  top.wr_burst     length of a run of write-only cycles: single / short / long / ge_depth
  top.rd_burst     same for read-only runs
  top.wr_slot      memory slot an accepted write landed in (0..DEPTH-1)
  top.rd_slot      memory slot an accepted read popped from (0..DEPTH-1)
  top.wr_wrap      accepted write into the last slot (pointer wrap): alone / with a read
  top.rd_wrap      accepted read from the last slot: alone / with a write
  top.reset_occ    occupancy class when a mid-traffic reset hit: empty / partial / full

No illegal or ignore bins: the spec makes every one of these legal. In
particular (full, write) and (empty, read) are the dropped-write and
ignored-read corners, which we must cover, not exclude.
Assumes DEPTH >= 4 so the five occupancy classes are distinct.
"""
import os

from cocotb_coverage.coverage import CoverCross, CoverPoint, coverage_db

WIDTH = int(os.environ.get("FIFO_WIDTH", 8))
DEPTH = int(os.environ.get("FIFO_DEPTH", 8))
MASK = (1 << WIDTH) - 1
ALT01 = sum(1 << i for i in range(0, WIDTH, 2))
ALT10 = MASK ^ ALT01

ZONES = ["empty", "near_empty", "mid", "near_full", "full"]
OPS = ["idle", "write", "read", "simul"]
DATA = ["zero", "ones", "alt01", "alt10", "other"]
BURSTS = ["single", "short", "long", "ge_depth"]
WRAPS = ["single", "simul"]
RESET_OCC = ["empty", "partial", "full"]

ITEMS = ["top.occ", "top.zone", "top.op", "top.zone_x_op", "top.data",
         "top.wr_burst", "top.rd_burst", "top.wr_slot", "top.rd_slot",
         "top.wr_wrap", "top.rd_wrap", "top.reset_occ"]


def zone(count):
    if count == 0:
        return "empty"
    if count == DEPTH:
        return "full"
    if count == 1:
        return "near_empty"
    if count == DEPTH - 1:
        return "near_full"
    return "mid"


def op_bin(wr, rd):
    return "simul" if wr and rd else "write" if wr else "read" if rd else "idle"


def data_bin(v):
    return {0: "zero", MASK: "ones", ALT01: "alt01", ALT10: "alt10"}.get(v, "other")


def burst_bin(n):
    if n == 1:
        return "single"
    if n <= DEPTH // 2:
        return "short"
    if n < DEPTH:
        return "long"
    return "ge_depth"


# Coverpoints first, the cross last -- the order cocotb-coverage expects.
@CoverPoint("top.data", xf=lambda count, op, dclass: dclass, bins=DATA)
@CoverPoint("top.occ", xf=lambda count, op, dclass: count, bins=list(range(DEPTH + 1)))
@CoverPoint("top.zone", xf=lambda count, op, dclass: zone(count), bins=ZONES)
@CoverPoint("top.op", xf=lambda count, op, dclass: op, bins=OPS)
@CoverCross("top.zone_x_op", items=["top.zone", "top.op"])
def _sample_cycle(count, op, dclass):
    pass


@CoverPoint("top.wr_burst", xf=lambda kind, n: burst_bin(n) if kind == "write" else None, bins=BURSTS)
@CoverPoint("top.rd_burst", xf=lambda kind, n: burst_bin(n) if kind == "read" else None, bins=BURSTS)
def _sample_burst(kind, n):
    pass


@CoverPoint("top.wr_slot", xf=lambda slot, simul: slot, bins=list(range(DEPTH)))
@CoverPoint("top.wr_wrap", xf=lambda slot, simul: WRAPS[simul] if slot == DEPTH - 1 else None, bins=WRAPS)
def _sample_wr_accept(slot, simul):
    pass


@CoverPoint("top.rd_slot", xf=lambda slot, simul: slot, bins=list(range(DEPTH)))
@CoverPoint("top.rd_wrap", xf=lambda slot, simul: WRAPS[simul] if slot == DEPTH - 1 else None, bins=WRAPS)
def _sample_rd_accept(slot, simul):
    pass


@CoverPoint("top.reset_occ", xf=lambda occ: occ, bins=RESET_OCC)
def _sample_reset(occ):
    pass


class FifoCoverage:
    """Turns scoreboarded cycles into coverage samples, and reports on them.

    Slots are tracked with shadow pointers advanced on *accepted* operations
    (per the model), so `top.wr_wrap` means "the write pointer wrapped on this
    edge" without peeking inside the DUT.
    """

    def __init__(self):
        self.run_kind = None
        self.run_len = 0
        self.wr_slot = 0
        self.rd_slot = 0
        self.first_hit = {}         # (item, bin) -> cycle first seen at a checkpoint
        self.curve = []             # (cycle, overall %)

    def sample(self, pre_count, obs, do_wr, do_rd):
        if obs.rst:
            _sample_reset("empty" if pre_count == 0 else "full" if pre_count == DEPTH else "partial")
            self._end_run()
            self.run_kind = None
            self.wr_slot = self.rd_slot = 0
            return
        op = op_bin(obs.wr_en, obs.rd_en)
        _sample_cycle(pre_count, op, data_bin(obs.wr_data) if obs.wr_en else None)

        kind = op if op in ("write", "read") else None
        if kind != self.run_kind:
            self._end_run()
            self.run_kind = kind
        if kind:
            self.run_len += 1

        if do_wr:
            _sample_wr_accept(self.wr_slot, int(do_rd))
            self.wr_slot = (self.wr_slot + 1) % DEPTH
        if do_rd:
            _sample_rd_accept(self.rd_slot, int(do_wr))
            self.rd_slot = (self.rd_slot + 1) % DEPTH

    def _end_run(self):
        if self.run_kind and self.run_len:
            _sample_burst(self.run_kind, self.run_len)
        self.run_len = 0

    # ------------------------------------------------------------- reporting

    @staticmethod
    def bins(item):
        return coverage_db[item].detailed_coverage

    @staticmethod
    def pct(item):
        return coverage_db[item].cover_percentage

    def totals(self):
        hit = size = 0
        for item in ITEMS:
            det = self.bins(item)
            size += len(det)
            hit += sum(1 for v in det.values() if v > 0)
        return hit, size

    def overall(self):
        hit, size = self.totals()
        return 100.0 * hit / size

    def closed(self):
        return all(self.pct(item) >= 100.0 for item in ITEMS)

    def holes(self):
        return [(item, b) for item in ITEMS for b, v in self.bins(item).items() if v == 0]

    def checkpoint(self, cycle):
        for item in ITEMS:
            for b, v in self.bins(item).items():
                if v > 0 and (item, b) not in self.first_hit:
                    self.first_hit[(item, b)] = cycle
        self.curve.append((cycle, self.overall()))

    def report(self):
        hit, size = self.totals()
        out = ["", f"  coverage model: {hit}/{size} bins = {100.0 * hit / size:.1f}%"]
        for item in ITEMS:
            det = self.bins(item)
            n = sum(1 for v in det.values() if v > 0)
            out.append(f"  {item:<15} {n:>3}/{len(det):<3} {self.pct(item):6.1f}%")
        out.append(self.grid())
        holes = self.holes()
        out.append(f"  holes ({len(holes)}): " + (", ".join(f"{i}[{b}]" for i, b in holes) or "none"))
        return "\n".join(out)

    def grid(self):
        det = self.bins("top.zone_x_op")
        hits = {}
        for key, n in det.items():
            z, o = key if isinstance(key, tuple) else tuple(
                s.strip(" '()\"") for s in str(key).split(","))
            hits[(z, o)] = n
        out = ["", "  zone \\ op    " + "".join(f"{o:>8}" for o in OPS)]
        for z in ZONES:
            out.append(f"  {z:<12}" + "".join(f"{hits.get((z, o), 0) or '-':>8}" for o in OPS))
        return "\n".join(out)

    def curve_rows(self, every=250):
        pts = [(c, p) for c, p in self.curve if c % every == 0] or self.curve
        return ("  cycle     " + "".join(f"{c:>7}" for c, _ in pts) + "\n"
                "  overall%  " + "".join(f"{p:>7.1f}" for _, p in pts))

    def last_to_close(self, n=10):
        rows = sorted(self.first_hit.items(), key=lambda kv: kv[1], reverse=True)[:n]
        return [(f"{item}[{b}]", c) for (item, b), c in rows]

    def as_dict(self):
        return {
            "overall": self.overall(),
            "items": {item: {"pct": self.pct(item),
                             "bins": {str(b): v for b, v in self.bins(item).items()}}
                      for item in ITEMS},
            "holes": [f"{i}[{b}]" for i, b in self.holes()],
            "curve": self.curve,
            "first_hit": {f"{i}[{b}]": c for (i, b), c in self.first_hit.items()},
        }

    @staticmethod
    def export_yaml(path):
        coverage_db.export_to_yaml(filename=path)
