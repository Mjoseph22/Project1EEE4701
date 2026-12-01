# Mutation-quality findings

## New integrated suite result
Official course harness: **8/8 released mutants found (100%)**, seed 1, WIDTH=8, DEPTH=8, Icarus. Clean baseline: 6/6 tests passed. All official outcomes are test-failed. No timeout, compiler failure, missing import or simulator crash was credited. Raw evidence is evidence/mutation/released_mutation_results.log and released.json; full isolated replay logs/XML and command.json files establish the first divergences below.

| Released mutant | Failed tests / 6 | First divergence |
|---|---:|---|
| full_offbyone | 5 | cycle 11: full 1 != model 0; full=1 but count=7 |
| empty_offbyone | 6 | cycle 1: empty 0 != model 1; empty=0 but count=0 |
| ignore_full | 3 | cycle 13: count 9 != model 8; full 0 != model 1; illegal occupancy 9; expected 0..8; rd_data 0xee != head 0x10 |
| ignore_empty | 3 | cycle 3: count 15 != model 0; empty 0 != model 1; illegal occupancy 15; expected 0..8 |
| count_wr_dec | 6 | cycle 4: count 15 != model 1; illegal occupancy 15; expected 0..8 |
| rd_data_wrptr | 6 | cycle 4: rd_data -- != head 0xa5 |
| mem_corrupt | 6 | cycle 4: rd_data 0xa6 != head 0xa5 |
| wrptr_wrap_early | 5 | cycle 12: rd_data 0x17 != head 0x10 |

Cycle numbers are local to the first failing cocotb test, not one global cycle across all tests. The original November 10 result was also 8/8 but used Natalia's directed adapter; it is preserved separately and does not establish this result.

## Survivors and honest alternative
There are **zero observed released survivors**. The hidden pool is unavailable. The rubric's request for two actual survivor analyses cannot literally be satisfied from an empty survivor set. The following are hypothetical residual fault classes, not observed mutants or detections:

1. **Long-history/data-trigger corruption.** A fault activated only after a particular long word sequence, occupancy history, or thousands of wraps may never activate in 2,200 random draws. A queue checker will catch the first visible wrong head if it activates, but coverage of single-cycle bins does not ensure activation. Add temporal sequence coverage, longer soak campaigns with trigger-sensitive patterns, and independent formal properties where permitted. This extension has not been executed and no detection credit is claimed.
2. **Timing or transient-control corruption.** A glitch between the monitor's two sampling windows or a reset timing fault can evade stable half-cycle stimulus. This suite checks synchronous reset priority and post-edge state, not analog setup/hold or metastability. Extend pin stability assertions, vary legal clock/reset phasing and inspect waveforms, or use timing-aware verification. No electrical timing proof is claimed.
3. **Untested parameter fault.** A bug only at DEPTH=1 or very large widths/depths can survive the four-configuration matrix. Establish the supported domain before adding configurations; the zero-width pointer expression makes depth one unresolved.

The hidden grading contract awards full mutation credit at 90%, but released 100% is not a hidden-score estimate. No experimental mutants were added to or substituted for the official pool.
