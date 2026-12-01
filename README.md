# EEE 4701 Project 1: synchronous FIFO verification

**Grading branch: final-submission.** [Open the complete submission](https://github.com/Mjoseph22/Project1EEE4701/tree/final-submission). The original main branch is preserved. Clone with: git clone --branch final-submission https://github.com/Mjoseph22/Project1EEE4701.git. See PUBLICATION_STATUS.md; older no-commit statements describe the original validation checkpoint.

Final integration of the existing team sources, with original November work preserved. Start with VALIDATION.md for measured results, REPORT.pdf for the six-page report, and RUBRIC_AUDIT.md for remaining manual requirements. This package does not assert that an earlier submission was made.

## Run in Ubuntu

```bash
cd /home/natalia/Project1EEE4701
source /home/natalia/craft-vv-student/.venv/bin/activate
python scripts/run_campaign.py explore
python scripts/run_campaign.py final
PYTHONPATH=/home/natalia/craft-vv-student/code/lib python scripts/run_mutation.py
python scripts/analyze_results.py
```

The campaign commands write evidence directories of the same names. Preserve shipped evidence before repeating a full campaign; for a one-off run choose a new RESULTS_DIR and COCOTB_RESULTS_FILE. All runs execute inside Ubuntu with the existing course venv; do not install a newer cocotb or pyvsc.

```bash
cd tb
SEED=42 CRV_PROFILE=closure MAX_CYCLES=5000 SOAK=200 \
 RESULTS_DIR=/tmp/p1_demo_results make SIM=icarus \
 SIM_BUILD=/tmp/p1_demo_build COCOTB_RESULTS_FILE=/tmp/p1_demo.xml
```

For another course checkout pass CRAFT=/path/to/craft-vv-student to make. Required unmodified dependencies: code/dut/fifo.sv, code/dut/specs/fifo.md, code/lib/models/fifo_model.py, code/lib/craft_mutate, code/tb/fifo/mutants_released.yaml and code/requirements.txt. Exact installed versions are in evidence/tool_versions.txt. WIDTH/DEPTH are FIFO_WIDTH/FIFO_DEPTH make variables; supported validated matrix: 8/8, 1/2, 16/3, 9/16.

The five directed tests and test_crv run by default. TESTCASE selects a comma-separated subset. SEED controls Python, pyvsc and the separate sequencer RNG. CRV_PROFILE=baseline selects center-seeking HW5 probabilities. closure uses eight varied modes, a targeted pass after 2,000 random cycles and a soak. ENABLE_TARGETED_CLOSURE=0 disables the targeted pass for comparison. MAX_CYCLES must allow 2,000 cycles plus SOAK to reproduce the full final campaign. CRV_REQUIRE_CLOSURE defaults to 1 for closure. Coverage is reset per simulator process; run one test_crv per invocation.

Simulator make exit codes alone are insufficient: the pinned cocotb flow can return 0 with assertion failures. The scripts require nonempty XML, zero failure/error cases and a successful command. Mutation replays inspect XML for real assertion detections.

## Layout and provenance

tb contains the original Person 1 driver/monitor, team scoreboard/environment and tests. crv contains the reused transaction class plus new sequencing/closure. coverage_model contains cocotb-coverage implementation. coverage contains measured plots and summaries. evidence contains commands, logs, XML, traces and replay results. historical_evidence preserves original archive, timestamps, hashes, Git records and relevant execution history.

No course source is modified or required to be copied into the submission. Generated simulator builds remain in /tmp and are excluded. The clean submission includes no venv, credentials, Git metadata or Python caches.

Manual actions remain: personal AI reflection, teammate attribution review, authentic local commits/push approval, recorded demo/link, final submission and email sending. See DEMO_LINK.md and EMAIL_DRAFT.txt.

Report authoring: scripts/build_report.py uses ReportLab, pypdf, PDFium and Pillow from the Codex bundled document runtime, independently of the course simulation environment. These optional authoring libraries are not needed to run tests. The shipped report has six rendered and visually inspected pages.
