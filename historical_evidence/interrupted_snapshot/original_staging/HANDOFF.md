# Person 1 handoff

Location: `/home/natalia/craft-vv-student/code/tb/fifo_project1`.
The directory is provisional under the course `tb/<name>` convention; obtain
the missing Project 1 packet before final submission. No Git metadata is present.

## Person 2: monitor and checker
Import `FifoMonitor` from `tb.monitor`. Arm `monitor.run(callback)` before the
falling edge. The synchronous callback receives immutable `FifoObservation`:
`cycle, rst_n, wr_en, rd_en, wr_data, before, after`. State fields are
`count, full, empty, rd_data`; `head` is None unless empty=0. Unresolved raw
signals are None. The first pre-reset state may be unknown. Do not mask unknown
post-reset flags or valid head values; fail the checker on those conditions.

The falling-edge ReadOnly sample captures the settled requests and state before
the active edge; rising-edge ReadOnly captures outputs after RTL updates. Inputs
must remain stable between those points. This is a cycle-interface monitor,
not an arbitrary glitch detector. It has no driver reference and writes no pins.

Compare `before` with the prior model (except initial reset); if rst_n=0 reset
the model, otherwise step with observed requests. Compare `after` against the
updated model. The consumed read value is `before.head`, not `after.head`.
Then sample coverage from the same observation; see vplan.md for definitions.
The directed test's adapter demonstrates this without creating a production
scoreboard. Do not run `sample` and `run` concurrently on the same instance.
Callbacks run in ReadOnly and cannot drive. They must not block or await.

## Person 3: driver and generator
Import `FifoDriver, FifoTransaction` from `tb.driver`.

```python
driver = FifoDriver(dut)
await driver.reset(cycles=2)
await driver.cycle(FifoTransaction(wr_en=1, rd_en=0, wr_data=42))
await driver.cycle(rd_en=1)
await driver.cycle()  # idle; explicitly clears previous requests
```

Convert pyvsc fields to Python int and construct a transaction; reset defaults
False. Use a single producer. The driver drives on falling edges and returns
in ReadOnly after the active edge. Requests stay asserted until the next call:
submit explicit idle cycles during pauses. It validates binary controls and
data width before driving; out-of-range data raises ValueError, not truncation.
The physical port determines width; DEPTH is configured in the build and model.
There is no FWFT switch in this DUT. `reset()` holds reset; the next normal
cycle releases it. Driver initialization is the harness's responsibility.

## Team: exact commands and dependencies
```bash
cd /home/natalia/craft-vv-student
source .venv/bin/activate
cd code/tb/fifo_project1
python run_validation.py
make SIM=icarus WIDTH=16 DEPTH=3 SIM_BUILD=$HOME/.vvtemp/project1/demo-16-3
PYTHONPATH=../../lib python -m craft_mutate.mutate --tb . --pool ../fifo/mutants_released.yaml --sim icarus --json evidence/demo-mutation.json --gate
```

Dependencies: course `code/requirements.txt`, make, Icarus and Verilator/C++
toolchain. Tested versions and results are in VALIDATION.md. Evidence logs and
JSON must accompany conclusions. Report authoring also needs reportlab and
pypdf for page-count validation and pypdfium2 for local rendering, independent
of simulation dependencies.

Remaining: P2 production scoreboard/coverage and convergence; P3 project pyvsc
integration, seed matrix and reviewed FINDINGS; team rubric/configuration
confirmation, identities, real Git checkout and commits, report finalization
and recorded demo. HW5's existing generator is reusable, not integrated here.
Do not claim submission readiness from directed tests or released mutations.
