# Coverage closure and measured stimulus

The final default 8x8 model has 162 reachable required leaf bins, counted once each. No explicit numerical course target was supplied; the project chooses full reachable-bin closure. The original 159-bin preliminary model lacked three lifecycle bins and is not used for final percentages.

| Iteration | Change | Random draws | Total monitored cycles | Covered bins | Coverage |
|---|---|---:|---:|---:|---:|
| Baseline | HW5 center-seeking traffic | 2000 | 2002 | 80/162 | 49.38% |
| Improved random | Eight modes, data bias, bursts, idle, random resets | 2000 | 2002 | 144/162 | 88.89% |
| Targeted closure, seed 1 | Missing exact reset occupancy/request combinations | 2000 | 2101 | 162/162 | 100% |
| Final soak | 200 further random draws | 2200 | 2301 | 162/162 | 100% |

Actual baseline holes include occupancies 7/8, boundary request/acceptance crosses, long bursts, reset crosses and full traversal. Improved random hits all non-reset bins; it misses occupancy-7 reset and 17 reset-cross bins. The targeted phase consumes 99 cycles including legal occupancy setup and reset requests, with no artificial coverage sampling. These are measured holes in JSON, not manufactured examples.

Closure routine checks each seed's holes rather than assuming the seed-1 list. Targeted cycles for default seeds 1,7,42,4701,4705 are 99,137,120,94,110. Directed setup is justified for finite rare reset combinations; the earlier mode tuning provides most closure. All five final seeds reach 162/162.

The coverage curve x-axis is actual monitored cycles (includes setup and closure), unlike the random-loop closed_at field. Seed 1 reaches full closure at monitored cycle 2101, after 2000 random draws and 2 reset setup cycles. It ends at 2301 after soak.

## Measured distributions
Baseline occupancy counts: [1, 12, 97, 901, 906, 80, 3, 0, 0]; no full visits.
Improved random occupancy counts: [571, 314, 154, 121, 112, 117, 124, 129, 335].
Final seed-1 normal random-operation counts: {'idle': 375, 'write': 681, 'read': 766, 'simul': 353}, denominator 2175. There are 25 random reset draws (17 partial, 5 empty, 3 full), separately counted; targeted cycles and two initial resets are excluded from this random distribution.

Final requested-write data classes: {'other': 653, 'ones': 122, 'alt10': 79, 'zero': 108, 'alt01': 72}. They include rejected write requests, whereas the coverage data point samples accepted writes only. Non-corner random data may also equal a corner, so observed corner percentages need not exactly equal bias roll percentages. Width-one classes alias and are merged.

Per-mode probabilities aggregated over the five distinct seeds (not repeated seed or matrix):
| Mode | Samples | P(write) intended / measured | P(read) intended / measured |
|---|---:|---:|---:|
| HOLD_FULL | 1407 | 65 / 61.76% | 40 / 40.01% |
| DRAIN | 1324 | 15 / 14.88% | 85 / 87.99% |
| BURST_RD | 1155 | 0 / 0.00% | 100 / 100.00% |
| HOLD_EMPTY | 1491 | 40 / 39.97% | 65 / 63.72% |
| MIXED | 1496 | 70 / 68.58% | 70 / 70.32% |
| BURST_WR | 1464 | 100 / 100.00% | 0 / 0.00% |
| IDLE | 1306 | 15 / 16.39% | 15 / 16.54% |
| FILL | 1237 | 85 / 86.26% | 15 / 16.09% |

Seed 1 HOLD_FULL reads measured 48.23% versus intended 40%; across five seeds the rate is 40.01%. Thus a single short mode sample did not match the source comment's generic 'within a few points' claim. Across the campaign, deviations still exist (e.g. HOLD_FULL writes 61.76% versus 65%). These are observed finite-campaign rates, not proof of exact independent uniform solver draws.

The reused class avoids conditional vsc.dist and uses hard roll implications plus solve_order as documented for the pinned course version. We validate actual generated legality and distributions; we do not claim a new exhaustive characterization of the pyvsc solver.

Exact burst lengths, binned write/read runs, boundary requests, reset conditions, raw traces and YAML coverage databases are retained in each run. Plots are generated only from these JSON records. Statistical and coverage definitions are in vplan.md. Independent trace-based cross reconstruction passes.

## Illegal and ignored bins
No legal overflow/underflow request is illegal. All Boolean reset/read/write combinations have defined synchronous priority. Impossible acceptance tuples are excluded from goals and instead fail the scoreboard; count outside 0..DEPTH and unknown controls/valid outputs are errors. Reset cycles skip ordinary operation/data coverage. Empty output data is undefined and ignored. This is the defensible Security & Trust interpretation for the supplied interface.

## Optional graduate extension feasibility
The occupancy plot compares measured proportions with uniform. The traffic has state and burst dependence, so independent-draw formulas do not directly apply. A separately designed sequence of DEPTH forced write-only cycles followed by simultaneous requests would reach full-with-read with probability one under a correct DUT, but is a proposed constrained sequence, not a performed probabilistic experiment. A meaningful closure-versus-mutation correlation needs separate suites/campaigns; the single final 8/8 score does not establish correlation. Full optional extension is not claimed.
