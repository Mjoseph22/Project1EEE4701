"""Layered testbench environment for the RV32I core (capstone Track 1).

  Driver      owns the clock and reset, installs programs and data
  Monitor     reads the core's memory-bus wires (imem_addr, dmem_we, ...) and the
              architectural state through the harness debug ports
  Scoreboard  runs the golden ISS (models.rv32i_model.RV32I) in lock-step: every
              clock the DUT's observable behaviour must equal the ISS's
  RvEnv       wires the three together; an optional coverage collector hangs off it

Why the clock is driven by hand, not with cocotb's free-running Clock:
the debug ports are combinational reads that each need a settle step. A
free-running clock would let edges happen in the middle of a 31-register
compare. Here simulated time only advances when this file advances it, so a
compare is always a snapshot of one cycle.

What is checked, every cycle (see Scoreboard below):
  before the edge   imem_addr == ISS pc;  imem_rdata == the word we installed;
                    dmem_we / dmem_addr / dmem_wdata match what the instruction
                    must drive (a store drives all three, anything else drives we=0)
  after the edge    the register the instruction wrote == ISS; for a store, the
                    memory word == ISS; imem_addr == ISS pc
  every N cycles    all 31 registers + x0 == ISS; at program end, also all of dmem

Harness facts the model has to reproduce (found by probing, SPEC.md is silent):
  * regs and dmem are NOT gated by rst_n -- the instruction at the current pc
    still executes on a reset edge, only pc is forced to 0. The model does
    step(); pc = 0 on a reset cycle.
  * the register file is not reset, so it is X until written. A bring-up program
    zeroes every register before anything is compared.
  * imem is preloaded from program.hex at time 0; programs are installed by
    writing u_imem.mem[] from cocotb (the same thing $readmemh does).
"""
from collections import Counter

from cocotb.triggers import Timer

from models.rv32i_model import RV32I
from rv_isa import (DMEM_WORDS, IMEM_WORDS, HALT, XMASK, OP_BRANCH, OP_LOAD, OP_STORE,
                    ADDI, KIND_NAMES, decode, disasm, is_halt)

CLK_NS = 1          # a clock phase is 1 ns of settle time; absolute time is irrelevant


class ScoreboardError(AssertionError):
    """The DUT disagreed with the golden model (or showed X where it must not)."""


def val(handle, what):
    """Integer value of a signal; X/Z is a failure, not a zero."""
    v = handle.value
    if not v.is_resolvable:
        raise ScoreboardError(f"{what} is X/Z ({v}) -- an unwritten or undriven value reached it")
    return int(v)


class Retire:
    """What one clock edge did, as the model sees it (fed to coverage)."""
    __slots__ = ("cycle", "pc", "instr", "d", "a", "b", "taken", "pc_next", "rst",
                 "addr", "word", "result")


def zero_regs_program():
    """addi x1..x31, x0, 0 then halt: gives the X-initialised register file a known value."""
    return [ADDI(i, 0, 0) for i in range(1, 32)] + [HALT]


class RvEnv:
    def __init__(self, dut, cov=None, full_every=4):
        self.dut = dut
        self.cov = cov
        self.full_every = full_every        # compare every register each N cycles (0 = only at the end)
        self.iss = RV32I()
        self.pc_known = False               # pc is X in the DUT until the first reset edge
        self.regs_known = False             # False until the bring-up program has run
        self.cycles = 0
        self.stats = Counter()

    # ------------------------------------------------------------------ driver
    async def _rise(self):
        """Rising edge, then settle. The clock stays HIGH while the scoreboard reads
        the state the edge produced, so a core that updated on the falling edge
        (or late) would still show its old state here."""
        self.dut.clk.value = 1
        await Timer(CLK_NS, units="ns")

    async def _fall(self):
        self.dut.clk.value = 0
        await Timer(CLK_NS, units="ns")

    async def start(self):
        """Power-up: drive every input, then run the bring-up program."""
        dut = self.dut
        dut.clk.value = 0
        dut.rst_n.value = 0
        dut.dbg_sel.value = 0
        dut.dbg_dmem_idx.value = 0
        await Timer(CLK_NS, units="ns")
        await self.load(zero_regs_program(), dmem=[0] * DMEM_WORDS)
        await self.run(len(zero_regs_program()) + 1)
        self.regs_known = True
        await self.compare_all()

    async def load(self, words, dmem=None):
        """Install a program (and optionally all of data memory) while in reset.

        Two reset edges: the first lets the old instruction finish what it was
        doing and parks pc at 0; the new program is then written; the second
        edge runs word 0 of the NEW program once (writes are ungated -- see the
        module docstring) so the model replays exactly what the DUT did.
        """
        await self.prepare()
        await self.install(words, dmem)

    async def prepare(self):
        """First reset edge of a load. A sequence that builds its program from
        the model's register file calls this first, so it sees the final state."""
        await self.cycle(rst=True)

    async def install(self, words, dmem=None):
        """Write the program / data, then take the second reset edge (see load)."""
        assert len(words) <= IMEM_WORDS, "program longer than the 64-word imem"
        dut = self.dut
        padded = [w & XMASK for w in words] + [0] * (IMEM_WORDS - len(words))
        for i, w in enumerate(padded):
            dut.u_imem.mem[i].value = w
        self.iss.imem = padded
        if dmem is not None:
            assert len(dmem) == DMEM_WORDS
            for i, v in enumerate(dmem):
                dut.u_dmem.mem[i].value = v & XMASK
                self.iss.dmem[i] = v & XMASK
        await Timer(CLK_NS, units="ns")
        await self.cycle(rst=True)

    async def run(self, n, rst=False):
        for _ in range(n):
            await self.cycle(rst=rst)

    async def run_program(self, words, cycles=None, dmem=None):
        """Install, run a fixed number of cycles, compare the complete state at the end."""
        await self.load(words, dmem)
        await self.run(cycles if cycles is not None else len(words) + 4)
        await self.compare_all()

    async def run_to_halt(self, words, dmem=None, max_cycles=2000, tail=3, prepared=False):
        """Install `words` (the last word must jump to itself), run until the golden
        model reaches it, spin `tail` more cycles in the halt loop, then compare
        the complete state. The ISS decides when to stop, never the DUT.
        prepared=True: prepare() was already called (the program was built from
        the model's state after it)."""
        assert is_halt(words[-1]), "program must end with a self-loop"
        halt_idx = len(words) - 1
        if prepared:
            await self.install(words, dmem)
        else:
            await self.load(words, dmem)
        n = 0
        while ((self.iss.pc >> 2) % IMEM_WORDS) != halt_idx:
            if n >= max_cycles:
                raise RuntimeError(f"testbench bug: program did not reach HALT in {max_cycles} cycles")
            await self.cycle()
            n += 1
        await self.run(tail)
        await self.compare_all()
        return n

    async def reset_glitch(self):
        """rst_n pulses low and returns high with no clock edge in between.
        Reset is synchronous, so nothing may happen."""
        self.dut.rst_n.value = 0
        await Timer(CLK_NS, units="ns")
        self.dut.rst_n.value = 1
        await Timer(CLK_NS, units="ns")
        self._check_pc("after an rst_n glitch with no clock edge (reset must be synchronous)")

    # ------------------------------------------------------------------ monitor
    async def read_reg(self, i):
        self.dut.dbg_sel.value = i
        await Timer(CLK_NS, units="ns")
        return val(self.dut.dbg_reg, f"x{i}")

    async def read_dmem(self, idx):
        self.dut.dbg_dmem_idx.value = idx
        await Timer(CLK_NS, units="ns")
        return val(self.dut.dbg_dmem_data, f"dmem[{idx}]")

    # --------------------------------------------------------------- scoreboard
    def _where(self, pc=None, instr=None):
        if pc is None:
            pc, instr = self.iss.pc, self.iss.imem[(self.iss.pc >> 2) % IMEM_WORDS]
        return f"cycle {self.cycles} pc={pc:#x} [{disasm(instr)}]"

    def _fail(self, msg, pc=None, instr=None):
        raise ScoreboardError(f"{self._where(pc, instr)}: {msg}")

    def _check_pc(self, why):
        got = val(self.dut.imem_addr, "imem_addr")
        if got != self.iss.pc:
            raise ScoreboardError(f"cycle {self.cycles}: pc = {got:#x}, ISS {self.iss.pc:#x} {why}")

    def _pre_check(self, pc, instr, d, a, b):
        """Before the edge: what the core is driving on its memory buses."""
        dut = self.dut
        got = val(dut.imem_addr, "imem_addr")
        if got != pc:
            self._fail(f"imem_addr = {got:#x}, ISS pc {pc:#x}", pc, instr)
        got = val(dut.imem_rdata, "imem_rdata")
        if got != instr:
            self._fail(f"imem_rdata = {got:#010x}, installed {instr:#010x} (program load broken)", pc, instr)
        we = val(dut.dmem_we, "dmem_we")
        if d.opcode == OP_STORE:
            want_addr = (a + d.imm) & XMASK
            if we != 1:
                self._fail("store did not assert dmem_we", pc, instr)
            got = val(dut.dmem_addr, "dmem_addr")
            if got != want_addr:
                self._fail(f"store address {got:#x}, expected rs1+imm = {want_addr:#x}", pc, instr)
            got = val(dut.dmem_wdata, "dmem_wdata")
            if got != b:
                self._fail(f"store data {got:#x}, expected x{d.rs2} = {b:#x}", pc, instr)
        else:
            if we != 0:
                self._fail("dmem_we asserted by a non-store instruction", pc, instr)
            if d.opcode == OP_LOAD:
                want_addr = (a + d.imm) & XMASK
                got = val(dut.dmem_addr, "dmem_addr")
                if got != want_addr:
                    self._fail(f"load address {got:#x}, expected rs1+imm = {want_addr:#x}", pc, instr)

    async def _post_check(self, rec):
        """After the edge: the instruction's architectural effect."""
        d = rec.d
        iss = self.iss
        if d.writes_rd and d.rd != 0:
            got = await self.read_reg(d.rd)
            want = iss.reg(d.rd)
            if got != want:
                self._fail(f"x{d.rd} = {got:#x}, ISS {want:#x}", rec.pc, rec.instr)
        elif d.opcode == OP_STORE:
            got = await self.read_dmem(rec.word)
            want = iss.dmem[rec.word]
            if got != want:
                self._fail(f"dmem[{rec.word}] = {got:#x}, ISS {want:#x}", rec.pc, rec.instr)
        self._check_pc(f"after [{disasm(rec.instr)}] at {rec.pc:#x}")

    async def compare_regs(self):
        """x0 reads zero and every other register equals the ISS."""
        bad = []
        for i in range(32):
            got = await self.read_reg(i)
            want = self.iss.reg(i)
            if got != want:
                bad.append(f"x{i}: DUT {got:#x} ISS {want:#x}")
        if bad:
            raise ScoreboardError(f"cycle {self.cycles}: register file differs -- " + "; ".join(bad[:6]))

    async def compare_dmem(self):
        bad = []
        for i in range(DMEM_WORDS):
            got = await self.read_dmem(i)
            if got != self.iss.dmem[i]:
                bad.append(f"dmem[{i}]: DUT {got:#x} ISS {self.iss.dmem[i]:#x}")
        if bad:
            raise ScoreboardError(f"cycle {self.cycles}: data memory differs -- " + "; ".join(bad[:6]))

    async def compare_all(self):
        self._check_pc("at the final state compare")
        await self.compare_regs()
        await self.compare_dmem()

    # -------------------------------------------------------------- one clock
    async def cycle(self, rst=False):
        """Drive one clock with the scoreboard in lock-step.

        On a reset cycle the instruction at the current pc still executes (its
        register / memory writes are not gated by rst_n); only pc is forced to 0.
        """
        dut, iss = self.dut, self.iss
        dut.rst_n.value = 0 if rst else 1
        await Timer(CLK_NS, units="ns")
        known = self.pc_known
        rec = None
        if known:
            pc = iss.pc
            instr = iss.imem[(pc >> 2) % IMEM_WORDS]
            d = decode(instr)
            a, b = iss.reg(d.rs1), iss.reg(d.rs2)
            self._pre_check(pc, instr, d, a, b)
        elif not rst:
            raise ScoreboardError("pc is X but reset has been released")

        await self._rise()

        if known:
            iss.step()
            rec = Retire()
            rec.cycle, rec.pc, rec.instr, rec.d, rec.a, rec.b = self.cycles, pc, instr, d, a, b
            rec.taken = d.opcode == OP_BRANCH and a == b
            rec.pc_next = iss.pc
            rec.rst = rst
            rec.addr = (a + d.imm) & XMASK
            rec.word = (rec.addr >> 2) % DMEM_WORDS
            rec.result = iss.reg(d.rd) if (d.writes_rd and d.rd) else None
            if rst:
                iss.pc = 0
            self.stats[KIND_NAMES[d.kind]] += 1
        else:
            iss.pc = 0                      # first reset edge: pc X -> 0, nothing executed
            self.pc_known = True
        self.cycles += 1

        if rec is not None:
            await self._post_check(rec)
        else:
            self._check_pc("after the first reset edge")
        if self.cov is not None:                # coverage observes; it must never fail a run
            try:
                self.cov.sample(rec, rst)
            except Exception as e:              # noqa: BLE001
                self.dut._log.warning(f"coverage sampling disabled: {e!r}")
                self.cov = None
        if self.regs_known and self.full_every and self.cycles % self.full_every == 0:
            await self.compare_regs()
        await self._fall()
