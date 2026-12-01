"""Functional-coverage model for the RV32I core (cocotb-coverage).

Sampled once per retired instruction, from the scoreboard's view (rv_env.Retire),
so it measures what the stimulus actually made the core do:

  rv.kind          the 12 supported instructions + unsupported-opcode NOP
  rv.rd/rs1/rs2    every register index as destination / first / second source
  rv.rop           R-type op;  rv.rop_a / rop_b  value class of rs1 / rs2
  rv.rop_x_a/_b    cross -- every R-type op against every operand class
  rv.iop, rv.imm   I-type op;  immediate class (zero, +1, -1, max, min, ...)
  rv.iop_x_imm     cross -- every I-type op against every immediate class
  rv.mem_kind_off  lw / sw x offset class (in range, aliased high bits, negative)
  rv.lw_word       every data-memory word loaded;  rv.sw_word  every word stored
  rv.beq_outcome   taken / not taken x forward / backward / self
  rv.beq_operands  same register, equal zero, equal nonzero, one-bit apart, far apart
  rv.beq_off       branch offset class (small, mid, aliased high bits)
  rv.jal           forward / backward / self x link / x0
  rv.jal_off       jump offset class
  rv.raw           a value produced by alu / load / jal and used by the next instruction
  rv.st_ld         a store followed by a load of the same word, adjacent / within 3
  rv.x0_dst        every writing instruction with rd = x0
  rv.pc_region     pc in range / past imem (aliased) / wrapped negative
  rv.reset_pc      reset when pc = 0 / low / high / aliased;   rv.reset_hold  1 / 2 / 3+ cycles

No illegal or ignore bins: the spec makes every one of these legal. Bins that
need a particular dynamic state (a *taken backward* branch, a *one-bit-apart*
compare) are reached by the sequencer building that state, see crv/sequences.py.
"""
from cocotb_coverage.coverage import CoverCross, CoverPoint, coverage_db

from rv_isa import (KIND_NAMES, R_KINDS, I_KINDS, WRITES_RD, VCLASSES, ICLASSES, vclass, iclass,
                    K_LW, K_SW, K_BEQ, K_JAL, K_UNSUP, OP_STORE, OP_LOAD, OP_RTYPE, OP_ITYPE,
                    OP_BRANCH, OP_JAL)

R_NAMES = [KIND_NAMES[k] for k in R_KINDS]
I_NAMES = [KIND_NAMES[k] for k in I_KINDS]
W_NAMES = [KIND_NAMES[k] for k in WRITES_RD]
REGS = list(range(32))
WORDS = list(range(64))
MEMOFF = ["zero", "in_range", "alias_pos", "neg_small", "neg_alias"]
BEQ_OUT = ["taken_fwd", "taken_back", "taken_self", "nt_fwd", "nt_back", "nt_self"]
BEQ_OPS = ["same_reg", "equal_zero", "equal_nonzero", "one_bit_apart", "far_apart"]
OFFCLS = ["small", "mid", "alias"]
JAL_BINS = ["fwd_link", "fwd_x0", "back_link", "back_x0", "self_link", "self_x0"]
RAW = ["alu_rs1", "alu_rs2", "load_rs1", "load_rs2", "jal_rs1", "jal_rs2"]
ST_LD = ["adjacent", "within3"]
PC_REGION = ["in_range", "past_imem", "wrapped_neg"]
RESET_PC = ["zero", "low", "high", "aliased"]
RESET_HOLD = ["1", "2", "3plus"]

ITEMS = ["rv.kind", "rv.rd", "rv.rs1", "rv.rs2", "rv.rop", "rv.rop_a", "rv.rop_b", "rv.rop_x_a",
         "rv.rop_x_b", "rv.iop", "rv.imm", "rv.iop_x_imm", "rv.mem_kind_off", "rv.lw_word",
         "rv.sw_word", "rv.beq_outcome", "rv.beq_operands", "rv.beq_off", "rv.jal", "rv.jal_off",
         "rv.raw", "rv.st_ld", "rv.x0_dst", "rv.pc_region", "rv.reset_pc", "rv.reset_hold"]


# ---------------------------------------------------------------- classifiers
def mem_off_class(imm):
    if imm == 0:
        return "zero"
    if 0 < imm < 256:
        return "in_range"
    if imm >= 256:
        return "alias_pos"
    if imm >= -256:
        return "neg_small"
    return "neg_alias"


def off_class(imm):
    m = abs(imm)
    return "small" if m <= 32 else "mid" if m < 256 else "alias"


def beq_operand_class(rs1, rs2, a, b):
    if rs1 == rs2:
        return "same_reg"
    if a == b:
        return "equal_zero" if a == 0 else "equal_nonzero"
    return "one_bit_apart" if bin(a ^ b).count("1") == 1 else "far_apart"


def pc_region(pc):
    if pc < 256:
        return "in_range"
    return "past_imem" if pc < 0x80000000 else "wrapped_neg"


def reset_pc_class(pc):
    if pc == 0:
        return "zero"
    if pc < 0x40:
        return "low"
    return "high" if pc < 256 else "aliased"


# Coverpoints first, the crosses last -- the order cocotb-coverage expects.
@CoverPoint("rv.kind", xf=lambda k, rd, rs1, rs2: KIND_NAMES[k], bins=KIND_NAMES)
@CoverPoint("rv.rd", xf=lambda k, rd, rs1, rs2: rd, bins=REGS)
@CoverPoint("rv.rs1", xf=lambda k, rd, rs1, rs2: rs1, bins=REGS)
@CoverPoint("rv.rs2", xf=lambda k, rd, rs1, rs2: rs2, bins=REGS)
def _s_fields(k, rd, rs1, rs2):
    pass


@CoverPoint("rv.rop", xf=lambda op, a, b: op, bins=R_NAMES)
@CoverPoint("rv.rop_a", xf=lambda op, a, b: a, bins=VCLASSES)
@CoverPoint("rv.rop_b", xf=lambda op, a, b: b, bins=VCLASSES)
@CoverCross("rv.rop_x_a", items=["rv.rop", "rv.rop_a"])
@CoverCross("rv.rop_x_b", items=["rv.rop", "rv.rop_b"])
def _s_rtype(op, a, b):
    pass


@CoverPoint("rv.iop", xf=lambda op, imm: op, bins=I_NAMES)
@CoverPoint("rv.imm", xf=lambda op, imm: imm, bins=ICLASSES)
@CoverCross("rv.iop_x_imm", items=["rv.iop", "rv.imm"])
def _s_itype(op, imm):
    pass


@CoverPoint("rv.mem_kind_off", xf=lambda kind, off, word: (kind, off), bins=[(k, o) for k in ("lw", "sw") for o in MEMOFF])
@CoverPoint("rv.lw_word", xf=lambda kind, off, word: word if kind == "lw" else None, bins=WORDS)
@CoverPoint("rv.sw_word", xf=lambda kind, off, word: word if kind == "sw" else None, bins=WORDS)
def _s_mem(kind, off, word):
    pass


@CoverPoint("rv.beq_outcome", xf=lambda out, ops, off: out, bins=BEQ_OUT)
@CoverPoint("rv.beq_operands", xf=lambda out, ops, off: ops, bins=BEQ_OPS)
@CoverPoint("rv.beq_off", xf=lambda out, ops, off: off, bins=OFFCLS)
def _s_beq(out, ops, off):
    pass


@CoverPoint("rv.jal", xf=lambda shape, off: shape, bins=JAL_BINS)
@CoverPoint("rv.jal_off", xf=lambda shape, off: off, bins=OFFCLS)
def _s_jal(shape, off):
    pass


@CoverPoint("rv.raw", xf=lambda x: x, bins=RAW)
def _s_raw(x):
    pass


@CoverPoint("rv.st_ld", xf=lambda x: x, bins=ST_LD)
def _s_stld(x):
    pass


@CoverPoint("rv.x0_dst", xf=lambda x: x, bins=W_NAMES)
def _s_x0(x):
    pass


@CoverPoint("rv.pc_region", xf=lambda x: x, bins=PC_REGION)
def _s_pc(x):
    pass


@CoverPoint("rv.reset_pc", xf=lambda x: x, bins=RESET_PC)
def _s_reset_pc(x):
    pass


@CoverPoint("rv.reset_hold", xf=lambda x: x, bins=RESET_HOLD)
def _s_reset_hold(x):
    pass


class RvCoverage:
    """Turns scoreboarded retires into coverage samples, and reports on them."""

    def __init__(self):
        self.hist = []                  # recent non-reset retires, newest last (max 3)
        self.reset_run = 0
        self.first_hit = {}             # (item, bin) -> program count when first seen
        self.curve = []                 # (programs, overall %)

    # ----------------------------------------------------------------- sample
    def sample(self, rec, rst):
        if rec is None:
            return
        if rst:
            if self.reset_run == 0:
                _s_reset_pc(reset_pc_class(rec.pc))
            self.reset_run += 1
            self.hist = []
            return
        if self.reset_run:
            _s_reset_hold("1" if self.reset_run == 1 else "2" if self.reset_run == 2 else "3plus")
            self.reset_run = 0

        d = rec.d
        kind = d.kind
        uses1 = d.opcode in (OP_RTYPE, OP_ITYPE, OP_LOAD, OP_STORE, OP_BRANCH)
        uses2 = d.opcode in (OP_RTYPE, OP_STORE, OP_BRANCH)
        rd = d.rd if d.writes_rd else None
        _s_fields(kind, rd, d.rs1 if uses1 else None, d.rs2 if uses2 else None)
        _s_pc(pc_region(rec.pc))

        if d.writes_rd and d.rd == 0 and kind != K_UNSUP:
            _s_x0(KIND_NAMES[kind])
        if kind in R_KINDS:
            _s_rtype(KIND_NAMES[kind], vclass(rec.a), vclass(rec.b))
        elif kind in I_KINDS:
            _s_itype(KIND_NAMES[kind], iclass(d.imm))
        elif kind in (K_LW, K_SW):
            _s_mem(KIND_NAMES[kind], mem_off_class(d.imm), rec.word)
        elif kind == K_BEQ:
            fb = "self" if d.imm == 0 else "fwd" if d.imm > 0 else "back"
            _s_beq(("taken_" if rec.taken else "nt_") + fb, beq_operand_class(d.rs1, d.rs2, rec.a, rec.b),
                   off_class(d.imm))
        elif kind == K_JAL:
            fb = "self" if d.imm == 0 else "fwd" if d.imm > 0 else "back"
            _s_jal(fb + ("_x0" if d.rd == 0 else "_link"), off_class(d.imm))

        # dependences on the previous instruction (back to back)
        if self.hist:
            prev = self.hist[-1]
            pd = prev.d
            if pd.writes_rd and pd.rd != 0:
                src = "load" if pd.opcode == OP_LOAD else "jal" if pd.opcode == OP_JAL else "alu"
                if uses1 and d.rs1 == pd.rd:
                    _s_raw(src + "_rs1")
                if uses2 and d.rs2 == pd.rd:
                    _s_raw(src + "_rs2")
        if kind == K_LW:
            for back, h in enumerate(reversed(self.hist[-3:])):
                if h.d.opcode == OP_STORE and h.word == rec.word:
                    _s_stld("adjacent" if back == 0 else "within3")
                    break
        self.hist = (self.hist + [rec])[-3:]

    # -------------------------------------------------------------- reporting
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

    def checkpoint(self, programs):
        for item in ITEMS:
            for b, v in self.bins(item).items():
                if v > 0 and (item, b) not in self.first_hit:
                    self.first_hit[(item, b)] = programs
        self.curve.append((programs, self.overall()))

    def report(self):
        hit, size = self.totals()
        out = ["", f"  coverage model: {hit}/{size} bins = {100.0 * hit / size:.1f}%"]
        for item in ITEMS:
            det = self.bins(item)
            n = sum(1 for v in det.values() if v > 0)
            out.append(f"  {item:<16} {n:>3}/{len(det):<3} {self.pct(item):6.1f}%")
        holes = self.holes()
        out.append(f"  holes ({len(holes)}): " + (", ".join(f"{i}[{b}]" for i, b in holes[:60]) or "none")
                   + (" ..." if len(holes) > 60 else ""))
        return "\n".join(out)

    def curve_rows(self, every=1):
        pts = [(c, p) for i, (c, p) in enumerate(self.curve) if i % every == 0] or self.curve
        return ("  programs  " + "".join(f"{c:>7}" for c, _ in pts) + "\n"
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
