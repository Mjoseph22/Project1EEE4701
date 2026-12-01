# AI assistance / Check the Machine

## Request and scope - 2026-11-10
User requested Person 1 verification planning, reusable driver/monitor,
integration tests, and evidence-based shared deliverables. Full original prompt
is retained in evidence/user-request.txt. No teammate results may be invented.

## Predictions recorded before first run
1. HW4's pre-state gating should give count 1 for simultaneous requests at empty
   and DEPTH-1 at full. Using post-state flags would be incorrect.
2. Falling-edge drive plus ReadOnly sampling should remove fixed-delay races;
   a continuous callback may finish after the driver's coroutine in that phase.
   Tests explicitly await the one-shot observation and check callback delivery.
3. Non-power-of-two depth 3 should exercise explicit pointer wrap. Depth 1 is
   unresolved because the written parameter domain has no lower bound.
4. An occupancy x request cross has 4*(DEPTH+1) reachable bins. Rejecting full
   writes or empty reads as illegal stimulus would hide real contract tests.
5. Almost-full and optional non-FWFT requirements cannot be supported by the
   available specification; drafting them as requirements would be inaccurate.

## AI-assisted coverage model
AI proposed occupancy, request, transition, burst, reset, inferred wrap, and
configuration bins in vplan.md. These are proposals, not measured coverage.
Person 2 must review reachability and implement collection. No constraints or
teammate modules were replaced. HW5 is historical source reused only as evidence
after rerunning it, not a completed Project 1 generator.

## Measurements, failures, corrections, verification
The initial Icarus matrix passed all four configurations. Continuous monitor
counts matched checked cycles: 112 (8x8), 43 (1x2), 54 (16x3), 204 (9x16).
The same counts passed on Verilator after the build correction below. This
supports the scheduling and non-power-of-two predictions for tested cases.
No driver/monitor functional failure was observed in these runs.

Unanticipated failure: all four initial Verilator builds stopped at the
protected RTL WIDTHEXPAND warning. Correction: add -Wno-fatal only to the new
Makefile's Verilator settings; preserve visible diagnostics and all assertions.
Verification after correction: 8/8 simulator/configuration tests passed,
826 directed cycles total. Initial failures remain in evidence/initial.

Fresh HW4: 731 cycles passed, seed 0xF1F04. Fresh HW5: two identical runs of
3,001 checked cycles, seed 4705, identical full statistics and stimulus SHA-256
recorded in VALIDATION.md. Released mutations: 8/8 found by test failures on
the new directed suite, clean baseline passing. Protected-file hashes match.

Coverage-model review confirmed that the contract allows all four requests at
every occupancy; almost-full and optional FWFT are absent. These are source
review findings, not measured Project 1 coverage. The coverage proposal still
needs Person 2 implementation and reachability/closure review. Depth 1 remains
unresolved. No fictional coverage percentage, teammate result or demo was added.

## Integration predictions - 2026-11-30 (AI proposals, not student attestation)
The current user requested all twelve phases of preservation, integration,
validation and packaging; the full current prompt is retained separately when
available in the local chat export. No claim of earlier final submission is made.
Before the formal baseline and closure campaign, the AI predicts:
- HW5-style center-seeking traffic will leave full/empty, idle-at-boundary,
  long-burst and reset crosses underexercised.
- Eight varied traffic modes with explicit roll solve order should improve
  occupancy extremes and data corners, but rare reset x exact occupancy x
  request bins may need targeted sequencing.
- All enable pairs, including full writes, empty reads and enables during
  synchronous reset, are legal for this actual FIFO. There is no illegal
  Boolean control combination. Unknown controls are asserted against; reset
  suppression and empty simultaneous acceptance are security coverpoints.
- WIDTH=1 aliases zero/ones/alternating data; impossible distinct classes must
  be merged, rather than claimed as missed coverage.
Student's own pre-run prediction: REVIEW REQUIRED. Do not retrospectively
attribute these AI predictions to Natalia.

Initial integration smoke run passed 6 tests. Review caught a coverage sampler
ordering defect: a CoverCross decorator sampled before its wrapped operation
coverpoint, causing a one-cycle stale operation in crosses. Evidence in
`evidence/initial` is retained as debugging evidence, not valid closure data.
The correction explicitly samples both coverpoints before each cross. The
formal baseline and improved campaigns will use the corrected sampler.

## WSL recovery and additional checks - 2026-11-30 EST
The first user-authorized workspace was Windows; the updated request designates WSL final-integration exclusively. Prior code and all evidence were preserved before incorporation. Untouched team baseline fails with missing crv import. Added lifecycle coverage for complete fill/drain and post-reset recovery before WSL formal campaigns. Prediction: these bins should be naturally reached by improved burst modes; baseline may miss full traversal. Corrected every-offset directed test to reset pointers then advance both exactly off positions. Driver now owns clock startup. Denominator is now 162 for 8x8; earlier 159-bin evidence remains historical to this integration, not the final model.

## Measured WSL results - November 30, 2026 EST
Actual updated prompt: evidence/FINAL_INTEGRATION_PROMPT.txt. AI-generated coverage/sequencer proposals and pre-run predictions are recorded above; Natalia's personal prediction/reflection remains STUDENT REVIEW REQUIRED.

Baseline 80/162, improved random 144/162, targeted 162/162. The remaining reset-only holes match the stated AI risk, and took 99 setup/closure cycles for seed 1. Added lifecycle bins were naturally reached by improved random. The narrow-width model aliases patterns as predicted. All 84 final tests pass; independent reconstruction verifies the coverage counters.

Measured mode rates are in coverage/aggregate_modes.json. Seed 1 HOLD_FULL read rate 48.23% differs from the 40% intention; five-seed aggregate 40.01%. Do not repeat the original source comment as a guaranteed bound on finite samples. No illegal stimulus was observed. Preserve unknown-value assertions and reject impossible states rather than declaring boundary requests illegal.

Corrections: missing imports/modules integrated; stale cross ordering fixed; Windows ampersand result path corrected before WSL relocation; pointer-offset test setup corrected; explicit pyvsc seed state added; initial/reset/pre-head checks retained. Final independent checks and protected hashes pass. Personal review is still required, not a retroactive student prediction.
