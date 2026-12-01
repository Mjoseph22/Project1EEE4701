# Final validation - November 30, 2026 EST

All final simulations ran inside Ubuntu from /home/natalia/Project1EEE4701, final-integration, using the existing course venv. UTC log times on December 1 correspond to November 30 evening EST. Earlier /mnt/c campaigns are separately preserved and excluded from the totals here.

**84/84 tests passed across 14 runs; 42,629 checked cycles.** This includes 70/70 directed test executions and 14/14 CRV executions. The four configurations on two simulators all passed (8/8 matrix runs). Five distinct default-width seeds: 1, 7, 42, 4701, 4705; seed 1 repeated exactly. Counts exclude exploratory baselines, mutation runs, package smoke and historical November 10 results.

| Run | Tests | Directed checks | CRV checks | Bins closed | Targeted cycles |
|---|---:|---:|---:|---:|---:|
| final_seed1 | 6/6 | 627 | 2301 | 162/162 | 99 |
| final_seed7 | 6/6 | 627 | 2339 | 162/162 | 137 |
| final_seed42 | 6/6 | 627 | 2322 | 162/162 | 120 |
| final_seed4701 | 6/6 | 627 | 2296 | 162/162 | 94 |
| final_seed4705 | 6/6 | 627 | 2312 | 162/162 | 110 |
| repeat_seed1 | 6/6 | 627 | 2301 | 162/162 | 99 |
| matrix_icarus_8_8 | 6/6 | 627 | 2339 | 162/162 | 137 |
| matrix_icarus_1_2 | 6/6 | 105 | 2211 | 69/69 | 9 |
| matrix_icarus_16_3 | 6/6 | 155 | 2214 | 92/92 | 12 |
| matrix_icarus_9_16 | 6/6 | 2107 | 2740 | 274/274 | 538 |
| matrix_verilator_8_8 | 6/6 | 627 | 2339 | 162/162 | 137 |
| matrix_verilator_1_2 | 6/6 | 105 | 2211 | 69/69 | 9 |
| matrix_verilator_16_3 | 6/6 | 155 | 2214 | 92/92 | 12 |
| matrix_verilator_9_16 | 6/6 | 2107 | 2740 | 274/274 | 538 |

The 8x8 model has 162 required reachable bins. Width 1 aliases corner data, giving 69 bins at depth 2; 16x3 has 92 and 9x16 has 274. Every final run closed its own model, with zero remaining holes. Each final CRV run includes 2 initial reset cycles, 2,200 random draws (including reset draws), plus measured targeted closure. Random statistics exclude directed closure; check counts include it.

## Reproducibility and independent validation

Seed 1 matches in every JSON field except wall_s, including the complete coverage counters, first-hit cycles, convergence, closure, scoreboard statistics and stimulus hash:
91b53fbc22fd1762caf4d8fdd31b0a691fce16115172085dcda0dcd9941e838f

See evidence/reproducibility.json and evidence/coverage_selfcheck.json. scripts/analyze_results.py reconstructs occupancy x operation, acceptance tuples and reset crosses from all recorded pin traces and checks legality and trace hashes. It passed for every final run. These checks detect sampler bookkeeping errors; they do not prove DUT correctness independently of the specification.

## Baselines and failures retained

The untouched team checkout failed test discovery: missing crv import (evidence/baseline). The valid integrated coverage baseline is evidence/coverage_baseline: 80/162 after 2,000 random cycles. Improved randomized traffic reaches 144/162, and final seed 1 uses 99 targeted cycles to close the remaining reset holes, followed by 200 random soak cycles.

Earlier coverage-sampling and ampersand path errors remain in evidence/interrupted_campaign. No failing assertion was disabled. Verilator only waives WIDTHEXPAND for the unchanged course RTL. Tool versions: Python 3.12, cocotb 1.9.2, Icarus 12.0, Verilator 5.032; exact pip freeze in evidence/tool_versions.txt.

## Mutation and integrity

Official campaign: clean baseline 6/6; released found/total 8/8, all test-failed. Independent replays have parseable XML with actual failed assertions for all eight; no infrastructure failures count. See FINDINGS.md. The pinned make flow returned zero for mutant assertion failures, which is why the runner checks XML as well as exit status.

Protected course hashes match the pre-integration manifest, and main remains adb63896ed9ba157cc80964faea7c6c3c6cf0b28. Legacy HW4/HW5 and the reused transaction class remain byte-identical. No hidden score, untested configuration result, recorded demo or prior submission is claimed.

Exact command vectors, environment, start time, exit code, logs and results.xml are stored per evidence run. Rerun commands are in README.md; mutation command in evidence/mutation/command.json.

## Fresh package smoke
A fresh isolated extraction of the submission passed all six tests at 8x8 on Icarus, seed 42, with full closure enabled. Source bytes match the final manifest. Exact command, XML and logs: evidence/package_validation.json and evidence/package_smoke/. This extra run is excluded from the 84-test/42,629-cycle final campaign total.
