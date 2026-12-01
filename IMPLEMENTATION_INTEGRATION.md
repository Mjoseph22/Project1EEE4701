# Implementation integration

The originals are preserved before editing. Source comparison uses original_archive_contents/project1_staging, interrupted_snapshot/team_source and the unchanged main tree. The PDF export was extracted and inspected; it supplies no missing sequence or coverage implementation.

| Component | Selected implementation | Changes and rationale |
|---|---|---|
| Driver | Natalia's original tb/driver.py | Keeps falling-edge stable stimulus, physical-width validation and immutable transaction. Adds driver-owned clock startup for updated requirement. Original bytes retained |
| Monitor | Natalia's original tb/monitor.py | Unchanged pin-only pre-edge and post-edge ReadOnly samples; observes consumed head as well as next head. Team monitor samples only post-edge after a fixed 1 ns delay and converts unknown reset through Python truthiness |
| Scoreboard | Team tb/fifo_env.py uploaded in 82045fe | Retains provided FifoModel queue, flags, head comparisons, counters, 16-cycle history and first-divergence report. Adds seed, input-X rejection, pre-state/consumed-head comparison and illegal count bound |
| Environment | Team FifoEnv | Connects original driver/monitor via awaited independent sample; reset now checked through normal pipeline, not silently model-reset. Coverage runs only after passing checks |
| Directed tests | Team test_fifo.py | Retains five test intents. Corrects wrap-offset setup to reset then advance both pointers exactly off times; adds checked-cycle logs |
| Transaction constraints | CWONG25-uploaded fifo_txn.py | Copied byte-for-byte to crv/fifo_txn.py, original root file preserved. Keeps ten modes, hard implication constraints and solve_order |
| Missing sequencer | New crv/sequences.py | Seeded mode/burst scheduling, reset during traffic, baseline profile |
| Missing coverage | New coverage_model/fifo_cov.py | cocotb-coverage points/crosses, legal acceptance tuples, narrow-width data alias handling, full/drain/reset lifecycle |
| Closure | New crv/closure.py | Targets actual holes after 2,000 random cycles; justified finite reset setup and optional seed-dependent residual bins |
| Regression | Team CRV loop plus new scripts | Explicit pyvsc RandState, deterministic hash, raw pin traces, isolated builds/logs/XML, independent bin reconstruction and replay comparison |
| Build | Team Makefile adapted | Existing course dependency explicit; only WIDTHEXPAND waived for Verilator, assertions unchanged |

The original team Makefile was executed before import: missing crv import prevented discovery. See evidence/baseline. A later early integration run exposed a stale-operation coverage cross; fixed by sampling both coverpoints before the cross. This debugging evidence remains separate from valid measurements. An ampersand in the earlier Windows result path caused a make-shell error, fixed using relative result paths; the final WSL checkout avoids that path issue.

Protected DUT, reference model, specifications, official harness and released pool are external course dependencies and unchanged. Existing legacy HW4/HW5 files and main remain unchanged. No new interfaces, almost_full signal, or configurable FWFT mode were invented.
