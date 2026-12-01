"""HW4 falling-edge driving, decoupled from prediction and observation."""
from dataclasses import dataclass
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, ReadOnly


@dataclass(frozen=True)
class FifoTransaction:
    wr_en: int = 0
    rd_en: int = 0
    wr_data: int = 0
    reset: bool = False


class FifoDriver:
    """Single producer only. Inputs remain stable until the next cycle call.

    Drive on falling edge; return in ReadOnly after the next rising edge.
    No prediction, acceptance decisions, monitoring, or coverage is performed.
    Call cycle every cycle (including idle) when requests must not repeat.
    """
    def __init__(self, dut):
        self.dut = dut
        self.width = len(dut.wr_data)
        self.clock = None

    def start_clock(self, period_ns=10):
        self.dut.clk.value = 0
        self.dut.rst_n.value = 0
        self.dut.wr_en.value = self.dut.rd_en.value = self.dut.wr_data.value = 0
        self.clock = cocotb.start_soon(Clock(self.dut.clk, period_ns, units="ns").start())

    async def cycle(self, transaction=None, *, wr_en=0, rd_en=0,
                    wr_data=0, reset=False):
        if transaction is not None:
            if (wr_en, rd_en, wr_data, reset) != (0, 0, 0, False):
                raise ValueError("Use a transaction OR keyword fields")
            wr_en, rd_en, wr_data, reset = (transaction.wr_en, transaction.rd_en,
                                           transaction.wr_data, transaction.reset)
        if wr_en not in (0, 1) or rd_en not in (0, 1) or reset not in (0, 1):
            raise ValueError("Controls must be binary")
        if not isinstance(wr_data, int) or not 0 <= wr_data < (1 << self.width):
            raise ValueError("wr_data must fit the physical data port")
        await FallingEdge(self.dut.clk)
        self.dut.rst_n.value = int(not reset)
        self.dut.wr_en.value = int(wr_en)
        self.dut.rd_en.value = int(rd_en)
        self.dut.wr_data.value = wr_data
        await RisingEdge(self.dut.clk)
        await ReadOnly()

    async def reset(self, cycles=1):
        if not isinstance(cycles, int) or cycles < 1:
            raise ValueError("Reset requires at least one edge")
        for _ in range(cycles):
            await self.cycle(reset=True)
