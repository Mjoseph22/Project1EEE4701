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
