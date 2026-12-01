"""Project 1 -- RV32I core verification suite (capstone Track 1).

Architecture (see rv_env.py): a driver owns the clock/reset and installs
programs, a monitor reads the core's memory buses + the harness debug ports,
and a scoreboard runs the golden ISS in lock-step, comparing every cycle.

  test_bringup_smoke        packet smoke program, all 12 opcodes, via the new env
  test_alu_rtype            add sub and or xor on every pair of corner values
  test_alu_itype            addi andi ori: corner operands x every immediate bit/sign
  test_x0                   x0 reads 0 / ignores writes through every writing opcode
  test_memory               every dmem word, offset aliasing, negative offsets, st->ld
  test_branch_compare       beq: 32-bit compare, one-bit differences, x0, equal/same reg
  test_branch_offsets       beq forward / backward, every offset bit, sign extension
  test_jal                  jal link = pc+4, every offset bit, rd = x0, loops
  test_misaligned_targets   immediate bit 0/1 wiring (outside the aligned contract)
  test_unsupported_decode   everything outside the 12 opcodes is a NOP
  test_hazards              back-to-back dependences, store->load, jal->use
  test_pc_wrap              pc runs off the end of imem and wraps
  test_reset                synchronous reset mid-run, held, glitch, reset-cycle writes
  test_crv                  pyvsc constrained-random programs to coverage closure + soak

Run:   make            (Icarus)         make TESTCASE=test_x0         make SEED=7
Env:   SEED (default 1)   N_PROGRAMS (cap)   MIN_PROGRAMS   SOAK (programs after closure)
       RESET_PCT (programs that get a mid-run reset)   CRV_REQUIRE_CLOSURE (1 = fail if open)
       RESULTS_DIR (write coverage / stimulus reports there)
"""
import json
import os
import random
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (_HERE, os.path.dirname(_HERE)):            # tb/ and the repo root
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cocotb

from rv_env import RvEnv, ScoreboardError
from rv_isa import (ADD, SUB, AND, OR, XOR, ADDI, ANDI, ORI, LW, SW, BEQ, JAL, HALT, DMEM_WORDS,
                    KIND_NAMES, listing)
from crv import directed as D
from crv.sequences import ProgramGen

try:                                                  # coverage observes; it never decides pass / fail
    from coverage_model.rv_cov import RvCoverage
    COV = RvCoverage()
except Exception as _e:                               # noqa: BLE001
    print(f"coverage model unavailable ({_e!r}); running without it")
    COV = None

SEED = int(os.environ.get("SEED", 1))
N_PROGRAMS = int(os.environ.get("N_PROGRAMS", 150))
MIN_PROGRAMS = int(os.environ.get("MIN_PROGRAMS", 40))
SOAK = int(os.environ.get("SOAK", 20))
RESET_PCT = int(os.environ.get("RESET_PCT", 15))
REQUIRE_CLOSURE = os.environ.get("CRV_REQUIRE_CLOSURE", "0") == "1"
RESULTS_DIR = os.environ.get("RESULTS_DIR")


async def setup(dut, cov=None, full_every=4):
    env = RvEnv(dut, cov, full_every=full_every)
    await env.start()
    return env


async def run_set(env, programs):
    """Run every (name, words, dmem) to halt; name the program in any failure."""
    cycles = progs = 0
    for name, words, dmem in programs:
        try:
            cycles += await env.run_to_halt(words, dmem)
        except ScoreboardError as e:
            raise ScoreboardError(f"[{name}] {e}") from None
        progs += 1
    env.dut._log.info(f"{progs} programs, {cycles} cycles, all matched the ISS")


SMOKE = [ADDI(1, 0, 5), ADDI(2, 0, 3), ADD(3, 1, 2), SUB(4, 1, 2), AND(5, 1, 2), OR(6, 1, 2),
         XOR(7, 1, 2), ANDI(8, 1, 6), ORI(9, 2, 8), ADDI(13, 0, 1), ADDI(15, 0, 1), ADDI(10, 0, 256),
         SW(3, 10, 0), LW(11, 10, 0), BEQ(1, 2, 8), ADDI(12, 0, 99), BEQ(1, 1, 8), ADDI(13, 0, 77),
         JAL(14, 8), ADDI(15, 0, 55), HALT]


@cocotb.test()
async def test_bringup_smoke(dut):
    """The packet's smoke program (every opcode, beq taken / not, jal skip), now
    scored cycle by cycle, plus the known answers from SPEC.md."""
    env = await setup(dut, full_every=1)
    await env.run_to_halt(SMOKE, [0] * DMEM_WORDS)
    expect = {3: 8, 4: 2, 5: 1, 6: 7, 7: 6, 8: 4, 9: 11, 11: 8, 12: 99, 13: 1, 14: 0x4C, 15: 1}
    for r, v in expect.items():
        got = await env.read_reg(r)
        assert got == v, f"x{r} = {got}, SPEC.md says {v}"


@cocotb.test()
async def test_alu_rtype(dut):
    env = await setup(dut)
    await run_set(env, D.alu_rr())


@cocotb.test()
async def test_alu_itype(dut):
    env = await setup(dut)
    await run_set(env, D.alu_imm())


@cocotb.test()
async def test_x0(dut):
    env = await setup(dut, full_every=1)
    await run_set(env, D.x0_rules())


@cocotb.test()
async def test_memory(dut):
    env = await setup(dut, full_every=1)
    await run_set(env, D.memory_walk())


@cocotb.test()
async def test_branch_compare(dut):
    env = await setup(dut, full_every=1)
    await run_set(env, D.branch_bitdiff())


@cocotb.test()
async def test_branch_offsets(dut):
    env = await setup(dut, full_every=2)
    await run_set(env, D.branch_forward())
    await run_set(env, D.branch_offset_bits())
    await run_set(env, D.loops())


@cocotb.test()
async def test_jal(dut):
    env = await setup(dut, full_every=2)
    await run_set(env, D.jal_forward())
    await run_set(env, D.jal_offset_bits())


@cocotb.test()
async def test_misaligned_targets(dut):
    """Misaligned offsets can hop over HALT, so these run a fixed number of cycles."""
    env = await setup(dut, full_every=1)
    for name, words, dmem in D.misaligned_targets():
        try:
            await env.run_program(words, cycles=90, dmem=dmem)
        except ScoreboardError as e:
            raise ScoreboardError(f"[{name}] {e}") from None


@cocotb.test()
async def test_unsupported_decode(dut):
    env = await setup(dut, full_every=1)
    await run_set(env, D.unsupported_nops())


@cocotb.test()
async def test_hazards(dut):
    env = await setup(dut, full_every=1)
    await run_set(env, D.hazard_chains())


@cocotb.test()
async def test_pc_wrap(dut):
    env = await setup(dut, full_every=8)
    words, cycles = D.pc_wrap_program()
    await env.run_program(words, cycles=cycles)


@cocotb.test()
async def test_reset(dut):
    env = await setup(dut, full_every=1)
    dm = D.corner_dmem()
    prog = [ADDI(1, 1, 1), LW(2, 0, 12), ADD(3, 1, 2), SW(3, 0, 20), JAL(4, 8), ADDI(31, 31, 1),
            BEQ(1, 1, 8), ADDI(30, 30, 1), ADDI(5, 5, 7), SUB(6, 5, 1), SW(6, 0, 24), LW(7, 0, 24), HALT]
    # synchronous reset mid-run: pc -> 0 on the edge, the in-flight instruction still retires
    for hold in (1, 2, 3):
        for stop in (1, 2, 4, 5, 7, 9, 11):
            await env.load(prog, dm)
            await env.run(stop)
            await env.run(hold, rst=True)
            await env.run(len(prog) + 3)
            await env.compare_all()
    # word 0 executes on every reset edge (writes are not gated): non-idempotent word 0
    for w0 in (ADDI(1, 1, 1), SW(1, 0, 16), JAL(5, 8), ADD(2, 2, 1), LW(1, 1, 0)):
        await env.load([w0, ADDI(9, 9, 1), HALT], dm)
        await env.run(4, rst=True)
        await env.run(4)
        await env.compare_all()
    # reset is synchronous: a pulse that never spans a clock edge changes nothing
    await env.load(prog, dm)
    await env.run(6)
    await env.reset_glitch()
    await env.run(len(prog))
    await env.compare_all()


@cocotb.test()
async def test_crv(dut):
    """Constrained-random programs (pyvsc choices + oracle-aware sequencer) until the
    functional-coverage model closes, then a short soak. Every program is scored
    cycle by cycle against the ISS; a few get a reset injected mid-run."""
    random.seed(SEED)                                  # pyvsc draws from the global random module
    rng = random.Random(SEED)
    env = await setup(dut, cov=COV, full_every=4)
    gen = ProgramGen(rng)
    t0 = time.time()
    closed_at = None
    n = 0
    resets = 0
    while n < N_PROGRAMS:
        await env.prepare()                            # park pc, let the old instruction finish
        words, dmem, mode = gen.generate(env.iss.regs)
        try:
            if rng.randrange(100) < RESET_PCT:         # reset injected mid-run: no halt guarantee,
                resets += 1                            # so run a fixed number of cycles afterwards
                await env.install(words, dmem)
                await env.run(rng.randint(0, len(words)))
                await env.run(rng.choice((1, 1, 2, 3, 4)), rst=True)
                await env.run(rng.randint(5, 40))
                await env.compare_all()
            else:
                await env.run_to_halt(words, dmem, prepared=True)
        except ScoreboardError as e:
            raise ScoreboardError(f"SEED={SEED} program #{n} ({mode}): {e}\n{listing(words)}") from None
        n += 1
        if COV is not None:
            COV.checkpoint(n)
            if closed_at is None and n >= MIN_PROGRAMS and COV.closed():
                closed_at = n
            if closed_at is not None and n >= closed_at + SOAK:
                break

    dut._log.info(f"{n} random programs ({resets} with a mid-run reset) in {time.time() - t0:.1f}s, "
                  f"{env.cycles} cycles; instruction mix {dict(env.stats)}")
    if COV is not None:
        try:
            dut._log.info(COV.report())
            dut._log.info("coverage vs programs:\n" + COV.curve_rows(every=max(1, len(COV.curve) // 12)))
            dut._log.info("last bins to close: " + ", ".join(f"{b}@{c}" for b, c in COV.last_to_close(8)))
            dut._log.info("closed after %s programs" % closed_at if closed_at else "coverage NOT closed")
            if RESULTS_DIR:
                os.makedirs(RESULTS_DIR, exist_ok=True)
                with open(os.path.join(RESULTS_DIR, f"coverage_seed{SEED}.json"), "w") as f:
                    json.dump({"seed": SEED, "programs": n, "closed_at": closed_at,
                               "coverage": COV.as_dict(), "stimulus": dict(env.stats)}, f, indent=1)
                COV.export_yaml(os.path.join(RESULTS_DIR, f"coverage_seed{SEED}.yml"))
        except Exception as e:                         # noqa: BLE001  reporting must not fail the run
            dut._log.warning(f"coverage report skipped: {e!r}")
        if REQUIRE_CLOSURE:
            assert closed_at is not None, f"coverage did not close in {n} programs; holes: {COV.holes()}"
