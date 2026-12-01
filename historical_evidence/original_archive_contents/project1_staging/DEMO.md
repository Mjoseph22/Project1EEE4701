# Team demo script and checklist

**Recording URL: PENDING - no recording created.** Suggested duration: 6 minutes.

1. Person 1 (0:00-1:00): show `../../dut/specs/fifo.md` and `vplan.md`.
   Explain FWFT, synchronous reset, full write rejection and simultaneous boundary
   gating. State missing almost-full/non-FWFT requirements explicitly.
2. Person 1 (1:00-2:15): show `tb/driver.py`, `tb/monitor.py`, and the step
   adapter in `test_integration.py`. Explain falling-edge drive, pre-state and
   settled post-state, and consumed data from before.head. Run the demo below.
3. Person 2 (2:15-3:30): show the actual production scoreboard and coverage
   collector when integrated. Until then show proposed bins and clearly label
   implementation/convergence pending. Never present directed cycle counts as
   measured functional coverage.
4. Person 3 (3:30-4:45): show current HW5 source `../fifo_crv/test_fifo.py`
   and repeatability logs; distinguish it from pending Project 1 generator.
   Show `evidence/mutation.json` and explain released versus hidden pools.
5. Whole team (4:45-6:00): show `VALIDATION.md`, draft report limitations,
   remaining checklist, reproducibility and actual division of work.

```bash
cd /home/natalia/craft-vv-student
source .venv/bin/activate
cd code/tb/fifo_project1
cat VALIDATION.md
make SIM=icarus WIDTH=16 DEPTH=3 SIM_BUILD=$HOME/.vvtemp/project1/demo-16-3
cat evidence/mutation.json
cat evidence/validation.json
# Full matrix and historical reruns (prepare before live presentation):
python run_validation.py
```

- [ ] Obtain starter and confirm required configurations / demo length.
- [ ] P2/P3 integrate and review their actual evidence.
- [ ] Re-run final matrix and inspect failing tests, not just shell exits.
- [ ] Finalize report, names and Git references.
- [ ] Rehearse commands in the recorded environment.
- [ ] Record demo; add real accessible URL; verify permission/link playback.
