# Three-to-five-minute demonstration

Run commands inside Ubuntu with the existing course venv. The instructions distinguish live simulation from previously generated evidence.

```bash
cd /home/natalia/Project1EEE4701
source /home/natalia/craft-vv-student/.venv/bin/activate
sed -n '1,90p' vplan.md
sed -n '1,110p' tb/driver.py
sed -n '1,110p' tb/monitor.py
sed -n '70,145p' tb/fifo_env.py
cd tb
SEED=1 make SIM=icarus SIM_BUILD=/tmp/p1_demo_directed \
 COCOTB_RESULTS_FILE=/tmp/p1_demo_directed.xml \
 TESTCASE=test_reset_values,test_overflow_underflow,test_simultaneous_boundaries,test_wrap_all_offsets,test_reset_mid_traffic
SEED=7 SOAK=200 MAX_CYCLES=5000 RESULTS_DIR=/tmp/p1_demo_crv \
 make SIM=icarus SIM_BUILD=/tmp/p1_demo_crv_build \
 COCOTB_RESULTS_FILE=/tmp/p1_demo_crv.xml TESTCASE=test_crv
cd ..
cat evidence/mutation/released_mutation_results.log
cat evidence/reproducibility.json
```

Open coverage/convergence.png and coverage/stimulus_distribution.png in the file viewer. Display REPORT.pdf and the timeline. Do not claim the displayed mutation log was generated live.

Suggested narration:
- 0:00-0:35: "We verify the provided synchronous FWFT FIFO. Writes at full are dropped, reads at empty ignored, and acceptance uses pre-edge state. The assignment mentions extra interfaces absent from this packet; our plan documents that."
- 0:35-1:15: Show driver and monitor. "Natalia's driver drives on falling edges. The independent monitor reads actual pins before and after the rising edge. The team queue scoreboard checks count, flags, valid head and ordering, with history on failure."
- 1:15-1:45: Run the five directed tests. Explain boundary simultaneous requests, occupied reset and the corrected every-offset wrap test.
- 1:45-2:30: Run seed 7 CRV. "The reused pyvsc transaction has explicit seed state. We measure occupancy, operations and data rather than assume intended probabilities."
- 2:30-3:15: Show convergence. Explain baseline holes, broader mode tuning, then finite targeted reset crosses. Distinguish random cycles from added closure cycles.
- 3:15-3:50: Show saved mutation results. "All eight released mutants failed actual assertions, with a passing clean baseline. There are no released survivors and no hidden score. Long triggers and timing faults remain risks."
- 3:50-4:20: Show repeat comparison and historical archive. "The repeat matches deterministic trace and coverage. November 10 evidence is preserved separately from this final integration."

Record the screen and narration, upload using the course-approved method, and replace DEMO_LINK.md. Optionally show a waveform if one is generated later; none is claimed in this package.
