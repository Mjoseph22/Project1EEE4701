# Project 1 - Synchronous FIFO verification plan

Person 1 | 2026-11-10 | Contract: `../../dut/specs/fifo.md`, Behavior 1-6

## 1. Objectives and scope
Verify reset, pre-edge request acceptance, FIFO ordering, data integrity,
occupancy and flags for the synchronous FWFT FIFO. Directed boundary sequences
establish a dependable driver/monitor interface; independent golden-model
comparison detects incorrect behavior. Person 3 will add pyvsc traffic and
seeded regression; Person 2 will collect functional coverage and demonstrate
closure. Mutation testing measures fault sensitivity, not proof of correctness.

The available course packet is not a Git checkout. No Project 1 starter or
rubric was found. This layout follows code/CONVENTIONS.md (`code/tb/<name>`).
The authoritative available contract defines WIDTH=8, DEPTH=8 defaults and
always-FWFT operation. Almost-full, a FWFT enable parameter, non-FWFT latency,
and parameter-domain bounds are unresolved assignment requirements, not DUT
requirements. Do not add expected behavior without the missing specification.

## 2. Requirement traceability and test matrix
Test scenarios are phases of `test_integration.directed_components`; names below
also define integration targets for the future random suite. P1 owns directed
stimulus/observation, P2 production checking/coverage, P3 random/mutation work.

| ID | Feature / source | Test scenario | Expected behavior | Priority | Owner |
|---|---|---|---|---|---|
| R01 | Reset / Behavior 1 | startup and held reset | next rising edge clears count, empty=1, full=0 | H | P1/P2 |
| R02 | Recovery / Behavior 1-3 | reset full with both requests; write then read | old data discarded; reset wins; subsequent data valid | H | P1/P2 |
| R03 | Empty / Behavior 5 | drain and idle | empty iff count=0 | H | P1/P2 |
| R04 | Full / Behavior 5 | fill and full idle | full iff count=DEPTH | H | P1/P2 |
| R05 | Write acceptance / Behavior 2 | fill with distinct values | accepted iff wr_en and pre-edge not full | H | P1/P2/P3 |
| R06 | Overflow rejection / Behavior 2 | write full then drain | write dropped; retained contents unchanged | H | P1/P2/P3 |
| R07 | Read acceptance / Behavior 3 | drain | pop iff rd_en and pre-edge not empty | H | P1/P2/P3 |
| R08 | Underflow rejection / Behavior 3 | read empty | ignored, no occupancy underflow | H | P1/P2/P3 |
| R09 | Simultaneous interior / Behavior 4 | replacement and repeated simultaneous operations | count unchanged, old head popped, new item appended | H | P1/P2/P3 |
| R10 | Simultaneous boundaries / Behavior 2-3, corners | both at empty and full | empty: write only; full: read only | H | P1/P2/P3 |
| R11 | Ordering / Behavior 6 | patterned fill/drain and rolling traffic | oldest accepted unread item is head | H | P1/P2 |
| R12 | Data integrity / write data and head ports | zero, all ones, patterned data | all WIDTH bits preserved on accepted writes | H | P1/P2/P3 |
| R13 | Occupancy / count port, Behavior 2-5 | idle, write, read, simultaneous | count delta = accepted writes minus reads; range 0..DEPTH | H | P1/P2 |
| R14 | Wrap / corner cases | three fill/drain laps and rolling traffic | ordering maintained across pointer wraps | H | P1/P2/P3 |
| R15 | Parameters / Parameters section | configuration matrix below | same contract at each supported configuration | H | P1/P2/P3 |
| R16 | FWFT / rd_data port, Behavior 3 | first write, replacement, every nonempty sample | head valid without a read request; after pop next head visible | H | P1/P2 |

## 3. Proposed functional coverage model (Person 2 implementation)
Sample once per rising edge from monitor observations. Use `before` for request
context and `after` for outcomes. Mask data checking when empty; raw rd_data is
not a contract value then. Reset samples belong to reset coverage, not ordinary
acceptance coverage. Derive accepted operations from pre-state flags only after
checking those flags against the independent model.

| ID | Coverpoint | Bins and sampling rule | Purpose |
|---|---|---|---|
| C01 | Pre-occupancy | each integer 0..DEPTH, per configuration | expose missing boundary/interior traffic |
| C02 | Request pair | idle, write, read, both | distinguish requests from accepted operations |
| C03 | Accepted pair | none, write, read, both | verify gating; both impossible at boundaries |
| C04 | Occupancy transitions | legal (pre,post) pairs with delta -1,0,+1 | catch off-by-one behavior; reset separate |
| C05 | Flags | empty-only, neither, full-only | flags checked every cycle; both asserted is failure |
| C06 | Bursts | consecutive accepted write/read lengths 1, 2..DEPTH-1, DEPTH, >DEPTH | short and sustained traffic; empty ranges omitted |
| C07 | Inferred wrap | write/read accepted-operation counter crosses DEPTH, 2*DEPTH, 3*DEPTH since reset | external wrap inference, not internal pointer observation |
| C08 | Reset occupancy | empty, interior, full crossed with 4 request pairs | check reset precedence at all contexts |
| C09 | Data | zero, all ones, alternating bits, walking one/zero | supplement ordering sequences; width-1 duplicates merged |
| C10 | Configuration | actual WIDTH, DEPTH, always-FWFT | retain separate results, not a misleading merged percentage |

X1: C01 x C02 has 4*(DEPTH+1) meaningful bins per configuration. Every
request pair is legal at every occupancy, including rejected requests. It
targets boundary gating bugs. X2: accepted pair x pre-occupancy excludes both
at 0/DEPTH, read-only at 0, and write-only at DEPTH, as unreachable outcomes
rather than illegal input requests. X3: reset occupancy x requests checks
precedence. X4: configuration x boundary scenario prevents default-only closure.
Do not cross full/empty with count independently: they are deterministic
functions of count and would create impossible bins. Almost-full coverage is
deferred until an actual threshold contract exists.

Impossible count transitions, contradictory flags and unresolved controls after
initial reset are checking failures, never bins to silently ignore. Binary
requests have no illegal combinations in the available contract. Unknown data
while empty and initial pre-reset state are ignored for data checking only.
Burst bins are closed on interruption/reset/end-of-test, with reset not counted
as an accepted operation. P2 must report omitted/merged bins and denominators.

Proposed goal: 100% reachable X1 bins for every agreed configuration, every
directed scenario, and all agreed mandatory coverpoint bins. Report hit/total
per point and cross, first-hit cycle, seed, and cumulative per-seed growth.
Plot cumulative unique hits versus cycles; explain plateaus and use targeted
stimulus for remaining holes. Current integration counts are not these metrics.

## 4. Configuration matrix
| WIDTH | DEPTH | FWFT | Status / rationale |
|---|---|---|---|
| 8 | 8 | always | specified defaults; required baseline |
| 1 | 2 | always | proposed narrow data / small capacity |
| 16 | 3 | always | proposed wide data / non-power-of-two wrap |
| 9 | 16 | always | proposed odd width / larger capacity |

Both Icarus and Verilator run the matrix. Only defaults are explicitly supplied
by the written specification; the other rows are engineering test choices, not
claims about an unseen rubric. Depth 1, zero/negative parameters, maximum sizes,
almost-full and non-FWFT require clarification before submission sign-off.

## 5. Risk assessment
| Risk | Severity | Likelihood | Mitigation / residual |
|---|---|---|---|
| Full/empty simultaneous gating | High | High | check both boundary cases using pre-state |
| Stale or corrupted head | High | High | compare every nonempty head; drain tails |
| Sampling race / flag latency | High | Medium | falling-edge drive; pre/post ReadOnly samples; two simulators |
| Reset leaks old contents | High | Medium | reset occupied/full with asserted requests; recover |
| Non-power-of-two wrap | High | Medium | depth 3 and repeated laps |
| Overconstrained random requests | High | Medium | retain rejected requests; require all X1 bins |
| Impossible coverage denominator | Medium | High | reachability review and explicit exclusions |
| Unseen rubric / parameter limits | High | High | obtain Project 1 starter; conditional plan only |
| Hidden faults beyond released pool | High | Medium | specification-driven random and data diversity; no hidden score claim |

## 6. Strategy, reproducibility and sign-off
Directed tests check all R01-R16 against the unchanged course model. A small
integration adapter is intentionally separate from P2's future scoreboard.
P3 should adapt pyvsc transactions to FifoTransaction and preserve seed, tool
versions, configuration, transaction digest, exact command and failure context.
P2's scoreboard should consume observations, compare pre-state, predict reset or
step the model, then compare post-state. Connect coverage after checking, and
retain failing observations rather than recording them as successful bins.

Use `python run_validation.py` in this directory with the course venv active.
It retains raw logs, XML and command/exit/test-count JSON; HW5 runs twice to
check its actual digest reproducibility. Each simulator build has its own
scratch directory. Released mutations use the existing course harness and pool.
Target all released mutants found; distinguish test assertions from build
failures. Hidden pool is unavailable and has no measured target/result here.

Sign-off requires: complete requirement traceability; all approved configuration
tests passing; reviewed production scoreboard/generator/coverage integration;
100% agreed reachable coverage with convergence evidence; released pool analysis;
all survivors explained; report 4-6 pages; AI analysis; accurate contributions;
real demo link; original protected files unchanged; final starter/rubric review.

## 7. Ownership
P1: this plan, driver, monitor, directed integration and interface handoff.
P2: production reference-queue scoreboard, functional coverage and closure.
P3: pyvsc generator, constraints, seeded regression and mutation survivor analysis.
Shared: final integration, report, AI log, contribution review, commits and demo.
No teammate names or completed contributions are inferred from starter files.
