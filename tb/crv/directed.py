"""Directed programs: the corner cases random streams reach only by luck.

Each builder yields (name, words, dmem). `words` ends with HALT (a self-loop)
and fits the 64-word imem; `dmem` is the data memory the program starts with
(operands are brought into registers with `lw`, so every 32-bit corner value
is reachable even though the core has no lui / shift).

The aliasing facts these programs lean on (imem and dmem are 64-word arrays
indexed by addr[7:2]; the high address bits are ignored by the memories, but the
*full 32-bit* pc and data address are still on the buses):
  * A branch / jump offset of  +-(m*256) + 8  lands on the same word as +8 for
    every m, so architecturally it is the same jump, but it moves the real pc by
    a different amount. The scoreboard compares imem_addr every cycle and jal's
    link register exposes the high pc bits, so each offset bit, and the sign
    extension of the B / J immediates, is individually observable.
  * The same holds for lw / sw offsets: dmem_addr is compared in full.
  * Misaligned targets (offset not a multiple of 4) are outside the aligned-only
    contract, but ISS and RTL share the same arithmetic, so one group of programs
    uses them to reach the immediate bit-1 / bit-0 wires.
"""
import random

from rv_isa import (ADD, SUB, AND, OR, XOR, ADDI, ANDI, ORI, LW, SW, BEQ, JAL, HALT,
                    CORNERS, IMM_CORNERS, UNSUPPORTED_OPCODES, DMEM_WORDS, IMEM_WORDS, XMASK)

R_OPS = [("add", ADD), ("sub", SUB), ("and", AND), ("or", OR), ("xor", XOR)]
I_OPS = [("addi", ADDI), ("andi", ANDI), ("ori", ORI)]

_RNG = random.Random(4701)          # directed data is fixed, independent of SEED
MAX_WORDS = IMEM_WORDS - 1          # one word is always the final HALT


def corner_dmem():
    """dmem words 0..15 = CORNERS, the rest fixed pseudo-random."""
    return list(CORNERS) + [_RNG.getrandbits(32) for _ in range(DMEM_WORDS - len(CORNERS))]


class P:
    """Tiny program builder."""

    def __init__(self):
        self.w = []

    def __call__(self, *words):
        self.w.extend(words)
        return self

    def pos(self):
        return len(self.w)

    def done(self):
        words = self.w + [HALT]
        assert len(words) <= IMEM_WORDS, f"directed program too long ({len(words)} words)"
        return words


def lwc(reg, idx):
    """lw reg, <word idx>(x0)."""
    return LW(reg, 0, 4 * idx)


def pack(blocks, limit=MAX_WORDS):
    """Greedy-pack lists of words into programs of at most `limit` words."""
    cur = []
    for b in blocks:
        if cur and len(cur) + len(b) > limit:
            yield cur
            cur = []
        cur = cur + list(b)
    if cur:
        yield cur


# ------------------------------------------------------------------- ALU
def alu_rr():
    """Every R-type op on every pair of corner values. Source and destination
    registers rotate through disjoint pools so each regfile index is exercised."""
    dm = corner_dmem()
    for name, fn in R_OPS:
        for ia in range(len(CORNERS)):
            p = P()
            ra = 1 + ia % 10                       # x1..x10  hold the first operand
            p(lwc(ra, ia))
            rb = 11
            for ib in range(len(CORNERS)):
                rb = 11 + ib % 10                  # x11..x20 hold the second operand
                rd = 21 + (ia + ib) % 11           # x21..x31 receive the result
                p(lwc(rb, ib), fn(rd, ra, rb))
            p(fn(22, ra, ra))                      # rs1 == rs2
            p(fn(ra, ra, rb))                      # rd == rs1
            p(fn(rb, ra, rb))                      # rd == rs2
            yield f"{name}[a={ia}]", p.done(), dm


def alu_imm():
    """addi / andi / ori: every corner operand against every immediate corner
    (each single bit, both signs, the +-boundaries -- sign extension is the point)."""
    dm = corner_dmem()
    for name, fn in I_OPS:
        for ia in range(len(CORNERS)):
            p = P()
            ra = 1 + ia % 20
            p(lwc(ra, ia))
            for k, imm in enumerate(IMM_CORNERS):
                p(fn(21 + k % 11, ra, imm))
            p(fn(ra, ra, -1))                      # rd == rs1
            yield f"{name}[a={ia}]", p.done(), dm


# -------------------------------------------------------------------- x0
def x0_rules():
    """x0 reads 0 and ignores writes, through every instruction that can target it."""
    dm = corner_dmem()
    p = P()
    p(lwc(1, 3), lwc(2, 4))                        # x1 = 0x80000000, x2 = 0x7fffffff
    p(ADDI(0, 0, 5), ADD(0, 1, 2), SUB(0, 1, 2), AND(0, 1, 2), OR(0, 1, 2), XOR(0, 1, 2))
    p(ADDI(0, 1, 77), ANDI(0, 1, -1), ORI(0, 1, -1), lwc(0, 3), JAL(0, 4))
    # x0 as a source after all those writes: must still be zero
    p(ADD(5, 0, 0), ADD(6, 0, 1), ADD(7, 1, 0), SUB(8, 0, 1), SUB(9, 1, 0))
    p(AND(10, 0, 1), OR(11, 0, 1), XOR(12, 0, 1), OR(13, 1, 0), XOR(14, 1, 0))
    p(ADDI(15, 0, -1), ANDI(16, 0, -1), ORI(17, 0, -1), ORI(18, 0, 0x7FF))
    p(SW(0, 0, 8), lwc(19, 2))                     # store x0 (writes 0), then an unrelated load
    p(SW(1, 0, 8), LW(20, 0, 8), SW(0, 0, 8), LW(21, 0, 8))
    p(BEQ(0, 0, 8), ADDI(31, 31, 1), BEQ(0, 1, 8), ADDI(30, 30, 1))   # x0==x0 taken; x0!=x1 not
    p(JAL(0, 8), ADDI(29, 29, 1), JAL(28, 8), ADDI(29, 29, 1))        # jal x0: no link written
    yield "x0_rules", p.done(), dm


# ---------------------------------------------------------------- memory
def memory_walk():
    """Every data word via lw / sw, offset aliasing, negative offsets, store/load adjacency."""
    dm = [(0x10000001 * (i + 1) + 0x0A0B0C0D * i) & XMASK for i in range(DMEM_WORDS)]
    dm[0] = 0x10000040                             # aligned, so it is safe as a base register
    # 1. load every word, store it to a permuted word
    perm = [(w * 5 + 3) % DMEM_WORDS for w in range(DMEM_WORDS)]
    for lo, hi in ((0, 22), (22, 44), (44, 64)):
        p = P()
        for w in range(lo, hi):
            r = 1 + w % 31
            p(lwc(r, w), SW(r, 0, 4 * perm[w]))
        yield f"mem_walk[{lo}:{hi}]", p.done(), dm
    # 2. aliasing: offset + 256*k and negative offsets reach the same word
    p = P()
    for k, w in enumerate((0, 1, 7, 31, 62, 63)):
        for a in (1, 2, 3, 4, 5, 6, 7):
            p(LW(1 + (k + a) % 30, 0, 4 * w + 256 * a))
        p(LW(10 + k, 0, 4 * w - 2048))
    yield "mem_alias_load", p.done(), dm
    p = P()
    for k, w in enumerate((0, 5, 33, 63)):
        for a in (1, 3, 7):
            p(lwc(1, (w + a) % 64), SW(1, 0, 4 * w + 256 * a), lwc(2 + k, w))
        p(lwc(1, (w + 9) % 64), SW(1, 0, 4 * w - 2048), lwc(10 + k, w))
        p(SW(1, 0, 4 * w - 4), lwc(20 + k, (w - 1) % 64))
    yield "mem_alias_store", p.done(), dm
    # 3. base register + offset; negative base wraps
    p = P()
    p(ADDI(5, 0, -4), LW(1, 5, 0), LW(2, 5, 8), LW(3, 5, -4), SW(1, 5, 12), lwc(4, 3))
    p(ADDI(6, 0, 0x7FC), LW(7, 6, 0), LW(8, 6, -0x7FC), LW(9, 6, 4), SW(7, 6, -0x7F8), lwc(10, 1))
    p(ADDI(11, 0, 60), LW(12, 11, 0), LW(13, 11, 4), LW(14, 11, -60), SW(14, 11, 4), lwc(15, 16))
    p(lwc(16, 0), SW(16, 16, 0), LW(17, 16, 4), LW(16, 16, 8))   # base register == data / destination
    yield "mem_base_plus_offset", p.done(), dm
    # 4. store -> load adjacency, same and different word, load before store
    p = P()
    p(lwc(1, 3), lwc(2, 4), lwc(3, 5))
    p(SW(1, 0, 40), LW(4, 0, 40))                  # RAW through memory, back to back
    p(LW(5, 0, 44), SW(2, 0, 44), LW(6, 0, 44))    # the load sees the OLD value, then the new one
    p(SW(1, 0, 48), SW(2, 0, 48), LW(7, 0, 48))    # last store wins
    p(SW(3, 0, 52), LW(8, 0, 56), LW(9, 0, 52))    # an unrelated word is unaffected
    p(SW(1, 0, 60), ADD(10, 1, 2), LW(11, 0, 60), ADD(12, 11, 10))
    p(LW(13, 0, 64), ADD(14, 13, 13), SW(14, 0, 64), LW(15, 0, 64))
    yield "mem_store_load_adjacent", p.done(), dm
    # 5. sw must not touch any register; imm[4:0] shares its bits with the rd field
    p = P()
    p(lwc(1, 3), ADDI(2, 0, 1), ADDI(3, 0, 8))
    for imm in (4, 8, 12, 16, 20, 124, 252, 508, 1020, 2044, -4, -8, -128, -2048):
        p(SW(1, 0, imm), SW(2, 3, imm))
    yield "sw_no_reg_write", p.done(), dm


# --------------------------------------------------------------- branches
def branch_bitdiff():
    """beq on operands that differ in exactly one bit (not taken) and on equal
    operands (taken): a full 32-bit compare, not a partial one."""
    base = 0x9E3779B9
    dm = [base] + [base ^ (1 << k) for k in range(32)] + [0] * 31
    dm[33], dm[34], dm[35] = base, 0xFFFFFFFF, 0x80000000     # equal twin + two more values
    for lo, hi in ((0, 12), (12, 24), (24, 32)):
        p = P()
        for k in range(lo, hi):
            p(lwc(1, 0), lwc(2, 1 + k), BEQ(1, 2, 8), ADDI(10, 10, 1), ADDI(11, 11, 1))
        yield f"beq_onebit[{lo}:{hi}]", p.done(), dm
    p = P()
    p(lwc(1, 0), lwc(2, 33), lwc(3, 34), lwc(4, 35), lwc(5, 36))
    for rs1, rs2 in ((1, 2), (1, 1), (1, 3), (3, 4), (4, 4), (0, 5), (0, 1), (5, 0), (2, 1), (3, 3)):
        p(BEQ(rs1, rs2, 8), ADDI(10, 10, 1), ADDI(11, 11, 1))
    yield "beq_misc", p.done(), dm


def branch_forward():
    """Taken beq over m-1 poison words, and the same offset not taken (the poison runs)."""
    dm = corner_dmem()
    head = [lwc(1, 3), lwc(2, 4)]                  # x1 != x2
    blocks = []
    for m in range(1, 13):
        blk = []
        if m >= 2:
            blk += [BEQ(1, 2, 4 * m)] + [ADDI(30, 30, 1)] * (m - 1)    # not taken: poison executes
        blk += [BEQ(0, 0, 4 * m)] + [ADDI(31, 31, 1)] * (m - 1)        # taken: skips m-1 words
        blocks.append(blk)
    for i, words in enumerate(pack(blocks, MAX_WORDS - len(head))):
        yield f"beq_fwd_small[{i}]", head + words + [HALT], dm
    for m in range(13, 63):                        # far targets, taken only
        yield f"beq_fwd[{m}]", [BEQ(0, 0, 4 * m)] + [ADDI(31, 31, 1)] * (m - 1) + [HALT], dm


def branch_offset_bits():
    """Taken beq with each high offset bit / the sign bit set, landing on +8 (aliased)."""
    offs = [m * 256 + 8 for m in range(1, 16)] + [-m * 256 + 8 for m in range(1, 17)]
    blocks = [[BEQ(0, 0, off), ADDI(31, 31, 1), ADDI(30, 30, 1)] for off in offs]
    for i, words in enumerate(pack(blocks)):
        yield f"beq_offset_bits[{i}]", words + [HALT], corner_dmem()


def loops():
    """Backward branches / jumps: counted loops that end with a forward taken beq."""
    dm = corner_dmem()
    for n in (1, 2, 3, 5, 8):
        for name, back in (("beq", lambda off: BEQ(0, 0, off)),
                           ("jal_x0", lambda off: JAL(0, off)),
                           ("jal_x7", lambda off: JAL(7, off))):
            p = P()
            p(ADDI(1, 0, n))                                   # 0
            p(ADDI(1, 1, -1))                                  # 1  <- L
            p(ADDI(2, 2, 3))                                   # 2
            p(BEQ(1, 0, 8))                                    # 3  exit when x1 == 0 (forward, taken)
            p(back(-12))                                       # 4  back to L (backward)
            p(ADDI(3, 2, 0))                                   # 5
            yield f"loop_{name}[n={n}]", p.done(), dm
    # not-taken backward beq: falls straight through
    p = P()
    p(lwc(1, 3), lwc(2, 4), ADDI(5, 0, 1))
    p(ADDI(6, 6, 1), BEQ(1, 2, -4), BEQ(1, 2, -8), ADDI(7, 7, 1), BEQ(5, 0, -16))
    yield "beq_back_not_taken", p.done(), dm
    # backward offsets that alias to -12 (every bit of the B / J immediates, negative)
    for name, mk, offs in (("beq", lambda off: BEQ(0, 0, off), [-12 - 256 * m for m in (1, 2, 4, 8, 15)]),
                           ("jal", lambda off: JAL(0, off),
                            [-12 - 256 * m for m in (1, 2, 4, 16, 255, 1024, 4095)])):
        for off in offs:
            p = P()
            p(ADDI(1, 0, 2), ADDI(1, 1, -1), ADDI(2, 2, 3), BEQ(1, 0, 8), mk(off), ADDI(3, 2, 0))
            yield f"loop_far_{name}[{off}]", p.done(), dm


# ------------------------------------------------------------------- jal
def jal_forward():
    """jal with a spread of rd and offsets; the link must equal pc + 4 of the jal."""
    dm = corner_dmem()
    rds = [1, 5, 31, 0, 17, 2, 30, 8]
    blocks = [[JAL(rds[m % len(rds)], 4 * m)] + [ADDI(31, 31, 1)] * (m - 1) for m in range(1, 40)]
    for i, words in enumerate(pack(blocks)):
        yield f"jal_fwd[{i}]", words + [HALT], dm


def jal_offset_bits():
    """jal with each offset bit / the sign bit / bit patterns set, landing on +8
    (aliased): the link of the NEXT jal shows how far the pc really moved."""
    offs = [(1 << k) + 8 for k in range(8, 20)] + [-(1 << k) + 8 for k in range(8, 21)]
    offs += [m * 256 + 8 for m in (0x555, 0xAAA, 0x7FF, 0xFFF)]
    offs += [-m * 256 + 8 for m in (0x555, 0xAAA, 0x7FF, 0xFFF, 0x801)]
    blocks = [[JAL(1 + i % 30, off), ADDI(31, 31, 1), ADDI(30, 30, 1)] for i, off in enumerate(offs)]
    for i, words in enumerate(pack(blocks)):
        yield f"jal_offset_bits[{i}]", words + [HALT], corner_dmem()


def misaligned_targets():
    """Branch / jump offsets that are not multiples of 4, and lw / sw offsets with
    nonzero low bits. Outside the aligned-only contract; ISS and RTL do the same
    arithmetic (imem / dmem ignore addr[1:0]) -- this reaches the imm bit-1 / bit-0 wiring."""
    dm = corner_dmem()
    p = P()
    p(lwc(1, 3))
    for off in (6, 10, 14, 18, -6, -2):
        p(BEQ(0, 0, off), ADDI(31, 31, 1), ADDI(30, 30, 1), ADDI(29, 29, 1), ADDI(28, 28, 1))
    yield "beq_misaligned", p.done(), dm
    p = P()
    for off in (6, 10, 14, -6, 2):
        p(JAL(1 + (off & 7), off), ADDI(31, 31, 1), ADDI(30, 30, 1), ADDI(29, 29, 1), ADDI(28, 28, 1))
    yield "jal_misaligned", p.done(), dm
    offs = (1, 2, 3, 5, 6, 7, 9, 10, 11, 13, -1, -2, -3, 2047, -2047, 1023, 255)
    for i in range(0, len(offs), 8):
        p = P()
        p(lwc(1, 3), lwc(2, 4))
        for off in offs[i:i + 8]:
            p(SW(1, 0, off), LW(3, 0, off), SW(2, 0, off ^ 2), LW(4, 0, off ^ 1))
        yield f"lwsw_misaligned[{i // 8}]", p.done(), dm


# ------------------------------------------------------------ decode / misc
def unsupported_nops():
    """Opcodes outside the 12 supported instructions are NOPs: no register, no
    memory, and pc += 4. Random fields, so any field value that could be misread
    as rd / rs / imm is present."""
    rng = random.Random(99)
    dm = corner_dmem()
    p = P()
    p(lwc(1, 3), lwc(2, 4), lwc(3, 1))
    for opc in UNSUPPORTED_OPCODES:
        for _ in range(6):
            p(((rng.getrandbits(25) << 7) | opc) & XMASK)
    yield "unsupported_opcodes_are_nops", p.done(), dm
    p = P()
    p(lwc(1, 3), lwc(2, 4))
    for opc in UNSUPPORTED_OPCODES:
        p((0xFFFFFF80 | opc) & XMASK, opc)
    p(0xFFFFFFFF, 0x00000000)
    yield "unsupported_extreme_fields", p.done(), dm


def hazard_chains():
    """Back-to-back dependences (a register written is read on the very next
    instruction): ALU->ALU, load->use, store->load, jal->use, a long chain."""
    dm = corner_dmem()
    p = P()
    p(lwc(1, 2), ADDI(1, 1, 1), ADD(1, 1, 1), SUB(2, 1, 1), ADD(2, 2, 1), XOR(3, 2, 1), OR(3, 3, 2), AND(4, 3, 3))
    p(lwc(5, 3), ADD(6, 5, 5), lwc(7, 4), SUB(8, 7, 5), SW(8, 0, 12), LW(9, 0, 12), ADD(10, 9, 9))
    p(JAL(11, 4), ADD(12, 11, 11), JAL(13, 4), SUB(14, 13, 11))
    p(ADDI(15, 0, 1))
    for _ in range(20):
        p(ADD(15, 15, 15))                                     # 1 << 20 by doubling
    p(ADDI(16, 15, -1), AND(17, 15, 16), OR(18, 15, 16), XOR(19, 15, 16))
    yield "hazard_chains", p.done(), dm


def pc_wrap_program():
    """A full 64-word program with no halt: the pc runs off the end of imem and
    wraps (index = pc[7:2]) while the real pc keeps counting. Returns (words,
    cycles to run = 2.5 laps)."""
    words = [ADDI(1, 0, 1)]
    for i in range(1, 63):
        rd, prev = 1 + i % 30, 1 + (i - 1) % 30
        words.append(ADDI(rd, prev, 1) if i % 3 else ADD(rd, prev, 1))
    words.append(ADDI(31, 31, 1))
    assert len(words) == IMEM_WORDS
    return words, IMEM_WORDS * 5 // 2
