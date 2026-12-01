# Released mutation findings - integration evidence for Person 3 review

Current command is recorded in evidence/validation.json, entry `mutation`.
Harness: unchanged `code/lib/craft_mutate/mutate.py`; pool: unchanged
`code/tb/fifo/mutants_released.yaml`; suite: new directed integration test;
configuration: WIDTH=8 DEPTH=8 always-FWFT; simulator: Icarus.

Clean baseline passes. Found/total: **8/8**. All outcomes are `test-failed`,
not build failures or timeouts. Evidence: mutation.log and mutation.json.

| Mutant | Found | Relevant checking |
|---|---|---|
| full_offbyone | yes | count/full model consistency during fill |
| empty_offbyone | yes | count/empty consistency during occupancy transitions |
| ignore_full | yes | rejected full write and queue preservation |
| ignore_empty | yes | ignored empty read and occupancy checking |
| count_wr_dec | yes | accepted write occupancy increment |
| rd_data_wrptr | yes | valid head comparison |
| mem_corrupt | yes | data integrity against model |
| wrptr_wrap_early | yes | repeated fill/drain and head ordering |

The checking column identifies relevant protections, not a claim about the
first failing assertion: the standard harness summarizes outcomes without
retaining each mutant's full failure transcript. No released survivors exist
to analyze. No equivalence claim or hidden-pool result is made.

Person 3 must review these results, integrate the random suite, run the agreed
seed/configuration campaign, rerun the harness on the final integrated suite,
and replace or extend this analysis with actual survivor evidence if any.
