# Demonstration plan

The current repository has no saved simulation output, waveform, report PDF, or recording. After the external course package is available, use PowerShell from the repository root:

```powershell
$env:CRAFT = 'C:\path\to\craft-vv-student'
$env:SEED = '1'
$env:TESTCASE = 'test_reset_values,test_overflow_underflow,test_simultaneous_boundaries,test_wrap_all_offsets,test_reset_mid_traffic'
make SIM=icarus
Remove-Item Env:TESTCASE
$env:TESTCASE = 'test_crv'
$env:RESULTS_DIR = "$PWD\demo-results"
make SIM=icarus
```

Show `fifo_env.py`, `test_fifo.py`, the CRV modes in `crv/`, and coverage items in `coverage_model/fifo_cov.py`. Explain that the scoreboard predicts from observed pins and the model is supplied externally.

Do not narrate pass counts, coverage percentages, mutation detections, or tool versions until commands have run and logs/XML/results have been preserved. The older branch's evidence must not be shown as a live result for this branch. Upload the recording through the course-approved service and put its URL in `DEMO_LINK.md`.
