"""pyvsc stimulus model for the RV32I core.

Two randomized objects, split by how often they are drawn (pyvsc's solver costs
~0.9 ms per call plus ~0.3 ms per constrained field, so per-instruction fields
are kept to the ones that carry the stimulus):

  InstrTxn  one per instruction.  The *choices*: which kind (weights depend on the
            program's mode), which registers, which immediate class / raw value,
            which data word, how far a branch / jump skips, whether a beq should be
            taken. Never a raw encoding.
  Knobs     one per program.  The program's "personality": how often x0 is used,
            how often an instruction reads the register written just before it
            (back-to-back dependences), how often offsets alias, ... The sequencer
            makes the cheap per-instruction yes/no draws against these percentages
            with the seeded Python RNG.

Turning a choice into an encodable, legal instruction needs the live machine
state (what do the registers hold? is this address aligned? would this beq be
taken?), so that part lives in the sequence (crv/sequences.py), which owns a
running copy of the golden model.

Why one InstrTxn class per mode, built by a factory: the pinned pyvsc (0.9.5)
applies a `dist` unconditionally even inside a false `implies` guard (see the
FIFO project's fifo_txn.py). So instead of one class with a `mode` field and
guarded distributions, each mode is its own class with its own static weights.
"""
import vsc

from rv_isa import (K_ADD, K_SUB, K_AND, K_OR, K_XOR, K_ADDI, K_ANDI, K_ORI, K_LW, K_SW,
                    K_BEQ, K_JAL, K_UNSUP)

#                add sub and or xor addi andi ori lw  sw  beq jal unsup   (percent, sums to 100)
MODE_WEIGHTS = {
    "mixed": [7, 7, 6, 6, 6, 9, 5, 5, 14, 10, 12, 8, 5],
    "alu":   [11, 11, 10, 10, 10, 12, 8, 8, 8, 4, 3, 2, 3],
    "mem":   [4, 3, 3, 3, 3, 6, 2, 2, 28, 28, 6, 3, 9],
    "ctrl":  [5, 5, 4, 4, 4, 9, 3, 3, 8, 5, 24, 20, 6],
}
assert all(len(w) == 13 and sum(w) == 100 for w in MODE_WEIGHTS.values())
assert [K_ADD, K_SUB, K_AND, K_OR, K_XOR, K_ADDI, K_ANDI, K_ORI, K_LW, K_SW, K_BEQ, K_JAL, K_UNSUP] == list(range(13))

# Immediate class weights (percent): zero, +1, -1, small+, small-, max, min, other
ICLS_WEIGHTS = [8, 7, 8, 12, 12, 9, 9, 35]
# Forward skip, in words, for beq / jal
SKIP_WEIGHTS = {1: 30, 2: 20, 3: 14, 4: 10, 5: 8, 6: 6, 7: 4, 8: 4, 10: 2, 12: 2}


def _dist(field, weights):
    items = weights.items() if isinstance(weights, dict) else enumerate(weights)
    vsc.dist(field, [vsc.weight(v, w) for v, w in items if w])


def make_txn_class(weights):
    """A pyvsc transaction class whose instruction-kind distribution is `weights`."""

    @vsc.randobj
    class InstrTxn:
        def __init__(self):
            self.kind = vsc.rand_uint8_t()
            self.rd = vsc.rand_bit_t(5)
            self.rs1 = vsc.rand_bit_t(5)
            self.rs2 = vsc.rand_bit_t(5)
            self.icls = vsc.rand_uint8_t()        # immediate class (see ICLS_WEIGHTS)
            self.imm_raw = vsc.rand_bit_t(12)
            self.word = vsc.rand_bit_t(6)         # data-memory word for lw / sw
            self.skip = vsc.rand_uint8_t()        # forward distance of beq / jal, in words
            self.tk = vsc.rand_bit_t(1)           # want this beq taken

        @vsc.constraint
        def c_choices(self):
            _dist(self.kind, weights)
            _dist(self.icls, ICLS_WEIGHTS)
            _dist(self.skip, SKIP_WEIGHTS)
            _dist(self.tk, {1: 45, 0: 55})
            self.rd != 0                           # x0 is chosen on purpose by the sequencer
            self.rs1 != 0
            self.rs2 != 0

    return InstrTxn


@vsc.randobj
class Knobs:
    """Per-program percentages (0..100)."""

    def __init__(self):
        self.rd0_pct = vsc.rand_uint8_t()     # destination is x0
        self.rs0_pct = vsc.rand_uint8_t()     # a source is x0
        self.prev_pct = vsc.rand_uint8_t()    # a source is the register written just before
        self.alias_pct = vsc.rand_uint8_t()   # lw / sw offset carries aliasing high bits
        self.neg_pct = vsc.rand_uint8_t()     # lw / sw offset is negative
        self.base_pct = vsc.rand_uint8_t()    # lw / sw through a base register
        self.lap_pct = vsc.rand_uint8_t()     # forward offset gains extra 256-byte laps
        self.back_pct = vsc.rand_uint8_t()    # beq is a not-taken backward branch
        self.zero_pct = vsc.rand_uint8_t()    # beq is a not-taken offset-0 branch
        self.loop_pct = vsc.rand_uint8_t()    # a counted-loop gadget is placed

    @vsc.constraint
    def c_knobs(self):
        self.rd0_pct <= 12
        self.rs0_pct >= 2
        self.rs0_pct <= 14
        self.prev_pct >= 10
        self.prev_pct <= 60
        self.alias_pct <= 40
        self.neg_pct >= 5
        self.neg_pct <= 40
        self.base_pct <= 30
        self.lap_pct <= 20
        self.back_pct <= 20
        self.zero_pct <= 8
        self.loop_pct >= 1
        self.loop_pct <= 10


def make_txns():
    """One transaction object per mode, plus the per-program knobs."""
    return {mode: make_txn_class(w)() for mode, w in MODE_WEIGHTS.items()}, Knobs()
