"""Program sequencer: builds one constrained-random program at a time.

A program is generated *while it is executed on a private copy of the golden
model* (the oracle). That is what makes the stimulus state-aware:

  * a beq is built to be taken (or not) by looking at what the registers hold --
    equal registers, two zeros, a pair one bit apart, ... -- and emitting the one
    or two instructions that set that situation up if it does not exist yet;
  * every lw / sw address is aligned and every immediate fits 12 bits;
  * control flow only moves forward (skipped words are filled with junk that is
    never executed), apart from small counted-loop gadgets that supply the
    backward taken branches / jumps -- so every program ends.

pyvsc draws the *choices* (crv/rv_txn.py: kind, registers, immediate class, skip
distance, ...); this file turns a choice into a legal instruction word.

Programs start with a few `lw` register seeds. That keeps word 0 idempotent: it
runs once on the second reset edge of the load (the core's writes are not gated
by reset, see rv_env.py) and again as the first real instruction.
"""
from collections import Counter

from models.rv32i_model import RV32I
from rv_isa import (ADD, SUB, AND, OR, XOR, ADDI, ANDI, ORI, LW, SW, BEQ, JAL, HALT, CORNERS,
                    UNSUPPORTED_OPCODES, XMASK, IMEM_WORDS, DMEM_WORDS, OP_STORE, decode, sext,
                    K_ADD, K_SUB, K_AND, K_OR, K_XOR, K_ADDI, K_ANDI, K_ORI, K_LW, K_SW, K_BEQ,
                    K_JAL, K_UNSUP)
from crv.rv_txn import make_txns

R_FN = {K_ADD: ADD, K_SUB: SUB, K_AND: AND, K_OR: OR, K_XOR: XOR}
I_FN = {K_ADDI: ADDI, K_ANDI: ANDI, K_ORI: ORI}
MODE_PICK = {"mixed": 40, "alu": 20, "mem": 20, "ctrl": 20}
LIMIT_MIN, LIMIT_MAX = 14, 56          # words of program before the HALT slot
MAX_STEPS = 220
TWIN_BASE = 16                         # dmem words 16..47: pairs one bit apart


def make_dmem(rng):
    """A fresh data-memory image: 16 corner words, 16 one-bit-apart pairs, 16 mixed."""
    corners = list(CORNERS)
    rng.shuffle(corners)
    dm = corners[:16]
    for _ in range(16):
        v = rng.choice(CORNERS) if rng.random() < 0.3 else rng.getrandbits(32)
        dm += [v, v ^ (1 << rng.randrange(32))]
    for _ in range(16):
        c = rng.random()
        dm.append(rng.getrandbits(32) if c < 0.6 else rng.choice(CORNERS) if c < 0.8 else rng.getrandbits(8))
    assert len(dm) == DMEM_WORDS
    return dm


def imm_value(icls, raw):
    """Immediate class (0..7, see rv_txn.ICLS_WEIGHTS) -> a signed 12-bit value."""
    return [0, 1, -1, 2 + raw % 14, -(2 + raw % 15), 2047, -2048, sext(raw, 12)][icls]


def filler(rng):
    """A word that is never executed (it sits in a hole that a jump skips)."""
    c = rng.random()
    if c < 0.45:
        return ADDI(rng.randrange(1, 32), rng.randrange(0, 32), rng.randint(-2048, 2047))
    if c < 0.70:
        return rng.choice([ADD, SUB, AND, OR, XOR])(rng.randrange(1, 32), rng.randrange(32), rng.randrange(32))
    if c < 0.85:
        return ((rng.getrandbits(25) << 7) | rng.choice(UNSUPPORTED_OPCODES)) & XMASK
    return SW(rng.randrange(32), 0, 4 * rng.randrange(DMEM_WORDS))


class Prog:
    """One program under construction, together with its oracle."""

    def __init__(self, rng, regs, dmem, limit, knobs):
        self.rng = rng
        self.k = knobs                  # per-program percentages (crv/rv_txn.py Knobs)
        self.limit = limit
        self.words = [None] * IMEM_WORDS
        self.o = RV32I()
        self.o.regs = list(regs)
        self.o.dmem = list(dmem)
        self.o.imem = [0] * IMEM_WORDS
        self.recent = []                # registers written lately (newest last)
        self.stores = []                # words stored lately
        self.steps = 0

    # -- oracle plumbing
    def idx(self):
        return (self.o.pc >> 2) % IMEM_WORDS

    def room(self):
        return self.limit - self.idx()

    def note(self, w):
        d = decode(w)
        if d.writes_rd and d.rd:
            self.recent = (self.recent + [d.rd])[-3:]
        return d

    def emit(self, w):
        """Place `w` at the oracle's pc and execute it."""
        i = self.idx()
        assert self.words[i] is None, "emit over a generated word"
        w &= XMASK
        d = self.note(w)
        if d.opcode == OP_STORE:
            addr = (self.o.reg(d.rs1) + d.imm) & XMASK
            self.stores = (self.stores + [(addr >> 2) % DMEM_WORDS])[-3:]
        self.words[i] = w
        self.o.imem[i] = w
        self.o.step()
        self.steps += 1

    def step_existing(self):
        self.o.step()
        self.steps += 1

    # -- operand helpers
    def chance(self, pct):
        return self.rng.randrange(100) < pct

    def src(self, is0, use_prev, raw):
        if is0:
            return 0
        if use_prev and self.recent:
            return self.recent[-1]
        return raw

    def find_regs(self, pred, tries=24):
        """Two distinct registers (>= 1) whose values satisfy pred(a, b), or None."""
        for _ in range(tries):
            a, b = self.rng.randrange(1, 32), self.rng.randrange(1, 32)
            if a != b and pred(self.o.reg(a), self.o.reg(b)):
                return a, b
        return None

    def nonzero_word(self):
        ws = [w for w in range(DMEM_WORDS) if self.o.dmem[w]]
        return self.rng.choice(ws) if ws else 0

    # -- operand pairs for beq (may emit a few setup instructions)
    def equal_pair(self):
        rng = self.rng
        c = rng.random()
        if c < 0.30:
            r = rng.randrange(0, 32)
            return r, r                                         # the same register
        if c < 0.55:                                            # two zeros in distinct registers
            z = [r for r in range(1, 32) if self.o.reg(r) == 0]
            if not z:
                r = rng.randrange(1, 32)
                self.emit(ADDI(r, 0, 0))
                z = [r]
            if len(z) >= 2 and rng.random() < 0.5:
                return tuple(rng.sample(z, 2))
            return 0, rng.choice(z)
        pr = self.find_regs(lambda a, b: a == b and a != 0)     # equal, nonzero, distinct registers
        if pr:
            return pr
        a, b = rng.sample(range(1, 32), 2)
        self.emit(LW(a, 0, 4 * self.nonzero_word()))
        self.emit(ADDI(b, a, 0))
        return a, b

    def unequal_pair(self, pair):
        rng = self.rng
        if rng.random() < 0.35:                                 # exactly one bit apart
            a, b = rng.sample(range(1, 32), 2)
            self.emit(LW(a, 0, 4 * (TWIN_BASE + 2 * pair)))
            self.emit(LW(b, 0, 4 * (TWIN_BASE + 2 * pair + 1)))
            return a, b
        pr = self.find_regs(lambda a, b: a != b)
        if pr:
            return pr
        a, b = rng.sample(range(1, 32), 2)
        self.emit(ADDI(a, 0, 1))
        self.emit(ADDI(b, 0, 2))
        return a, b

    # -- instruction groups, one per kind of transaction
    def rd(self, t):
        return 0 if self.chance(self.k.rd0_pct) else t.rd

    def rs(self, raw):
        return self.src(self.chance(self.k.rs0_pct), self.chance(self.k.prev_pct), raw)

    def alu_r(self, t):
        self.emit(R_FN[t.kind](self.rd(t), self.rs(t.rs1), self.rs(t.rs2)))

    def alu_i(self, t):
        self.emit(I_FN[t.kind](self.rd(t), self.rs(t.rs1), imm_value(t.icls, t.imm_raw)))

    def mem(self, t):
        rng = self.rng
        word, base = t.word, 0
        if self.chance(self.k.base_pct) and self.room() > 3:                      # aligned base register + aligned offset
            base = rng.randrange(1, 32)
            self.emit(ADDI(base, 0, 4 * rng.randrange(DMEM_WORDS)))
        elif t.kind == K_LW and self.stores and rng.random() < 0.3:
            word = self.stores[-1]                              # load what was just stored
        alias = rng.randint(1, 7) if self.chance(self.k.alias_pct) else 0
        off = 4 * word + 256 * alias - (2048 if self.chance(self.k.neg_pct) else 0)
        if t.kind == K_LW:
            self.emit(LW(self.rd(t), base, off))
        else:
            self.emit(SW(self.rs(t.rs2), base, off))

    def fwd_offset(self, t):
        lap = self.rng.randint(1, 4) if self.chance(self.k.lap_pct) else 0
        return 4 * max(1, min(t.skip, self.room() - 1)) + 256 * lap

    def beq(self, t):
        rng = self.rng
        pair = rng.randrange(16)                                # which one-bit-apart pair, if used
        if self.chance(self.k.zero_pct):                        # not taken, offset 0
            a, b = self.unequal_pair(pair)
            self.emit(BEQ(a, b, 0))
        elif self.idx() >= 2 and self.chance(self.k.back_pct):  # not taken, backward
            a, b = self.unequal_pair(pair)
            self.emit(BEQ(a, b, -4 * rng.randint(1, min(self.idx(), 12)) - (256 if self.chance(self.k.lap_pct) else 0)))
        else:                                                   # forward, taken or not
            a, b = self.equal_pair() if t.tk else self.unequal_pair(pair)
            self.emit(BEQ(a, b, self.fwd_offset(t)))

    def jal(self, t):
        self.emit(JAL(self.rd(t), self.fwd_offset(t)))

    def unsup(self):
        self.emit(((self.rng.getrandbits(25) << 7) | self.rng.choice(UNSUPPORTED_OPCODES)) & XMASK)

    def loop(self):
        """A counted loop: the source of backward taken beq / jal. The gadget is
        written first and then run by the oracle, because the loop revisits it."""
        rng = self.rng
        c = rng.randrange(1, 32)
        body = []
        for _ in range(rng.randint(1, 3)):
            r, a, b = rng.randrange(0, 32), rng.randrange(0, 32), rng.randrange(0, 32)
            r = 0 if r == c else r                              # the body must not touch the counter
            body.append(rng.choice([ADD(r, a, b), SUB(r, a, b), XOR(r, a, b),
                                    ADDI(r, a, rng.randint(-2048, 2047)),
                                    LW(r, 0, 4 * rng.randrange(DMEM_WORDS)),
                                    SW(b, 0, 4 * rng.randrange(DMEM_WORDS))]))
        back = -4 * (2 + len(body))
        if rng.random() < 0.15:
            back -= 256 * rng.randint(1, 15)                    # same words, different real pc
        if rng.random() < 0.5:
            edge = BEQ(0, 0, back)
        else:
            link = 0 if rng.random() < 0.5 else rng.choice([x for x in range(1, 32) if x != c])
            edge = JAL(link, back)
        gadget = [ADDI(c, 0, rng.randint(1, 4)), ADDI(c, c, -1)] + body + [BEQ(c, 0, 8), edge]
        start = self.idx()
        for k, w in enumerate(gadget):
            self.words[start + k] = w & XMASK
            self.o.imem[start + k] = w & XMASK
            self.note(w)
        while start <= self.idx() < start + len(gadget) and self.steps < MAX_STEPS:
            self.step_existing()


class ProgramGen:
    """Draws programs. `generate(regs)` needs the model's current register file."""

    def __init__(self, rng):
        self.rng = rng
        self.txns, self.knobs = make_txns()
        self.stats = Counter()          # instructions drawn, by kind (plus "loop")
        self.programs = 0

    def generate(self, regs):
        """Returns (words, dmem, mode). `words` ends with a self-loop halt."""
        rng = self.rng
        dmem = make_dmem(rng)
        mode = rng.choices(list(MODE_PICK), weights=list(MODE_PICK.values()))[0]
        txn = self.txns[mode]
        self.knobs.randomize()                                          # the program's personality
        p = Prog(rng, regs, dmem, rng.randint(LIMIT_MIN, LIMIT_MAX), self.knobs)

        for r in rng.sample(range(1, 32), rng.randint(8, 14)):          # register seeds: mostly corner words
            p.emit(LW(r, 0, 4 * (rng.randrange(16) if rng.random() < 0.6 else rng.randrange(DMEM_WORDS))))

        while p.steps < MAX_STEPS and p.idx() < p.limit:
            if p.words[p.idx()] is not None:                            # revisiting a word we wrote
                p.step_existing()
                continue
            txn.randomize()
            kind = txn.kind
            if p.room() >= 9 and p.chance(self.knobs.loop_pct):
                p.loop()
                self.stats["loop"] += 1
                continue
            if kind in R_FN:
                p.alu_r(txn)
            elif kind in I_FN:
                p.alu_i(txn)
            elif kind in (K_LW, K_SW):
                p.mem(txn)
            elif kind == K_BEQ and p.room() >= 8:
                p.beq(txn)
            elif kind == K_JAL and p.room() >= 4:
                p.jal(txn)
            elif kind == K_UNSUP:
                p.unsup()
            else:                                                       # no room for control flow
                p.emit(ADDI(rng.randrange(1, 32), rng.randrange(0, 32), rng.randint(-2048, 2047)))
            self.stats[kind] += 1

        h = min(p.idx(), IMEM_WORDS - 1)
        sel = rng.randrange(3)
        if sel == 0:
            p.words[h] = HALT
        elif sel == 1:
            r = rng.randrange(1, 32)
            p.words[h] = BEQ(r, r, 0)                                   # taken, to itself
        else:
            p.words[h] = JAL(rng.randrange(32), 0)                      # jumps to itself
        words = [w if w is not None else filler(rng) for w in p.words[:h + 1]]
        self.programs += 1
        return words, dmem, mode
