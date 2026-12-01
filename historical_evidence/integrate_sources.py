from pathlib import Path
p=Path('Project1_Final/tb/fifo_env.py'); s=p.read_text()
a=s.index('class FifoDriver:'); b=s.index('class FifoScoreboard:')
s=s[:a]+s[b:]
s=s.replace('from models.fifo_model import FifoModel','from models.fifo_model import FifoModel\nfrom tb.driver import FifoDriver, FifoTransaction\nfrom tb.monitor import FifoMonitor')
s=s.replace('self.history.append(obs)','self.history.append(obs)')
s=s.replace('f"first divergence at cycle {obs.cycle}: "', 'f"seed={os.environ.get(\"SEED\", \"1\")} first divergence at cycle {obs.cycle}: "')
# Avoid nested quote ambiguity for Python 3.12 and earlier.
s=s.replace('os.environ.get("SEED", "1")', "os.environ.get('SEED', '1')")
s=s.replace('self.cov = coverage','self.cov = coverage\n        self.initialized = False\n        dut.clk.value = 0\n        dut.rst_n.value = 0\n        dut.wr_en.value = dut.rd_en.value = dut.wr_data.value = 0\n        self.clock = cocotb.start_soon(Clock(dut.clk, 10, units="ns").start())')
s=s.replace('await self.drv.reset()\n        self.sb.model.reset()', 'await self.cycle(rst=1)\n        await self.cycle(rst=1)')
s=s.replace('await self.drv.drive(stim)\n        obs = self.mon.capture()', '''sampler = cocotb.start_soon(self.mon.sample())
        await self.drv.cycle(FifoTransaction(stim.wr_en, stim.rd_en, stim.wr_data, bool(stim.rst)))
        raw = await sampler
        context = f"seed={os.environ.get('SEED', '1')} cycle={raw.cycle} recent={list(self.sb.history)}"
        assert raw.rst_n in (0, 1), f"unknown reset {raw}; {context}"
        assert raw.wr_en in (0, 1) and raw.rd_en in (0, 1) and raw.wr_data is not None, f"unknown inputs {raw}; {context}"
        if self.initialized:
            expected = (self.model.count, int(self.model.full), int(self.model.empty))
            observed = (raw.before.count, raw.before.full, raw.before.empty)
            assert observed == expected, f"pre-state expected={expected} observed={observed}; {context}"
            if not self.model.empty:
                assert raw.before.head == self.model.head, f"consumed/valid head expected={self.model.head} observed={raw.before.head}; {context}"
        obs = Observed(raw.cycle, 1 - raw.rst_n, raw.wr_en, raw.rd_en, raw.wr_data,
                       raw.after.count, raw.after.full, raw.after.empty, raw.after.rd_data)
        self.initialized = True''')
p.write_text(s)
p=Path('Project1_Final/tb/test_fifo.py'); s=p.read_text(); s=s.replace('import json','import hashlib\nimport vsc\nimport json',1)
s=s.replace('txn = FifoTxn(WIDTH)', 'txn = FifoTxn(WIDTH)\n    txn.set_randstate(vsc.RandState.mkFromSeed(SEED))')
s=s.replace('cov.checkpoint(cycle)\n\n    summary', 'stats._close_run(None)\n    cov.close_burst(None)\n    cov.checkpoint(cycle)\n\n    summary')
s=s.replace('"coverage": cov.as_dict(), "stimulus": stats.as_dict()', '"coverage": cov.as_dict(), "stimulus": stats.as_dict(),\n                       "stimulus_sha256": hashlib.sha256(json.dumps(cov.trace).encode()).hexdigest()')
p.write_text(s)
