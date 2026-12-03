# AI assistance log and reconciliation record

This records only evidence available in the repository and Git history. It does not claim private conversations or student reflections that are not present.

## Preserved historical interaction

The imported `ai_log.md` from `origin/final-submission` described a November integration effort with a different `tb/` layout, closure infrastructure, coverage revisions, WSL campaigns, and saved simulation/mutation evidence. That is legitimate historical documentation for the older package. Its measurements are not reclassified as results for the current final team implementation.

## Corrections for this branch

- Removed references to nonexistent `tb/`, `scripts/`, `coverage/`, `evidence/`, `VALIDATION.md`, and `REPORT.pdf`.
- Corrected coverage to match `coverage_model/fifo_cov.py`: zone/operation, data, burst, slot, wrap, and reset items only.
- Corrected data wording: `top.data` classifies `wr_data` on a requested write; slot/wrap items sample accepted operations.
- Removed unsupported current-branch claims for test counts, coverage percentages, mutation score, tool versions, and deterministic replay.
- Retained historical AI provenance as a manual-review item rather than inventing missing interactions.

The current source uses a falling-edge driver, post-edge pin monitor, `FifoModel` queue scoreboard, pyvsc roll constraints, and a seeded mode sequencer. No result archive is present. Team members must review this log and add any missing legitimate interactions or personal reflections before submission.

## Historical record preserved from the previous branch

The following statements are retained as historical AI-assisted work and measurements from `origin/final-submission`; they are not current-branch results:

- The earlier plan predicted pre-state gating for simultaneous requests, falling-edge stimulus for race reduction, non-power-of-two wrap activity, legal full-write/empty-read requests, and the absence of `almost_full` and selectable non-FWFT interfaces.
- The previous integration log reported an initial Icarus/Verilator matrix, a Verilator warning correction, legacy HW4/HW5 checks, and an 8/8 released-mutant result. Those runs used the older integrated package and its archived evidence.
- The previous integration predictions identified center-biased baseline traffic, rare reset crosses, and width-one data aliases as risks. It also recorded a stale coverage-cross ordering defect and a corrected every-offset test setup.
- The previous WSL log reported 80/162 baseline bins, 144/162 improved bins, and 162/162 after targeted closure, plus 84 passing tests and an 8/8 mutation result. These figures remain historical only because the evidence tree and implementation are not in this final branch.

The historical log explicitly marked student prediction/reflection and team review as requiring human confirmation. That status is preserved; AI text must not be presented as a student's personal reflection.
