# Verification plan - final integration, November 30, 2026

This updates Natalia's November 10 plan, preserved verbatim in historical_evidence. The source of truth is code/dut/specs/fifo.md, rules 1-6; RTL is an implementation under test. Official assignment: original_materials/Project 1 - Simulation Seam.pdf, all three pages.

## Contract and risk

The FIFO is synchronous, active-low synchronous reset, always first-word fall-through. WIDTH and DEPTH default to 8. A write is accepted iff wr_en and pre-edge not-full; a read iff rd_en and pre-edge not-empty. Simultaneous requests therefore accept only the write at empty, both at intermediate occupancy, and only the read at full. rd_data is the head whenever !empty and unspecified when empty. Count and flags must agree with the independent queue.

High priority risks: wrong pre-state acceptance, dropped/corrupted/reordered data, boundary off-by-one, reset priority and non-power-of-two pointer wrap. Medium risks: distribution bias, rare reset/control crosses and seed reproducibility. Residual risks: finite-run long triggers, untested parameters, analog timing and reset glitches. DEPTH=1 is not validated because the RTL uses a zero-width pointer expression and the written parameter domain supplies no lower bound.

## Requirement-to-test traceability

All listed tests are in tb/test_fifo.py. Every cycle is checked by the independent monitor/reference queue; coverage is sampled in test_crv only, not silently pooled from other tests.

| ID | Spec / requirement | Priority | Tests | Checks and coverage |
|---|---|---|---|---|
| F1 | Rule 1, reset count=0 empty=1 full=0 | High | test_reset_values, test_reset_mid_traffic, test_crv | Reset priority, flags; reset_occ x reset_op; lifecycle recovery |
| F2 | Rule 2, legal writes and dropped full writes | High | test_overflow_underflow, test_crv | Queue insertion iff pre-not-full, no corruption after rejection; acceptance tuples and full x write |
| F3 | Rule 3, reads and ignored empty reads | High | test_overflow_underflow, test_crv | Pre-edge consumed head, queue pop iff pre-not-empty; acceptance tuples and empty x read |
| F4 | Rule 4 and boundary application of rules 2/3 | High | test_simultaneous_boundaries, test_crv | At empty count=1; intermediate stable; full count=DEPTH-1; occupancy x simul |
| F5 | Rule 5, exact count/full/empty | High | All six tests | Pre/post queue match, direct flag equations, count bound 0..DEPTH; every occupancy |
| F6 | Rule 6, FIFO ordering | High | test_wrap_all_offsets, test_simultaneous_boundaries, test_crv | Valid pre-head and post-head against FifoModel queue |
| F7 | Rule 6 and specification corner list, data and wrap | High | test_wrap_all_offsets, test_overflow_underflow, test_crv | Advance both pointers from every offset; repeated traversals; accepted-write data classes; external wrap proxies |
| F8 | Rule 1, occupied/active reset and subsequent recovery | High | test_reset_mid_traffic, test_crv | Reset flushes even with enables; new head after reset; reset x exact occupancy x requests |
| F9 | Parameter and reproducibility engineering requirement | Medium | All six tests on matrix; repeated test_crv | Physical width guard, bounded transactions, 8/8,1/2,16/3,9/16; seeds and full deterministic comparison |
| ST1 | Security/trust: legal reset-write and empty simultaneous priority; illegal state/X guards | High | test_reset_mid_traffic, test_simultaneous_boundaries, test_crv | reset_write_suppressed and empty_simul_prestate bins; unknown controls/valid outputs fail; illegal count fails |

## Layered observation and prediction

The driver owns the clock and reset application, writes requests on a falling edge, and holds them through the next rising edge. The independent monitor is armed before that falling edge, samples settled input/pre-state in ReadOnly, then samples post-state in rising-edge ReadOnly. It does not see the intended transaction or reference model. The environment explicitly awaits both drive and monitor completion.

The scoreboard reuses the unchanged provided FifoModel deque and predicts using observed pins. It compares pre-state and consumed head before updating, then post-state flags/count/head. Invalid initial pre-reset state is not asserted; every checked post-reset state is. Unknown valid data/control is never converted to zero. Empty rd_data is ignored because the contract does not define it. Failure reports include cocotb test name, seed, cycle, expected/observed values and recent transactions.

## Functional model and bin policy

Implemented in coverage_model/fifo_cov.py with cocotb-coverage. Each required bin needs at least one hit. No explicit numerical course coverage target was found; this project's criterion is 100% of these justified reachable bins per final configuration. This is not a proof of all possible histories.

| Point / cross | Required bins at WIDTH=8 DEPTH=8 | Meaning |
|---|---:|---|
| occ | 9 | Every exact pre-edge occupancy 0..8 |
| op | 4 | Idle, write, read, simultaneous |
| occ_op | 36 | Every occupancy x requested operation, including rejected boundary requests |
| acceptance | 36 | (occupancy, requested operation, accepted-write, accepted-read), exactly reachable tuples |
| data | 5 | Accepted writes: zero, ones, 0x55, 0xAA, other |
| data_op | 10 | Each data class x accepted write-only/simultaneous request |
| burst | 6 | Write-only/read-only requested runs of 1, 2-3, 4+ cycles |
| wrap | 2 | Accepted write/read counts cross a DEPTH multiple without reset |
| lifecycle | 3 | Empty-to-full, full-to-empty without intervening reset; accepted write after reset |
| reset_occ | 9 | Reset at every exact occupancy |
| reset_op | 4 | All four request combinations during reset |
| reset_cross | 36 | Every pre-reset occupancy x operation |
| security | 2 | Reset suppresses active write; empty simultaneous uses pre-state gating |
| Total | 162 | Equal weight per leaf bin, no hierarchy double-count |

At WIDTH=1, zero/alternating and ones/alternating aliases merge, and no 'other' value exists. That is reachability reduction, not removing hard reachable bins. Other parameters derive occupancy counts from depth.

Ignored/excluded combinations: reset cycles do not sample normal acceptance or write-data bins; rejected writes do not enter accepted-data coverage; empty read data is undefined and not checked. Impossible acceptance tuples (for example accepted write at full) are not coverage goals: the checker rejects such behavior. All Boolean request pairs are legal at all occupancies. No Boolean control illegal bins are invented. Negative or >DEPTH count and unknown active inputs/valid outputs are assertion failures.

There is no actually undefined Boolean reset/read/write combination in this spec. For the assignment security request, the closest defensible implementation is exercised priority coverage plus illegal-state/X assertions; it is documented as an interface limitation, not falsely classified as an illegal reset write. The bench guarantees stable inputs and does not claim electrical race verification.

## Stimulus, closure and stopping

Reused pyvsc roll constraints and solve_order set mode probabilities; hard implications preserve legality in the pinned pyvsc version. Python random is seeded before object creation, pyvsc gets RandState.mkFromSeed, and the sequencer has its own seed-derived RNG. Baseline HW5_FILL/HW5_DRAIN centers occupancy. Improved eight-mode traffic adds burst, boundary dwelling, idle, data bias and occasional reset.

Measure requested operations, occupancy, per-mode observed rates, write-request data classes, exact/binned burst lengths, resets and boundary requests. Coverage data bins instead count accepted writes; these denominators intentionally differ. Random statistics exclude directed closure; total scoreboard/trace counts include it. Reset transactions are separated from random normal-operation statistics.

After 2,000 random draws, inspect actual coverage holes and target only missing reachable tuples. Exact reset occupancy/request setup is justified because low-rate resets otherwise need long waits for finite combinations. Other seeds may need remaining op/data/burst holes. Use the same monitor/scoreboard for closure, then a 200-cycle random soak. No coverage hole, percentage or result is manufactured.

Wrap counters are external proxies, not direct evidence of every private pointer bit. The every-offset directed test and queue checks strengthen the wrap argument. Coverage histories and independent trace reconstruction detect stale-cross sampling errors.

## Validation and limitations

Run the clean matrix on Icarus and Verilator, five default-width seeds, identical-seed repeat, released mutation campaign and assertion-log replays. Compare traces, checks, coverage counters, convergence and statistics excluding wall time. Use XML rather than trusting make return code. See VALIDATION.md and FINDINGS.md for actual results.

Assignment interface discrepancy: almost_full and selectable FWFT are mentioned in the packet narrative but absent from supplied RTL/spec; no tests or fabricated ports added. Hidden mutants, unbounded histories, glitch behavior, unsupported parameters and analog effects remain outside evidence. Team review, student reflection and recorded demo remain manual.
