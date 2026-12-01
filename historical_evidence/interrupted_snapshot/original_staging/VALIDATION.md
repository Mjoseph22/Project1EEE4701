# Validation evidence - 2026-11-10

All results below are fresh executions, not historical claims.
Environment: WSL Ubuntu, Python 3.12 course venv, Cocotb 1.9.2,
Icarus 12.0, Verilator 5.032. pyvsc is installed in the course venv.

## Exact reproduction
```bash
cd /home/natalia/craft-vv-student
source .venv/bin/activate
python code/tb/fifo_project1/run_validation.py
python -m compileall -q code/tb/fifo_project1/tb code/tb/fifo_project1/test_integration.py code/tb/fifo_project1/run_validation.py
sha256sum -c code/tb/fifo_project1/evidence/protected-before.sha256
```

`evidence/validation.json` records the exact argument vector, exit code and XML
test counts for each command. `run_validation.py` resolves paths from its own
location; commands are run with the Project 1 directory as working directory.
Each simulation is bounded to 120 seconds. `evidence/*.log` retains raw output.

| WIDTH | DEPTH | Icarus | Verilator | Checked cycles per simulator | Writes / reads |
|---|---|---|---|---|---|
| 8 | 8 | PASS | PASS | 112 | 63 / 55 |
| 1 | 2 | PASS | PASS | 43 | 18 / 16 |
| 16 | 3 | PASS | PASS | 54 | 25 / 22 |
| 9 | 16 | PASS | PASS | 204 | 123 / 107 |

Each run has one passing Cocotb test, zero failures, and exactly one continuous
monitor observation per checked cycle. Total directed checked cycles across
the eight runs: 826. All configurations use the specified always-FWFT interface.
The three nondefault configurations are proposed engineering tests.

HW4: 1/1 test passed, 731 checked cycles, 600 random cycles, seed `0xF1F04`,
364 accepted writes and 361 accepted reads.

HW5: two runs, each 1/1 test passed, 3,001 checked cycles / 3,000 random cycles,
seed 4705. Both complete statistics objects match. Each run has 1,672 accepted
writes, 1,664 reads, 1,047 simultaneous requests, 73 full-write requests,
81 empty-read requests, and all 36 occupancy/request bins hit. SHA-256:
`d628e5f06336efb3f899e2bc3e1a62fe0b1fc9539dde09b89f7a2c7ae84adad2`.
This is HW5 coverage evidence, not Project 1 coverage closure.

Released mutation harness: clean baseline passes; **8/8 found**, all classified
`test-failed`; zero released survivors. `evidence/mutation.json` lists each
mutant and outcome. New Project 1 directed suite, default 8x8, Icarus.
No hidden-pool or final Person 3 random-suite score is claimed.

## Failure and correction
The initial four Verilator runs failed before tests because its WIDTHEXPAND
diagnostic in protected fifo.sv was fatal. Initial logs and JSON are retained
in `evidence/initial`. The Project 1 Makefile adds `-Wno-fatal` for Verilator,
retaining warnings while permitting simulation. This broadly makes compiler
warnings nonfatal; compiler errors and all test assertions still fail runs.
No RTL changes, assertion weakening or teammate edits were needed. The entire
matrix was rerun after correction and passed. Task cancellation emits Cocotb
future warnings; these do not invalidate the observed results.

## Integrity and remaining scope
Python compilation passed. SHA-256 verification passed for every file captured
in the protected baseline (DUT/specs, libraries, HW4/HW5/coverage sources and
associated non-build artifacts). Baseline intentionally excludes generated
results.xml, sim_build and __pycache__. See `evidence/protected-after.txt`.

No Git branch or commit could be inspected/created: the WSL course packet is
not a Git checkout. The Windows workspace has unrelated untracked homework;
those files were preserved. No Project 1 starter, production teammate modules,
coverage convergence database, hidden mutants or demo recording was available.
The unfinished fifo_cov starter was inspected but not presented as team results.
