"""Person 1 integration checks using the unchanged course golden model.

This test adapter is not Person 2's production scoreboard or coverage collector.
"""
import os
import cocotb
from cocotb.clock import Clock
from models.fifo_model import FifoModel
from tb.driver import FifoDriver, FifoTransaction
from tb.monitor import FifoMonitor


@cocotb.test()
async def directed_components(dut):
    width, depth = int(os.environ['WIDTH']), int(os.environ['DEPTH'])
    assert len(dut.wr_data) == width
    mask = (1 << width) - 1
    model = FifoModel(width, depth)
    driver, monitor = FifoDriver(dut), FifoMonitor(dut)
    dut.clk.value = 0
    dut.rst_n.value = 0
    dut.wr_en.value = 0
    dut.rd_en.value = 0
    dut.wr_data.value = 0
    clock = cocotb.start_soon(Clock(dut.clk, 10, units='ns').start())
    observations = []
    watcher = cocotb.start_soon(monitor.run(observations.append))
    cycles = 0
    writes = reads = 0

    def check(state):
        assert (state.count, state.full, state.empty) == (
            model.count, int(model.full), int(model.empty)), state
        if not model.empty:
            assert state.head == model.head, (state, model.head)

    async def step(wr=0, rd=0, data=0, reset=False):
        nonlocal cycles, writes, reads
        # Independent sample coroutine completes in the same ReadOnly phase;
        # await its explicit completion via a per-cycle monitor in addition
        # to validating the continuous callback stream on the following edge.
        sampler = cocotb.start_soon(FifoMonitor(dut).sample())
        await driver.cycle(FifoTransaction(wr, rd, data & mask, reset))
        obs = await sampler
        assert (obs.rst_n, obs.wr_en, obs.rd_en, obs.wr_data) == (
            int(not reset), wr, rd, data & mask)
        if cycles:
            check(obs.before)
        if reset:
            model.reset()
        else:
            w, r = model.step(wr, data & mask, rd)
            writes += int(w)
            reads += int(r)
        check(obs.after)
        cycles += 1

    try:
        await step(reset=True)
        await step(reset=True)
        await step()
        await step(rd=1)
        await step(1, 1, mask)  # empty: only write accepted
        await step(1, 1, 0)     # replacement at occupancy one
        await step(rd=1)
        for lap in range(3):
            for i in range(depth):
                await step(1, 0, lap * 17 + i)
            await step()  # full idle
            await step(1, 0, mask)  # full write rejected
            await step(1, 1, mask)  # full: only read accepted
            for _ in range(depth - 1):
                await step(rd=1)
            await step(rd=1)
        for i in range(max(1, depth // 2)):
            await step(1, 0, i)
        for i in range(3 * depth):
            await step(1, 1, i * 31)
        for _ in range(depth):
            await step(rd=1)
        for i in range(depth):
            await step(1, 0, i ^ mask)
        await step(1, 1, mask, reset=True)
        await step(1, 0, mask)
        await step(rd=1)
        await step()
        # Wait for continuous monitor's last callback without adding a clock.
        from cocotb.triggers import Timer
        await Timer(1, units='ns')
        assert len(observations) == cycles
        assert [o.cycle for o in observations] == list(range(1, cycles + 1))
        assert observations[-1].after.empty == 1
        for bad in (-1, 1 << width):
            try:
                await driver.cycle(wr_data=bad)
            except ValueError:
                pass
            else:
                assert False, 'Invalid data accepted'
        dut._log.info('P1_RESULT width=%d depth=%d cycles=%d writes=%d reads=%d observations=%d',
                      width, depth, cycles, writes, reads, len(observations))
    finally:
        watcher.cancel()
        clock.cancel()
