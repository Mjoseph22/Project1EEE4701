# FINDINGS — Project 1 FIFO 

> At the default 8×8 configuration the suite passes the clean DUT and finds 8/8 released mutants. It has two known weaknesses: it never checks outputs before the clock edge, and it fails on the clean DUT at some other parameter settings.

Testbench commit: `d93505c`. Run date: 2026-12-03. The primary runs were made on Ubuntu by Natalia. The supplementary analysis on macOS and this write-up were AI-assisted (Claude Code).

## Score

| Pool | found | total | % |
|------|------:|------:|--:|
| released (practice), Ubuntu and macOS | 8 | 8 | 100 |
| hidden (reported at grading) | not yet reported | | |
| earlier team-written pool, macOS only (not committed on this branch) | 10 | 13 | 76.9 (10/10 non-equivalent) |
| blind-spot probes written for this report, macOS only | 1 | 4 | 25 |

The probes were chosen to attack suspected gaps, so 1/4 is not an estimate of overall detection.

**Command run:**

```bash
# Ubuntu: fresh clone of branch final_submission at d93505c
source ~/craft-vv-student/.venv/bin/activate
export CRAFT="$HOME/craft-vv-student"
export PYTHONPATH="$CRAFT/code/lib:${PYTHONPATH:-}"

make CRAFT="$CRAFT" SIM=icarus SEED=1 CRV_PROFILE=closure \
    CRV_REQUIRE_CLOSURE=1 RESULTS_DIR=evidence/seed1

SEED=1 CRV_PROFILE=closure CRV_REQUIRE_CLOSURE=1 \
python -m craft_mutate.mutate --tb "$PWD" \
    --dut "$CRAFT/code/dut/fifo.sv" \
    --pool "$CRAFT/code/tb/fifo/mutants_released.yaml" \
    --sim icarus --timeout 180 \
    --json "$PWD/evidence/mutation/released.json" --gate
```

**Environments:**

| | Ubuntu (primary) | macOS 26.6.2, arm64 (supplementary) |
|---|---|---|
| Used for | seeds 1, 7 and 42; released pool | released pool, team pool, probes, depth and width sweeps, 30-seed sweep |
| Icarus Verilog | 12.0 | 13.0 |
| Python | 3.12 | 3.12.16 |
| cocotb | 1.9.2 | 1.9.2 |

The macOS runs used pyvsc 0.9.5.27214109393, cocotb-coverage 1.2.0 and course packet 20260831 rev 8b9d934, whose DUT, spec, reference model, mutation harness and released pool match its `MANIFEST.sha256`. Nothing here was run with Verilator (grading stack: Verilator 5.020).

### Clean DUT on Ubuntu (WIDTH=8, DEPTH=8, SEED=1)

```text
** test_fifo.test_reset_values              PASS          41.00           0.00      53060.99  **
** test_fifo.test_overflow_underflow        PASS         321.00           0.00     147322.00  **
** test_fifo.test_simultaneous_boundaries   PASS         631.00           0.00     143947.03  **
** test_fifo.test_wrap_all_offsets          PASS        4031.00           0.03     144350.90  **
** test_fifo.test_reset_mid_traffic         PASS         651.00           0.00     149419.73  **
** test_fifo.test_crv                       PASS       17031.00           8.06       2114.21  **
** TESTS=6 PASS=6 FAIL=0 SKIP=0                        22706.01           8.41       2700.44  **

seed=1 profile=closure cycles=1700 closed_at=700 scoreboard_checks=1700 stats={'writes': 837, 'reads': 782, 'dropped_writes': 142, 'ignored_reads': 144, 'resets': 13} wall=8.1s
coverage model: 74/74 bins = 100.0%
```

### Seeds on Ubuntu (full suite, 8×8)

| Seed | Tests passed | CRV cycles | Closed at | Coverage | Dropped writes | Ignored reads | Resets | Compared with macOS |
|-----:|-------------:|-----------:|----------:|---------:|---------------:|--------------:|-------:|---------------------|
| 1 | 6/6 | 1,700 | 700 | 74/74 | 142 | 144 | 13 | identical |
| 7 | 6/6 | 2,150 | 1,150 | 74/74 | 219 | 231 | 15 | identical |
| 42 | 6/6 | 1,950 | 950 | 74/74 | 156 | 197 | 19 | not run on macOS |

"Identical" covers the CRV cycle counts, scoreboard statistics, occupancy histogram and data-class counts: seeds 1 and 7 reproduced across both hosts and both Icarus versions.

### Released pool on Ubuntu

```text
[baseline] running clean fifo.sv through Project1EEE4701-verify ...
  clean RTL: 6 tests passed.

  [found  ] full_offbyone        (test-failed)  -- full asserts one entry too early (cnt == DEPTH-1)
  [found  ] empty_offbyone       (test-failed)  -- empty asserts one entry too early (cnt == 1)
  [found  ] ignore_full          (test-failed)  -- writes are accepted even when full (overflow)
  [found  ] ignore_empty         (test-failed)  -- reads are accepted even when empty (underflow)
  [found  ] count_wr_dec         (test-failed)  -- a write-only cycle decrements the count
  [found  ] rd_data_wrptr        (test-failed)  -- rd_data reads from the write pointer instead of the read pointer
  [found  ] mem_corrupt          (test-failed)  -- stored data is corrupted (+1) on write
  [found  ] wrptr_wrap_early     (test-failed)  -- write pointer wraps one slot early

==== found/total = 8/8  =  100.0%  (threshold 90%) ====
```

`test_overflow_underflow` uses no randomness and finds all eight by itself, so this score does not depend on `SEED`.

### Which test finds what (macOS, DEPTH=8, each test run alone)

| Test | released (of 8) | team pool, non-equivalent (of 10) |
|------|----------------:|----------------------------------:|
| `test_reset_values` | 4 | 1 |
| `test_overflow_underflow` | 8 | 5 |
| `test_simultaneous_boundaries` | 8 | 8 |
| `test_wrap_all_offsets` | 6 | 4 |
| `test_reset_mid_traffic` | 6 | 5 |
| `test_crv` (seed 1) | 8 | 10 |

The team-pool mutants found were `rdptr_wrap_early`, `simul_count_inc`, `simul_drops_write`, `simul_drops_read`, `read_no_dec`, `full_simul_accepts_write`, `overflow_overwrites_head`, `empty_from_ptrs`, `reset_loses_to_write` and `reset_keeps_rdptr`. The three simultaneous read/write mutants and `full_simul_accepts_write` were found only by `test_simultaneous_boundaries` and `test_crv`.

### Other depths (macOS, full suite, seed 1)

| DEPTH | released | team pool | probes |
|------:|---------:|----------:|-------:|
| 4 | 8/8 | 10/13 | 1/4 |
| 5 | 8/8 | 11/13 | 1/4 |
| 8 | 8/8 | 10/13 | 1/4 |
| 16 | 8/8 | 10/13 | 1/4 |

### Seed sweep on the clean DUT (macOS, `test_crv`, seeds 1–30, 8×8)

- All 30 seeds passed and closed 74/74 bins. Closure came at cycle 250 (fastest), 650 (median) and 2,000 (slowest), measured at 50-cycle checkpoints.
- Together the runs checked 50,950 cycles, including 4,259 dropped writes, 5,279 ignored reads and 444 resets.
- Pooled over the 30 seeds, each mode's measured `wr_en` and `rd_en` rates were within 0.6 percentage points of the values intended in `crv/fifo_txn.py`.

## Survivors

No released mutant survived on either host. These six survived at DEPTH=8 on macOS.

| Mutant | What it changes | Reachable by my stimulus? | Observable by my checks? | Why it survived |
|--------|-----------------|---------------------------|--------------------------|-----------------|
| `full_from_msb` (team) | `full` taken from the count MSB | yes | no at power-of-two DEPTH | Equivalent when DEPTH is a power of two; found at DEPTH=5 |
| `rd_data_zero_when_empty` (team) | `rd_data` forced to 0 while empty | yes | no | The spec defines `rd_data` only when `!empty`, so we do not check it when empty |
| `wrptr_wrap_ge` (team) | write-pointer wrap compares with `>=` instead of `==` | no state distinguishes it | no | Equivalent: the pointer never exceeds DEPTH-1 |
| `full_low_while_rd_en` (probe) | `full` reads 0 while `rd_en` is high on a full FIFO | yes | **no** | Violates spec rule 5 before the edge. We sample only after the edge, when a FIFO that saw `rd_en` can no longer be full |
| `head_zero_on_full_read` (probe) | `rd_data` reads 0 while `rd_en` is high on a full FIFO | yes | **no** | Same sampling gap: the value a reader would capture on that edge is never compared |
| `async_reset` (probe) | reset becomes asynchronous | yes | **no** | `rst_n` changes on the falling edge and we sample after the next rising edge, where both reset styles show the same state |

The reasons given for the three probe survivors come from reading the RTL against the driver and monitor timing; we did not run a separate witness test.

Probe definitions (text replacements in `fifo.sv`):

```text
full_low_while_rd_en
  assign full    = (cnt == DEPTH);  ->  assign full    = (cnt == DEPTH) && !rd_en;
  assign do_wr = wr_en & ~full;     ->  assign do_wr = wr_en & (cnt != DEPTH);
head_zero_on_full_read
  assign rd_data = mem[rd_ptr];     ->  assign rd_data = (rd_en && cnt == DEPTH) ? '0 : mem[rd_ptr];
async_reset
  always_ff @(posedge clk) begin    ->  always_ff @(posedge clk or negedge rst_n) begin
reset_keeps_wrptr   (found)
  wr_ptr <= '0;                     ->  wr_ptr <= wr_ptr;
```

A caution about two found mutants: `reset_keeps_rdptr` and `reset_keeps_wrptr` were caught at cycle 2 because a pointer that is never reset stays X in Icarus. This does not show that the mid-traffic reset tests would catch a pointer that powers up valid but is not cleared by a later reset.

### Failures on the clean DUT at other parameters

Full suite, seed 1, macOS.

| WIDTH | DEPTH | Result (default) | Result with `CRV_REQUIRE_CLOSURE=0` |
|------:|------:|------------------|-------------------------------------|
| 8 | 4, 5, 6, 7, 8, 16, 32 | 6/6 pass | 6/6 pass |
| 16, 32 | 8 | 6/6 pass | 6/6 pass |
| 16 | 5 | 6/6 pass | 6/6 pass |
| 1 | 8 | 4/6: `test_reset_mid_traffic`, `test_crv` (71/74 bins) | 5/6 |
| 2 | 8 | 4/6: `test_reset_mid_traffic`, `test_crv` (73/74 bins) | 5/6 |
| 64 | 8 | 5/6: `test_crv` (71/74 bins) | 6/6 pass |
| 8 | 3 | 5/6: `test_crv` (52/59 bins) | 6/6 pass |
| 8 | 2 | 5/6: `test_crv` (42/56 bins) | 6/6 pass |
| 8 | 1 | DUT does not compile (`fifo.sv:44`) | same |

| Failure | Cause |
|---------|-------|
| `test_reset_mid_traffic`, WIDTH 1 and 2 | Testbench bug: `test_fifo.py` line 134 writes the loop index without `& MASK`, and the legality check rejects it (`wr_data 0x4 wider than 2 bits`) |
| Coverage, WIDTH 1 and 2 | Unreachable data bins. At WIDTH=1 the pattern values collide in `data_bin`, hiding `zero`, `ones` and `other`; at WIDTH=2 all four values are named patterns, so `other` cannot occur |
| Coverage, WIDTH 64 | `ones`, `alt01` and `alt10` are never hit. The likely cause is that the pattern fields in `crv/fifo_txn.py` are only 32 bits wide |
| Coverage, DEPTH 2 and 3 | Occupancy zones overlap, so some bins are unreachable; the coverage model assumes DEPTH ≥ 4 |
| DEPTH 1 | Limitation of the supplied DUT, not of the testbench |

None of these has been fixed. `make` exited with status 0 on the failing runs, so judge a run by its `TESTS=… FAIL=…` line or `results.xml`.

## What I changed, and what it bought

No testbench source was changed for this report. The rows compare stimulus options that already exist in the suite, measured on macOS.

| Change | Score before | Score after | Which survivors it caught |
|--------|-------------:|------------:|---------------------------|
| CRV profile `baseline` → `closure` (functional coverage, 30 seeds each) | median 69/74 bins, best 71/74, after 4,800 cycles | 74/74 on 30/30 seeds, by cycle 2,000 at latest | Mutation score was not measured for `baseline`. Coverage gained: all three `top.reset_occ` bins (`baseline` issues no mid-traffic reset) and the `ge_depth` write and read burst bins, which `baseline` missed on 25 and 21 seeds |
| Directed tests alone → directed plus `test_crv` (released + non-equivalent team mutants) | 18/18 | 18/18 | None. The directed tests (combined) and `test_crv` (seed 1) each find all 18 |

## Residual risk

What this suite still cannot catch, or has not shown:

1. **Same-cycle faults.** Outputs are compared once per cycle, 1 ns after the rising edge. A wrong flag or wrong `rd_data` that exists only between an input change and the edge passes, including the data a reader would capture on that edge. Two probes demonstrate this.
2. **Reset timing.** The suite cannot tell a synchronous reset from an asynchronous one.
3. **Transients.** A glitch that settles before the sample point is invisible.
4. **History-dependent faults.** Runs are finite (1,700 CRV cycles at the default seed). A fault that needs a longer history, or a particular data value in a particular state, can escape.
5. **Coverage is not correctness.** The three non-equivalent survivors passed with coverage fully closed. Slot and wrap bins follow model-based shadow pointers, not the DUT's own pointers.
6. **Untested environments.** Both hosts ran Icarus only. There is no result for Verilator or the hidden pool, and the suite has no SystemVerilog assertions or formal proof.

**If I had another day:** add a second comparison just before the rising edge, checking `count`, `full`, `empty` and the head against the model's pre-edge state. It targets all three non-equivalent survivors, which makes it worth more than further random cycles. We expect it to catch them but have not tried it. After that, fix the unmasked write at `test_fifo.py` line 134.
