# Objectives and contract

EEE 4701 - Project 1 | Final integration | November 30, 2026 EST

Team source contributors: Natalia Arosemena (Person 1), Melvin Joseph / Mjoseph22, and CWONG25 (preferred full name pending confirmation). This report updates Natalia's original six-section November 10 draft with newly measured integrated results. The original archive, report and evidence remain preserved separately.

## Verification objective

Verify the provided synchronous FIFO against code/dut/specs/fifo.md using layered cocotb, pyvsc constrained-random stimulus, functional coverage and the released mutation harness. The final campaign passes 84/84 test executions across 14 runs, closes every required bin in the tested configurations and detects 8/8 released mutants. These results do not imply a hidden-pool score or proof of all possible behaviors.

## Actual specification

WIDTH and DEPTH default to 8. Reset is active-low and synchronous. Write acceptance is wr_en && !full; read acceptance is rd_en && !empty, both evaluated before the active edge. Writes at full are dropped; reads at empty are ignored. rd_data continuously exposes the FIFO head when nonempty, and is undefined when empty. Ordering is strictly FIFO; full and empty must equal count==DEPTH and count==0.

| Feature | Trace to directed tests / checker | Priority |
| --- | --- | --- |
| F1 / F8 reset | reset_values; reset_mid_traffic; reset crosses | High |
| F2 / F3 boundaries | overflow_underflow; queue acceptance | High |
| F4 simultaneous | simultaneous_boundaries; occupancy x operation | High |
| F5 flags / count | Every test; model and direct invariants | High |
| F6 / F7 order, data, wrap | wrap_all_offsets; pre/post valid head | High |
| F9 / ST1 parameters, trust | Matrix, seed repeat, reset priority and X guards | High / medium |

All five directed tests also run with test_crv; full feature-to-test and bin traceability is in vplan.md. Risks prioritized are incorrect boundary acceptance, silent data corruption, reset priority and pointer wrap at non-power-of-two depth.

## Interface discrepancy and scope

The assignment narrative mentions almost_full and optional FWFT, but neither feature exists in the supplied interface/specification. The suite verifies the actual always-FWFT contract without adding ports or editing the DUT. Depth one and untested large parameter values remain outside validated scope.


---

# Architecture and integration

The original team checkout could not import crv. Its tests also referenced missing sequences and coverage modules. Integration reused working sources: Natalia's driver and passive monitor; the team FifoEnv/reference scoreboard and five directed tests; and the byte-identical CWONG25-uploaded pyvsc transaction class.

| Layer | Data flow / responsibility |
| --- | --- |
| Sequencer + FifoTxn | Seeded mode, reset and constrained request/data generation |
| Driver -> DUT | Falling-edge request drive; owns clock/reset; no prediction |
| DUT pins -> monitor | Independent falling-edge ReadOnly pre-state and rising-edge ReadOnly post-state |
| Monitor -> scoreboard | Observed requests update unchanged FifoModel deque; compare count, flags and valid head |
| Checked observations -> coverage | Sample only after successful checks; export JSON/YAML, traces and convergence |

## Timing and checker correctness

The monitor is armed before stimulus and never receives the driver's intended transaction. Pre-state is compared against the queue, including the head consumed by an accepted read. The unchanged course model predicts acceptance using pre-state flags; the post-state is checked after RTL updates. Unknown active inputs or valid outputs fail rather than becoming zero. Empty rd_data is not checked.

The team scoreboard retains direct flag equations, a 16-transaction history and first-divergence messages. Integration adds seed context and count range checks. Cocotb identifies the failing test; messages record local cycle, observed transaction, expected/observed state and history.

## Directed verification and parameters

Retained tests cover initial reset, overflow/underflow, simultaneous requests at empty/middle/full, repeated wrap and occupied reset with enables active. The wrap test was corrected to reset then advance both pointers to each claimed starting offset. All four configurations passed on both Icarus and Verilator: 8x8, 1x2, 16x3 and 9x16.

## Security and Trust

Every Boolean reset/read/write combination is defined by this FIFO contract, so none is falsely labeled illegal. The suite exercises reset-write suppression and empty simultaneous pre-state gating, and asserts against undefined X controls/valid outputs and illegal occupancy. This is the closest defensible interpretation of the assignment's security requirement; stable half-cycle stimulus does not verify electrical races.

Protected RTL, specification, golden model, official mutation harness/pool and legacy assignments were not changed. Original main remains adb6389. New integration is on the designated final-integration working branch; no push was made.


---

# Constrained-random evidence

The reused FifoTxn uses 0..99 rolls, hard implication constraints and solve_order for enable and data bias. The baseline uses HW5 fill/drain probabilities around mid-occupancy. The improved sequencer mixes FILL, DRAIN, HOLD_FULL, HOLD_EMPTY, MIXED, BURST_WR, BURST_RD and IDLE, with burst lengths and 1% reset decisions. Explicit pyvsc RandState and separate seeded Python RNGs make replay deterministic.

![occupancy_histogram](coverage/occupancy_histogram.png)

The baseline spends 1,807/2,000 normal draws at occupancies 3 or 4 and never reaches 7 or 8. Improved random traffic visits all occupancies; its normal-draw histogram is [571,314,154,121,112,117,124,129,335]. The uniform bars are a reference distribution, not a target or independence assumption.

| Mode | N, five seeds | P(write) want / measured | P(read) want / measured |
| --- | --- | --- | --- |
| FILL | 1237 | 85 / 86.26% | 15 / 16.09% |
| DRAIN | 1324 | 15 / 14.88% | 85 / 87.99% |
| HOLD_FULL | 1407 | 65 / 61.76% | 40 / 40.01% |
| HOLD_EMPTY | 1491 | 40 / 39.97% | 65 / 63.72% |
| MIXED | 1496 | 70 / 68.58% | 70 / 70.32% |
| IDLE | 1306 | 15 / 16.39% | 15 / 16.54% |

Forced burst modes measured 100/0 and 0/100. Final seed 1 has 2,175 normal draws: 375 idle, 681 write-only, 766 read-only and 353 simultaneous; 25 random reset draws are reported separately. Requested-write data classes are zero 108, ones 122, alternating 72/79 and other 653. Coverage data bins count accepted writes instead, so denominators differ.

A short-run discrepancy matters: seed 1 HOLD_FULL reads measured 48.23% versus intended 40%; the five-seed rate is 40.01%. Observed rates are reported, not assumed exact from comments. Full mode, burst, boundary and reset statistics remain in raw JSON.


---

# Coverage and convergence

No numerical functional target appears in the supplied assignment. The chosen target is every justified reachable required bin, hit at least once per final configuration. cocotb-coverage defines 162 default 8x8 leaf bins: occupancy, requests, occupancy x requests, legal acceptance tuples, data x write condition, bursts, reset crosses, wrap proxies, lifecycle and security.

![convergence](coverage/convergence.png)

| Campaign, seed 1 | Random draws | Monitored cycles | Bins |
| --- | --- | --- | --- |
| Baseline HW5 profile | 2,000 | 2,002 | 80/162 (49.38%) |
| Improved random | 2,000 | 2,002 | 144/162 (88.89%) |
| Target missing reset tuples | 2,000 | 2,101 | 162/162 (100%) |
| Final random soak | 2,200 | 2,301 | 162/162 (100%) |

Baseline holes included full/near-full, boundary acceptance, long bursts, reset combinations and full traversal. Mode tuning closed every non-reset bin. The remaining measured holes were reset at occupancy 7 and 17 exact reset occupancy/request tuples. Targeted legal setup and reset requests consumed 99 cycles for seed 1; no synthetic coverage hits were inserted.

Finite directed reset setup is justified because low-rate resets otherwise wait for rare joint states. The same driver, monitor and scoreboard check closure traffic. Five seeds needed 99,137,120,94 and 110 targeted cycles, then 200 random soak draws. All close the default model. The raw closed_at field counts random-loop cycles; the plot uses actual monitored cycles including setup/closure.

## Bin validity and independent checks

Legal full writes and empty reads remain required request bins. Impossible acceptance tuples are excluded from goals and fail checks; undefined empty data and ordinary operation sampling during reset are ignored. WIDTH=1 data aliases merge, yielding 69 bins at depth 2; 16x3 has 92 and 9x16 has 274. All close. Accepted-operation counts infer wrap externally; they are not private pointer coverage.

An early stale-cross sampler bug was preserved and corrected before formal campaigns. Independent replay of recorded pin traces reproduces all occupancy, operation, acceptance and reset-cross counters. Complete closure is evidence for this finite model, not exhaustive temporal verification.


---

# Mutation quality and residual risks

The unchanged official released harness ran the final integrated suite at 8x8, Icarus, seed 1. Clean baseline: six passing tests. Released result: 8/8 found, all classified test-failed. Separate isolated replays retain full logs and XML; every detection is an assertion failure, not a timeout, compilation failure or crash.

| Mutant | First failing local cycle | Observed divergence |
| --- | --- | --- |
| full_offbyone | 11 | full=1 at count 7; model full=0 |
| empty_offbyone | 1 | empty=0 after reset; expected 1 |
| ignore_full | 13 | count 9 vs 8; head corruption |
| ignore_empty | 3 | count 15 vs 0 |
| count_wr_dec | 4 | count 15 vs 1 |
| rd_data_wrptr | 4 | unresolved head vs 0xA5 |
| mem_corrupt | 4 | head 0xA6 vs 0xA5 |
| wrptr_wrap_early | 12 | head 0x17 vs 0x10 |

Each cycle is relative to the first failing test, not a global suite counter. Mutation XML contains six testcases per replay with 3-6 failing assertions. The pinned make flow may exit zero on failed assertions, so detection and regression gates inspect XML. FINDINGS.md and evidence/mutation preserve exact commands and full histories.

## No observed released survivors

There are zero released survivors and the hidden pool is unavailable. Therefore two actual survivor analyses cannot be manufactured. Two realistic residual classes are discussed instead, explicitly as hypotheses:

Long-trigger corruption: a rare data/occupancy sequence or very long wrap history may never activate in this finite campaign. The queue detects visible corruption once activated, but single-cycle coverage does not guarantee activation. Longer soaks, sequence coverage and formal properties are plausible extensions; no such extra detection result is claimed.

Timing/transient faults: a glitch outside sampling windows or an electrical reset timing failure can escape stable synchronous stimulus. Legal phase variation, pin-stability properties and timing-aware analysis would address this risk. This suite is not an analog or metastability proof.

## Historical and grading boundaries

Natalia's preserved November 10 directed suite also recorded 8/8, but this report's score is from a separate final integrated campaign. The official grading weight is 35% for hidden mutation quality, with 90% hidden detection earning full credit. Released 100% cannot predict that score. No experimental mutant pool was substituted.


---

# Reproduction, history and conclusion

| Evidence | Final measured result |
| --- | --- |
| Final regression | 14 runs; 84/84 tests; 42,629 checked cycles |
| Directed / CRV | 70/70 directed executions; 14/14 CRV executions |
| Parameter matrix | 8/8 simulator/configuration runs pass |
| Distinct default seeds | 1, 7, 42, 4701, 4705; seed 1 repeated |
| Functional coverage | 100% per final model; no remaining required bins |
| Released mutation | 8/8, assertion detections; clean baseline 6/6 |

## Reproduce and inspect

In Ubuntu, activate /home/natalia/craft-vv-student/.venv, then from the project root run python scripts/run_campaign.py final. Run the released harness through scripts/run_mutation.py with PYTHONPATH=/home/natalia/craft-vv-student/code/lib. scripts/analyze_results.py checks deterministic replay and reconstructs coverage counters. README.md gives exact isolated demo commands and course dependencies.

Python 3.12 / cocotb 1.9.2, Icarus 12.0 and Verilator 5.032 were used; full dependency versions are recorded. Each run preserves command, seed, exit code, log, XML, coverage JSON/YAML and pin trace. Seed 1 matches all deterministic fields excluding wall_s; SHA-256 is 91b53fbc22fd1762caf4d8fdd31b0a691fce16115172085dcda0dcd9941e838f.

## Historical integrity and contributions

The original November 10 ZIP and report remain unchanged with member timestamps and SHA-256 manifest. Git records preserve Nov 6 legacy work and Nov 14 uploads at 85f6393, 82045fe and adb6389. ZIP dates and Git identities have documented provenance limitations; uploader identity does not prove every line's authorship. Integration delays and missing components are described from the handoff, without invented communications or submission claims.

## Check the Machine and manual completion

AI proposals predicted center-biased baseline holes, rare reset crosses and narrow-width data aliases. Measurements confirmed those risks; the early cross-order bug and wrap-test setup were corrected and rerun. ai_log.md preserves the original log, actual prompt, predictions, measured discrepancies and fixes. Natalia's own prediction/reflection is STUDENT REVIEW REQUIRED, not impersonated.

The technical evidence supports the tested contract and finite model. Team attribution review, an actual demo recording/link, authentic Git commits and push approval, final submission and email sending remain manual. The hidden pool and unsupported interfaces remain unavailable. The optional graduate extension is assessed separately: uniform comparison is available, but probability/correlation experiments are not claimed complete.

Primary evidence: vplan.md; VALIDATION.md; FINDINGS.md; coverage/coverage_report.md; evidence/FINAL_RESULTS.json; evidence/reproducibility.json; historical_evidence/ORIGINAL_GIT_HISTORY.txt. Original report structure was retained while replacing provisional claims with final measurements.
