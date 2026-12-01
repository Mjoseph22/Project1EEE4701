"""Passive pin-only monitor; no reference model or driver dependency."""
from dataclasses import dataclass
from typing import Optional
from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly


def value(signal):
    return int(signal.value) if signal.value.is_resolvable else None


@dataclass(frozen=True)
class FifoState:
    count: Optional[int]
    full: Optional[int]
    empty: Optional[int]
    rd_data: Optional[int]  # raw output; can be stale or unresolved when empty

    @property
    def head(self):
        return self.rd_data if self.empty == 0 else None


@dataclass(frozen=True)
class FifoObservation:
    cycle: int
    rst_n: Optional[int]
    wr_en: Optional[int]
    rd_en: Optional[int]
    wr_data: Optional[int]
    before: FifoState
    after: FifoState


class FifoMonitor:
    """One consumer of sample(), or run(callback), per monitor instance.

    Sample inputs and pre-state at falling-edge ReadOnly, then outputs at
    rising-edge ReadOnly. Inputs must stay stable over this half-cycle.
    Arm before the falling edge. callback is synchronous and must not drive.
    """
    def __init__(self, dut):
        self.dut = dut
        self.cycles = 0

    def state(self):
        return FifoState(*(value(getattr(self.dut, name))
                           for name in ("count", "full", "empty", "rd_data")))

    async def sample(self):
        await FallingEdge(self.dut.clk)
        await ReadOnly()
        inputs = [value(getattr(self.dut, name))
                  for name in ("rst_n", "wr_en", "rd_en", "wr_data")]
        before = self.state()
        await RisingEdge(self.dut.clk)
        await ReadOnly()
        self.cycles += 1
        return FifoObservation(self.cycles, *inputs, before, self.state())

    async def run(self, callback):
        while True:
            callback(await self.sample())
