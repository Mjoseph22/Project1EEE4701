"""Specification-driven cocotb-coverage bins, sampled only after scoreboard checks.

Coverage is functional evidence, not a proof. Wrap uses accepted-operation counts
since reset (external proxy), never private DUT pointer values.
"""
import os
from collections import Counter
from cocotb_coverage.coverage import CoverPoint, CoverCross, coverage_db
from crv.fifo_txn import data_patterns

WIDTH = int(os.environ.get('FIFO_WIDTH', 8))
DEPTH = int(os.environ.get('FIFO_DEPTH', 8))


def op_bin(wr, rd):
    return ('idle', 'read', 'write', 'simul')[2 * int(wr) + int(rd)]


def zone(n):
    return 'empty' if n == 0 else 'full' if n == DEPTH else 'partial'


def burst_bin(n):
    return '1' if n == 1 else '2-3' if n <= 3 else '4+'


def data_bin(v):
    for k, x in data_patterns(WIDTH).items():
        if v == x:
            return k
    return 'other'


class FifoCoverage:
    def __init__(self):
        self.points = {}
        self.crosses = []
        self.curve = []
        self.first = {}
        self.cycle = 0
        self.wp = self.rp = 0
        self.run = (None, 0)
        self.raw_bursts = {'write': Counter(), 'read': Counter()}
        self.boundaries = Counter()
        self.trace = []
        self.seen_empty = self.seen_full = False
        self.after_reset = False
        self._point('occ', list(range(DEPTH + 1)))
        self._point('op', ['idle', 'write', 'read', 'simul'])
        self.crosses.append(CoverCross('fifo.occ_op', items=['fifo.occ', 'fifo.op']))
        # Pre-state acceptance is completely specified. Impossible combinations
        # are excluded by enumerating reachable tuples, not by ignoring requests.
        legal = []
        for n in range(DEPTH + 1):
            for w in (0, 1):
                for r in (0, 1):
                    legal.append((n, op_bin(w, r), int(w and n < DEPTH), int(r and n > 0)))
        self._point('acceptance', legal)
        patterns = list(dict.fromkeys(data_patterns(WIDTH).values()))
        classes = [data_bin(v) for v in patterns]
        if 2 ** WIDTH > len(patterns):
            classes.append('other')
        self._point('data', classes)
        self._point('data_op', [(d, o) for d in classes for o in ('write', 'simul')])
        self._point('burst', [(o, b) for o in ('write', 'read') for b in ('1', '2-3', '4+')])
        self._point('wrap', ['write', 'read'])
        self._point('lifecycle', ['empty_to_full', 'full_to_empty', 'reset_recovery_write'])
        self._point('reset_occ', list(range(DEPTH + 1)))
        self._point('reset_op', ['idle', 'write', 'read', 'simul'])
        self.crosses.append(CoverCross('fifo.reset_cross', items=['fifo.reset_occ', 'fifo.reset_op']))
        self._point('security', ['reset_write_suppressed', 'empty_simul_prestate'])

    def _point(self, name, bins):
        cp = CoverPoint('fifo.' + name, xf=lambda x: x, bins=bins)
        self.points[name] = cp(lambda x: None)

    def hit(self, name, value):
        self.points[name](value)

    def close_burst(self, kind):
        k, n = self.run
        if kind == k and kind:
            self.run = (k, n + 1)
            return
        if k and n:
            self.hit('burst', (k, burst_bin(n)))
            self.raw_bursts[k][n] += 1
        self.run = (kind, 1 if kind else 0)

    def sample(self, pre_count, obs, do_wr, do_rd):
        self.cycle += 1
        op = op_bin(obs.wr_en, obs.rd_en)
        self.trace.append((obs.rst, obs.wr_en, obs.rd_en, obs.wr_data))
        if obs.rst:
            self.hit('reset_occ', pre_count)
            # Apply cross after both coverpoints are sampled.
            self.hit('reset_op', op)
            self.crosses[1](lambda: None)()
            if obs.wr_en:
                self.hit('security', 'reset_write_suppressed')
            self.wp = self.rp = 0
            self.seen_empty, self.seen_full, self.after_reset = True, False, True
            self.close_burst(None)
        else:
            if self.after_reset and do_wr:
                self.hit('lifecycle', 'reset_recovery_write')
                self.after_reset = False
            if obs.count == DEPTH and self.seen_empty:
                self.hit('lifecycle', 'empty_to_full')
                self.seen_full = True
            if obs.count == 0 and self.seen_full:
                self.hit('lifecycle', 'full_to_empty')
            self.seen_empty |= obs.count == 0
            self.hit('occ', pre_count)
            self.hit('op', op)
            self.crosses[0](lambda: None)()
            self.hit('acceptance', (pre_count, op, int(do_wr), int(do_rd)))
            if obs.wr_en and pre_count == DEPTH:
                self.boundaries['full_write_requested'] += 1
            if obs.rd_en and pre_count == 0:
                self.boundaries['empty_read_requested'] += 1
            if pre_count == 0 and op == 'simul':
                self.hit('security', 'empty_simul_prestate')
            if do_wr:
                d = data_bin(obs.wr_data)
                self.hit('data', d)
                self.hit('data_op', (d, op))
                self.wp += 1
                if self.wp % DEPTH == 0:
                    self.hit('wrap', 'write')
            if do_rd:
                self.rp += 1
                if self.rp % DEPTH == 0:
                    self.hit('wrap', 'read')
            self.close_burst(op if op in ('write', 'read') else None)
        for name, d in self.details().items():
            for key, hits in d.items():
                if hits:
                    self.first.setdefault(name + ':' + key, self.cycle)

    def details(self):
        return {k: {str(b): n for b, n in v.detailed_coverage.items()}
                for k, v in coverage_db.items()
                if k.startswith('fifo.') and hasattr(v, 'detailed_coverage')}

    def totals(self):
        bins = [n for d in self.details().values() for n in d.values()]
        return sum(n > 0 for n in bins), len(bins)

    def checkpoint(self, cycle):
        hit, total = self.totals()
        self.curve.append({'cycle': cycle, 'hit': hit, 'total': total, 'percent': 100 * hit / total})

    def closed(self):
        a, b = self.totals()
        return a == b

    def holes(self):
        return {k: [b for b, n in v.items() if not n] for k, v in self.details().items() if any(n == 0 for n in v.values())}

    def as_dict(self):
        hit, total = self.totals()
        return {'hit': hit, 'total': total, 'percent': 100 * hit / total,
                'bins': self.details(), 'holes': self.holes(), 'curve': self.curve,
                'first_hit': self.first, 'boundary_requests': dict(self.boundaries),
                'burst_lengths': {k: dict(v) for k, v in self.raw_bursts.items()}}

    def report(self):
        return f'\nCoverage {self.totals()}; holes: {self.holes()}'

    def curve_rows(self):
        return str(self.curve)

    def last_to_close(self):
        return sorted(self.first.items(), key=lambda x: x[1])[-10:]

    def export_yaml(self, path):
        coverage_db.export_to_yaml(filename=path)
