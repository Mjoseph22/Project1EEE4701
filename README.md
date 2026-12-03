# EEE 4701 Project 1: constrained-random FIFO verification

This branch contains the final team verification source layout. It contains no RTL or simulator result archive. The DUT and reference model are external course dependencies.

## Contents

- `Makefile`: cocotb simulator entry point; defaults to Icarus, `FIFO_WIDTH=8`, and `FIFO_DEPTH=8`.
- `fifo_env.py`: driver, pin-only monitor, queue scoreboard, and environment.
- `test_fifo.py`: five directed tests and `test_crv`.
- `crv/fifo_txn.py`: pyvsc transaction and ten stimulus modes.
- `crv/sequences.py`: seeded mode/reset sequencer.
- `coverage_model/fifo_cov.py`: cocotb-coverage points and crosses.

The `Makefile` expects a `craft-vv-student` checkout next to this repository or a path supplied with `CRAFT`. It uses `code/dut/fifo.sv` as the DUT and imports `models.fifo_model` from `code/lib`. Those files are not present here. The course Python environment must provide cocotb, pyvsc, and cocotb-coverage; no dependency lockfile is included.

## PowerShell example

```powershell
Set-Location C:\Users\Natalia\Documents\Project1EEE4701
$env:CRAFT = 'C:\path\to\craft-vv-student'
$env:FIFO_WIDTH = '8'
$env:FIFO_DEPTH = '8'
$env:SEED = '1'
make
```

Useful controls include `SIM=icarus` or `SIM=verilator`, `CRV_PROFILE=closure` or `baseline`, `SOAK`, `MAX_CYCLES`, `CRV_REQUIRE_CLOSURE`, `RESULTS_DIR`, and `TESTCASE`. `RESULTS_DIR` receives JSON, text, and YAML coverage reports. The Makefile does not run mutation testing.

## Limitations

The repository does not ship a DUT, model, course requirements, mutation pool, prior run logs, or coverage artifacts. A clean result cannot be claimed from this checkout alone. Verify external paths and archive the command, simulator output, XML, and generated coverage files before reporting a result. No commit or push is part of these instructions.
