"""ISA helpers shared by the environment, the sequences and the coverage model.

Everything here is derived from SPEC.md (capstone/riscv), not from the RTL:
  - the 12 supported instructions and how to tell them apart,
  - field decode (sign-extended immediates),
  - value / immediate classes used for coverage and for corner-case stimulus.

The encoders (ADD, ADDI, LW, ...) are the course ones from models.rv32i_model;
this module only re-exports them so the testbench has one import point.
"""
from collections import namedtuple

from models.rv32i_model import (ADD, SUB, AND, OR, XOR, ADDI, ANDI, ORI, LW, SW,  # noqa: F401
                                BEQ, JAL, IMEM_WORDS, DMEM_WORDS, XMASK,
                                OP_RTYPE, OP_ITYPE, OP_LOAD, OP_STORE, OP_BRANCH, OP_JAL)

# ---- instruction kinds (order is the coverage / weight-table order) ----
K_ADD, K_SUB, K_AND, K_OR, K_XOR, K_ADDI, K_ANDI, K_ORI, K_LW, K_SW, K_BEQ, K_JAL, K_UNSUP = range(13)
KIND_NAMES = ["add", "sub", "and", "or", "xor", "addi", "andi", "ori",
              "lw", "sw", "beq", "jal", "unsup"]
R_KINDS = (K_ADD, K_SUB, K_AND, K_OR, K_XOR)
I_KINDS = (K_ADDI, K_ANDI, K_ORI)
WRITES_RD = (K_ADD, K_SUB, K_AND, K_OR, K_XOR, K_ADDI, K_ANDI, K_ORI, K_LW, K_JAL)

SUPPORTED_OPCODES = (OP_RTYPE, OP_ITYPE, OP_LOAD, OP_STORE, OP_BRANCH, OP_JAL)
# Opcodes the core must treat as NOPs (SPEC: "everything else decodes to a NOP").
UNSUPPORTED_OPCODES = (0b0000000,   # all-zero word
                       0b0110111,   # lui
                       0b0010111,   # auipc
                       0b1100111,   # jalr
                       0b1110011,   # system
                       0b0001111,   # fence
                       0b0101111)   # amo

NOP = 0x00000013                    # addi x0, x0, 0
HALT = BEQ(0, 0, 0)                 # self-loop: the program "halts" here

Dec = namedtuple("Dec", "kind opcode rd rs1 rs2 imm writes_rd")


def sext(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v


def decode(instr):
    """Decode a 32-bit word. Opcode drives the architectural effect (it is what
    the ISS keys on); `kind` is the finer class used for coverage / reports."""
    op = instr & 0x7F
    rd = (instr >> 7) & 0x1F
    f3 = (instr >> 12) & 0x7
    rs1 = (instr >> 15) & 0x1F
    rs2 = (instr >> 20) & 0x1F
    f7 = (instr >> 25) & 0x7F
    imm_i = sext(instr >> 20, 12)
    imm_s = sext(((instr >> 25) << 5) | ((instr >> 7) & 0x1F), 12)
    imm_b = sext((((instr >> 31) & 1) << 12) | (((instr >> 7) & 1) << 11) |
                 (((instr >> 25) & 0x3F) << 5) | (((instr >> 8) & 0xF) << 1), 13)
    imm_j = sext((((instr >> 31) & 1) << 20) | (((instr >> 12) & 0xFF) << 12) |
                 (((instr >> 20) & 1) << 11) | (((instr >> 21) & 0x3FF) << 1), 21)
    kind, imm = K_UNSUP, 0
    if op == OP_RTYPE:
        kind = {(0, 0x00): K_ADD, (0, 0x20): K_SUB, (7, 0x00): K_AND,
                (6, 0x00): K_OR, (4, 0x00): K_XOR}.get((f3, f7), K_UNSUP)
    elif op == OP_ITYPE:
        kind = {0: K_ADDI, 7: K_ANDI, 6: K_ORI}.get(f3, K_UNSUP)
        imm = imm_i
    elif op == OP_LOAD:
        kind, imm = (K_LW if f3 == 2 else K_UNSUP), imm_i
    elif op == OP_STORE:
        kind, imm = (K_SW if f3 == 2 else K_UNSUP), imm_s
    elif op == OP_BRANCH:
        kind, imm = (K_BEQ if f3 == 0 else K_UNSUP), imm_b
    elif op == OP_JAL:
        kind, imm = K_JAL, imm_j
    # The ISS writes rd for every R / I / load / jal opcode, so the scoreboard
    # keys on the opcode, not on `kind`.
    writes = op in (OP_RTYPE, OP_ITYPE, OP_LOAD, OP_JAL)
    return Dec(kind, op, rd, rs1, rs2, imm, writes)


def is_halt(instr):
    """A word that jumps to itself: beq r, r, 0  or  jal rd, 0."""
    d = decode(instr)
    return (d.kind == K_BEQ and d.imm == 0 and d.rs1 == d.rs2) or (d.kind == K_JAL and d.imm == 0)


def listing(words):
    return "\n".join(f"    {4 * i:#06x}: {w:#010x}  {disasm(w)}" for i, w in enumerate(words))


def disasm(instr):
    d = decode(instr)
    n = KIND_NAMES[d.kind]
    if d.kind in R_KINDS:
        return f"{n} x{d.rd}, x{d.rs1}, x{d.rs2}"
    if d.kind in I_KINDS:
        return f"{n} x{d.rd}, x{d.rs1}, {d.imm}"
    if d.kind == K_LW:
        return f"lw x{d.rd}, {d.imm}(x{d.rs1})"
    if d.kind == K_SW:
        return f"sw x{d.rs2}, {d.imm}(x{d.rs1})"
    if d.kind == K_BEQ:
        return f"beq x{d.rs1}, x{d.rs2}, {d.imm}"
    if d.kind == K_JAL:
        return f"jal x{d.rd}, {d.imm}"
    return f"unsup {instr:#010x}"


# ------------------------------------------------------------ value classes
ALT_A = 0x55555555
ALT_B = 0xAAAAAAAA

VCLASSES = ["zero", "one", "ones", "msb", "maxpos", "alt", "small", "negsmall", "other"]


def vclass(v):
    """Class of a 32-bit operand value (corner-value coverage)."""
    v &= XMASK
    if v == 0:
        return "zero"
    if v == 1:
        return "one"
    if v == XMASK:
        return "ones"
    if v == 0x80000000:
        return "msb"
    if v == 0x7FFFFFFF:
        return "maxpos"
    if v in (ALT_A, ALT_B):
        return "alt"
    if v <= 0xFF:
        return "small"
    if v >= XMASK - 0xFF:
        return "negsmall"
    return "other"


ICLASSES = ["zero", "one", "minus1", "small_pos", "small_neg", "max", "min", "other"]


def iclass(imm):
    """Class of a signed 12-bit immediate."""
    if imm == 0:
        return "zero"
    if imm == 1:
        return "one"
    if imm == -1:
        return "minus1"
    if imm == 2047:
        return "max"
    if imm == -2048:
        return "min"
    if 2 <= imm <= 15:
        return "small_pos"
    if -16 <= imm <= -2:
        return "small_neg"
    return "other"


# Operand values worth testing on every ALU op. Pairs of these tell AND / OR /
# XOR / ADD / SUB apart, and hit carry, overflow and sign boundaries.
CORNERS = [0x00000000, 0x00000001, 0xFFFFFFFF, 0x80000000, 0x7FFFFFFF, 0x55555555,
           0xAAAAAAAA, 0x0000FFFF, 0xFFFF0000, 0x000000FF, 0xFFFFFF00, 0x00000002,
           0xFFFFFFFE, 0x80000001, 0x0F0F0F0F, 0xF0F0F0F0]

# 12-bit immediates: walk every bit, both signs, and the boundaries.
IMM_CORNERS = sorted({0, 1, -1, 2, -2, 3, 7, -8, 15, 16, -16, 0x55, -0x56, 0x2AA, -0x2AB,
                      0x7FF, -0x800, 0x7FE, -0x7FF, 0x400, -0x400, 0x100, -0x100}
                     | {1 << k for k in range(11)} | {-(1 << k) for k in range(12)})
