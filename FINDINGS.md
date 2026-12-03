# Verification findings and evidence status

## Current final branch

No simulation, coverage, or mutation result is present in this checkout. The final branch contains the testbench sources only; the DUT and `models.fifo_model` are external. This document therefore makes no pass/fail, coverage-percentage, or mutation-score claim for `origin/final_submission`.

Static review confirms a queue scoreboard, direct count/flag invariants, FWFT head checking when nonempty, five directed tests, seeded CRV, and the coverage items listed in `vplan.md`. There is no SV assertion file or in-repository mutation runner.

## Historical evidence, not final-branch evidence

The older `origin/final-submission` branch contains an integrated package with saved reports claiming 84/84 tests, 100% modeled coverage, and 8/8 released mutants. Those claims belong to that older package and its archived `tb/`, scripts, and evidence tree. Because those artifacts are absent here and the layouts differ, they must not be reported as results of this branch without a fresh rerun and review.

## Risks and required evidence

- External DUT, specification, reference model, simulator, and Python environment are not versioned here.
- Coverage assumes distinct zones and `DEPTH >= 4`; small parameters require reachability review.
- Wrap coverage is a shadow accepted-operation proxy, not private RTL pointer coverage.
- Empty `rd_data` is unspecified and not checked.
- Finite random runs do not prove all histories, timing, metastability, or unsupported parameters.
- No mutation survivors or detections can be analyzed from this branch.

Run the clean suite with the actual course package, preserve XML/logs and coverage files, run the official mutation pool if required, and record tool versions. Confirm whether historical results were rerun against this exact commit. A recorded demonstration URL is also missing.
