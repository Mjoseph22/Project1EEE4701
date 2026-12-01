# Rubric audit - final integration

Official source: Project 1 - Simulation Seam.pdf, pages 1-3. Status means verified evidence, not mere file presence. Hidden mutation grade and actual submission are not claimed.

| Requirement / grading category | Weight | Existing evidence and gap | Corrective action and final evidence | Status |
|---|---:|---|---|---|
| Mutation quality | 35% | Nov 10 directed 8/8 was historical only; hidden pool unavailable | Official final campaign clean 6/6, released 8/8; assertion replays, XML and first divergences in evidence/mutation | Complete for released pool; hidden result unavailable |
| Coverage/convergence | 25% | Original plan only; uploaded tests imported missing coverage module | cocotb-coverage model and sequencer; 80/162 ->144/162 ->162/162; raw baseline/improved/final, measured plots, independent counter check | Complete for chosen reachable-bin target |
| Layered environment | 15% | Natalia driver/monitor; team scoreboard/tests; missing imports | Retained original pin-only monitor and driver; reused queue checker/tests/pyvsc; checked reset, pre/post head and illegal state; 84/84 tests | Complete |
| Report/traceability | 15% | Original six-page provisional draft | Updated six-page REPORT.pdf/REPORT.md, vplan traceability, findings and timestamp boundaries; visually inspected | Complete technical report; actual-survivor limitation disclosed |
| Reproducibility | 10% | Original directed matrix and HW5 repeat; no final suite repeat | 14 final runs, five seeds, identical-seed deterministic match, 8 simulator/configuration runs, traces, XML, versions and exact commands | Complete |
| Verification plan | Included | Original vplan proposed bins and documented unknown interfaces | Updated F1-F9/ST1 traceability, risk, actual bins, legal/ignore policy and limitations | Complete |
| pyvsc legal CRV | Included | Reused uploaded FifoTxn; missing sequence module | New sequencer, explicit RandState, legality checked from actual pin traces, mode distributions measured | Complete |
| Full/empty/overflow/underflow/simultaneous/order/wrap/reset | Included | Existing directed tests and original adapter | Five team tests retained, exact-offset setup corrected; final matrix all passing | Complete within tested parameters |
| Security & Trust | Required | Actual interface has no illegal Boolean request pair | Reset-write and empty-simultaneous priority coverage; X and illegal count assertions; all security bins hit; limitation documented | Complete defensible implementation; literal illegal-combination mismatch disclosed |
| Illegal/ignored bins | Included | No final implementation initially | No legal boundary request excluded; unreachable acceptance tuples omitted, invalid state asserted; empty data ignored; narrow-width aliases merged | Complete |
| Two survivors | Required wording | Zero released survivors in historical and final pool; hidden unavailable | FINDINGS.md explicitly states zero and analyzes two hypothetical residual classes without pretending observations | Honest alternative complete; actual survivor analysis unavailable |
| Check the Machine | Required | Original AI log and prompt retained | New prompt, AI predictions before formal campaigns, measurements/discrepancies/fixes and evidence paths appended | Partial: STUDENT REVIEW REQUIRED for personal prediction/reflection |
| Team repository / everyone commits | Required | Original three commits intact; no configured local author identity | Branch final-integration preserved, working-tree diff and history recorded; no fake identity or push | Manual action required: authentic commits and team review |
| Contribution record / rotated review | Required | Git uploader identities and original Person 1 files supported | CONTRIBUTIONS.md separates original, uploaded, new AI-assisted integration; names and review not invented | Manual confirmation/review required |
| Recorded demo and link | Required | Original outline only | DEMO.md commands and 3-5 minute narration; DEMO_LINK.md explicit placeholder | Manual recording and URL required |
| Historical preservation | User requirement | Original ZIP, report, logs, Nov 6/14 commits | Hashes, ZIP member timestamps, original tree/status/history, recovery snapshot and timeline | Complete |
| Protected files/main unchanged | User requirement | Course sources and original main | Pre/post hashes and byte comparisons pass; no shared push | Complete |
| Clean submission | User requirement | No confirmed final submission | Project1_Final directory/ZIP; integrity manifest and fresh extraction smoke evidence | See evidence/package_validation.json for executed final check |
| Email | User requirement | No earlier communication invented | EMAIL_DRAFT.txt with verified facts and pending demo | Draft complete; not sent |
| Optional graduate bonus | Optional | No evidence of prior extension | Uniform occupancy comparison and feasibility assessment; probability/correlation experiment not executed | Partial optional work; no full bonus claim |

No numerical functional target is stated; 100% of justified reachable required bins is the chosen project criterion. The 90% threshold in the rubric applies to hidden mutation grading, not a claimed observed hidden result. Six-page PDF and package checks are recorded in evidence/FINAL_QC.md and package_validation.json. Manual requirements prevent claiming that every submission obligation is finished.
