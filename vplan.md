# Verification plan for the final team implementation

This describes the code on `final-documentation`, which matches `origin/final_submission`. It is a plan and implementation traceability document, not a test-result claim. The external FIFO specification and DUT must be supplied by the course package.

## Contract used by the checker

The environment assumes synchronous active-low reset, first-word fall-through output, FIFO ordering, and `WIDTH`/`DEPTH` parameters (default 8/8). The model accepts a write when `wr_en` is asserted and the pre-edge FIFO is not full, and a read when `rd_en` is asserted and the pre-edge FIFO is not empty. Full writes are dropped, empty reads are ignored, and simultaneous requests use pre-edge state. `count`, `full`, and `empty` are checked against the model; `rd_data` is checked only when nonempty.

## Feature traceability

| ID | Objective | Implementation evidence | Intended checks |
|---|---|---|---|
| F1 | Reset establishes empty state and has priority | `test_reset_values`, `test_reset_mid_traffic`, driver, scoreboard | count 0, empty 1, full 0; reset with enables |
| F2 | Accepted writes and dropped full writes | `test_overflow_underflow`, model step | insertion, count/full, data retention |
| F3 | Accepted reads and ignored empty reads | `test_overflow_underflow`, scoreboard | head consumption, count/empty |
| F4 | Simultaneous requests at empty, middle, and full | `test_simultaneous_boundaries` | pre-state gating and count transition |
| F5 | Exact count and flag consistency | scoreboard on every observed cycle | model equality and direct flag equations |
| F6 | FIFO ordering and FWFT head | drains, `test_wrap_all_offsets`, reset tests | valid `rd_data` equals model head |
| F7 | Wrap proxies and data classes | wrap test and coverage shadow pointers | repeated traversals and slot coverage |
| F8 | Recovery after reset during traffic | `test_reset_mid_traffic`, reset coverage | no stale contents after reset |
| F9 | Parameterized and repeatable stimulus | Makefile parameters; seeded CRV | width guard and depth-dependent bins |

There are no SystemVerilog assertions in this repository. Executable assertions are Python/cocotb assertions in the tests and scoreboard. Unknown values become `None` and cause a mismatch whenever required; empty `rd_data` is not checked.

## Stimulus

The driver changes inputs on the falling edge and samples after the next rising edge. Directed stimulus covers reset, underflow/overflow, simultaneous boundaries, repeated wrap activity, and reset at partial/full/offset state. `FifoTxn` uses roll variables and `solve_order`; `ModeSequencer` selects FILL, DRAIN, HOLD_FULL, HOLD_EMPTY, MIXED, BURST_WR, BURST_RD, IDLE, and two HW5-style modes. Closure can issue seeded phase-boundary resets; baseline does not.

## Coverage actually implemented

`FifoCoverage` samples after the scoreboard:

| Item | Bins |
|---|---|
| `top.occ` | exact pre-edge count `0..DEPTH` |
| `top.zone` | empty, near_empty, mid, near_full, full |
| `top.op` | idle, write, read, simul |
| `top.zone_x_op` | zone x operation |
| `top.data` | zero, ones, alt01, alt10, other on requested writes |
| `top.wr_burst`, `top.rd_burst` | single, short, long, ge_depth |
| `top.wr_slot`, `top.rd_slot` | shadow slot for accepted operations |
| `top.wr_wrap`, `top.rd_wrap` | last-slot operation alone or simultaneous |
| `top.reset_occ` | reset at empty, partial, or full |

The model assumes `DEPTH >= 4` for distinct zones; small depths can alias or make a zone unreachable. It does not implement the imported document's acceptance crosses, lifecycle bins, reset-operation crosses, or security bins. Full writes and empty reads are legal requested operations, not illegal bins. Closure is not demonstrated until a run produces and preserves reports.

## Stopping rule

`test_crv` stops at `MAX_CYCLES`, checkpoints every 50 cycles, and may stop after `SOAK` cycles once all implemented items close. With `CRV_REQUIRE_CLOSURE=1`, it asserts closure. This finite-bin criterion is not exhaustive temporal proof. Required evidence is the exact command, dependency versions, simulator output/XML, result directory, and mutation records if applicable.
