"""Build the editable Markdown report with ReportLab; requires reportlab/pypdf.

Run after validation evidence has been copied beside this source.
"""
from pathlib import Path
import json
import re
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle
from reportlab.graphics.shapes import Drawing, Rect, String, Line
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
evidence = ROOT / 'evidence'
records = json.loads((evidence / 'validation.json').read_text())
mutation = json.loads((evidence / 'mutation.json').read_text())
hw5 = [json.loads(re.search(r'HW5_COVERAGE (\{.*\})',
       (evidence / f'fifo_crv-{i}.log').read_text()).group(1)) for i in range(2)]
assert hw5[0] == hw5[1], 'HW5 repetitions diverged'
assert all(r['passed'] for r in records), 'Report requires reviewed passing runs'
stats = hw5[0]
matrix = []
for r in records[:8]:
    line = re.search(r'P1_RESULT (.*)', (evidence / (r['name'] + '.log')).read_text()).group(1)
    matrix.append(f"{r['name']}: PASS; {line}.")

pages = [
('01 / Objectives and contract', [
('Project 1: synchronous FIFO verification',
 'UCF EEE 4701 Verification & Validation. Person 1 contribution and shared team report. Evidence date: November 10, 2026. DRAFT - pending team implementation, assignment packet review and final demonstration.'),
('Source of truth',
 'The written contract is code/dut/specs/fifo.md, Behavior 1-6. The FIFO has WIDTH and DEPTH parameters, defaulting to 8 bits and 8 entries. It is synchronous and always first-word fall-through: rd_data presents the oldest unread word whenever empty is false. Reset is active-low and synchronous.'),
('Acceptance and boundary semantics',
 'At each rising edge, a write is accepted only when wr_en is asserted and the pre-edge FIFO is not full. A read is accepted only when rd_en is asserted and the pre-edge FIFO is not empty. Both requests are legal at every occupancy. At empty, simultaneous requests accept only the write; at full, they accept only the read. At interior occupancy, both occur without changing count. Rejected requests must not corrupt queued data.'),
('Verification objectives',
 'The plan traces reset, flags, acceptance, rejection, simultaneous requests, ordering, data integrity, occupancy, wrapping, parameters and FWFT visibility to R01-R16 in vplan.md. Every valid head is compared against the unchanged course queue model. Functional coverage and mutation sensitivity complement checking; neither establishes correctness by itself.'),
('Scope limitations',
 'No Project 1 starter or rubric was found in the supplied course packet, and that packet has no Git metadata. Almost-full status and an optional FWFT mode are absent from the available specification and interface. Their behavior, required parameter range and mandatory configuration matrix remain unresolved. Proposed exploratory configurations are not represented as course requirements.')]),
('02 / Architecture and Person 1 implementation', [
('Layered interface',
 'Directed transactions -> FifoDriver -> DUT pins -> FifoMonitor -> integration model adapter. Future extensions connect the Person 3 pyvsc generator to the same driver and Person 2 scoreboard/coverage callbacks to the same monitor. Neither reusable component computes expected outputs.'),
('Driver timing and API',
 'FifoTransaction carries wr_en, rd_en, wr_data and reset. A single producer calls cycle(transaction), or supplies keyword fields. Inputs are driven at a falling edge and held through the next rising edge; the call returns after ReadOnly. The physical data port determines valid data range. Out-of-range data and nonbinary controls raise ValueError. reset(cycles) asserts synchronous reset for the requested number of cycles. Explicit idle calls clear previously held requests.'),
('Passive observations',
 'FifoObservation contains a cycle number, reset/request/data pins, and immutable before/after states. The monitor captures inputs and pre-state at falling-edge ReadOnly, then post-state at rising-edge ReadOnly. Raw rd_data may be unresolved or stale when empty; head is meaningful only when empty=0. The popped value is before.head. This interface requires stable inputs during the half-cycle before the active edge.'),
('Integration and reuse',
 'The implementation reuses HW4 falling-edge scheduling and course-model checking while removing the original driver dependency on the monitor and scoreboard. The test adapter compares pre-state with its prior model, applies observed requests or reset, then compares settled post-state. A continuous monitor is checked for exactly one sequential observation per driven cycle. Startup, held reset, occupied reset, recovery, overflow, underflow, replacement, repeated wrapping and four configurations are exercised.'),
('Ownership boundary',
 'The integration adapter demonstrates the interface; it is not a replacement for Person 2 production scoreboard/coverage work. HANDOFF.md defines callback constraints, unknown handling, data validity, configuration settings and transaction adaptation for both teammates.')]),
('03 / Constrained-random evidence and integration', [
('Existing HW5 implementation',
 'The existing code/tb/fifo_crv/test_fifo.py uses a pyvsc transaction with binary request fields, 8-bit data and occupancy-dependent distribution weights. All four request pairs retain positive weights. This preserves legal full writes and empty reads as rejection tests. Its scoreboard uses the course model at WIDTH=8, DEPTH=8.'),
('Current reruns',
 f'Two fresh Icarus executions each passed {stats["checked_cycles"]} checked cycles, including {stats["random_cycles"]} random cycles with seed {stats["seed"]}. Both produced identical complete statistics and stimulus SHA-256: {stats["stimulus_sha256"]}.'),
('Measured stimulus',
 f'Each run accepted {stats["accepted_writes"]} writes and {stats["accepted_reads"]} reads; there were {stats["simultaneous"]} simultaneous requests, {stats["write_while_full"]} write-while-full requests and {stats["read_while_empty"]} read-while-empty requests. Post-edge empty was sampled {stats["empty"]} times and full {stats["full"]} times. All 36 pre-occupancy/request bins were nonzero. These are HW5 results only.'),
('Pending Person 3 work',
 'Adapt generated Python integer fields into FifoTransaction, use the project monitor/checker context for occupancy feedback, and extend generation across the agreed configuration and seed matrix. Preserve raw seed, configuration, versions, cycle count and transaction digest with every run. Define burst and reset sequences without excluding rejected requests. Drain residual contents so data inserted near the end is observed.'),
('Reproducibility limits',
 'Matching two executions establishes repeatability in this installed environment, not portability across arbitrary solver/library versions. The Project 1 constrained-random generator is not integrated, and the historic HW5 module remains unchanged. No team seed campaign or Project 1 convergence claim is made.')]),
('04 / Functional coverage proposal and gaps', [
('Proposed model',
 'vplan.md defines per-configuration pre-occupancy bins 0..DEPTH, four request pairs, accepted pairs, legal occupancy transitions, flags, accepted burst lengths, reset context, data patterns and externally inferred pointer wraps. Coverage must use the same checked monitor observation as the scoreboard. Reset samples are handled separately from ordinary acceptance samples.'),
('Meaningful crosses',
 'Occupancy x request pair contains 4*(DEPTH+1) reachable bins and exposes missing boundary requests. Reset occupancy x requests targets reset precedence. Configuration x boundary scenario exposes default-only testing. Accepted-pair x occupancy excludes impossible acceptance outcomes at empty/full. Full and empty are deterministic functions of count and should not produce an independent cross full of impossible combinations.'),
('Illegal versus ignored',
 'Full writes and empty reads are legal requests with rejected outcomes. Unknown or contradictory post-reset state is a checker failure, not a bin to hide. Data while empty is unspecified and excluded from head comparison. Parameter-dependent burst/data bins must be merged or omitted with a documented reason, particularly at narrow widths or shallow depths.'),
('Measured evidence versus closure',
 'The HW5 reruns hit all 36 occupancy/request combinations at 8x8. This does not establish the proposed Project 1 coverage model. The existing fifo_cov testbench is an unfinished starter with occupancy/cross/checker TODOs. No measured Project 1 percentage, merged coverage database or convergence curve is available.'),
('Pending Person 2 closure argument',
 'Implement and review reachable bins; retain hit counts and first-hit cycles per seed and configuration. Report cumulative unique bins against simulated cycles, identify plateaus, explain missing bins and add targeted stimulus. Proposed closure is 100% of agreed reachable mandatory bins, with justified exclusions and reviewed configuration scope. No closure or final sign-off is claimed here.')]),
('05 / Validation and mutation results', [
('Directed simulator matrix', '\n'.join(matrix)),
('Historical regression',
 'The unchanged HW4 test passed 731 checked cycles, including 600 random cycles with seed 0xF1F04, 364 accepted writes and 361 accepted reads. The unchanged HW5 test passed twice as detailed on page 3. Each run has raw log and XML evidence; validation.json records exact argv, exit codes and parsed test counts.'),
('Released mutations',
 f'The course mutation harness passed its clean baseline and found {mutation["found"]}/{mutation["total"]} released FIFO mutants using the new directed suite at 8x8 under Icarus. Every finding was classified test-failed, not build/crash. Faults cover full/empty off-by-one, ignored full/empty gates, wrong count direction, wrong head pointer, corrupted memory data and early write-pointer wrap. No released survivors remain. Hidden mutations were not available or evaluated.'),
('Observed infrastructure issue and correction',
 'The initial Verilator matrix could not compile because version 5.032 treated the course RTL count-versus-integer width warning as fatal. The new Makefile now passes -Wno-fatal, keeping diagnostics visible while allowing simulation. No DUT, golden model or assertion was modified. Initial logs are retained under evidence/initial; all corrected matrix entries passed.'),
('Limits',
 'Directed fault sensitivity is strong evidence for these scenarios, not proof of broad random coverage, hidden-pool success or complete parameter support. Depth 1 and optional features remain unresolved. FINDINGS.md records the current released-pool result for Person 3 review.')]),
('06 / Reproduction, responsibilities and conclusion', [
('Environment',
 'WSL Ubuntu; course Python virtual environment; Cocotb 1.9.2; Icarus 12.0; Verilator 5.032. Dependency pins are in code/requirements.txt. The course packet is /home/natalia/craft-vv-student and the new contribution is code/tb/fifo_project1. Simulator scratch is under ~/.vvtemp/project1.'),
('Reproduce the measured runs',
 'cd /home/natalia/craft-vv-student\nsource .venv/bin/activate\ncd code/tb/fifo_project1\npython run_validation.py\nThe script runs eight configuration/simulator combinations, HW4 once, HW5 twice and the existing released mutation harness. Individual command arguments and XML counts are retained in evidence/validation.json. Report regeneration: python build_report.py in an environment with reportlab and pypdf.'),
('Contributions and review',
 'Person 1 prepared the plan, reusable driver/monitor, directed integration tests, reproducibility runner, interface handoff and draft shared documents with AI assistance. Person 2 owns production scoreboard, coverage and convergence; Person 3 owns pyvsc integration, seed campaign and final mutation analysis. Actual names, Git commits and teammate completion require confirmation. No remote push or demo recording was performed.'),
('Check the Machine',
 'Before testing, the AI log recorded predictions about pre-state gating, sampling races, non-power-of-two wrapping and impossible coverage crosses. Measurements confirmed directed boundary behavior and cross-simulator observation counts. The unanticipated Verilator warning failure was corrected in build settings and revalidated. The complete prompt, logs, results and integrity checks provide the audit trail.'),
('Submission status and next steps',
 'INCOMPLETE TEAM SUBMISSION. The Person 1 components are implemented and validated against the available contract. Final sign-off needs the starter/rubric, agreed parameter scope, production teammate integration, measured coverage convergence, multi-seed project results, review of the mutation analysis, final report approval, real collaboration history and a working demo link. The report intentionally remains a draft until these evidence gaps are closed.')])
]
md = '# REPORT - DRAFT\n\n' + '\n\n---PAGE---\n\n'.join(
    '# ' + title + '\n\n' + '\n\n'.join('## ' + h + '\n\n' + t for h,t in sections)
    for title, sections in pages)
(ROOT / 'REPORT.md').write_text(md, encoding='utf-8')
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyCustom', fontName='Helvetica', fontSize=10,
                         leading=14, spaceAfter=12))
styles.add(ParagraphStyle(name='SectionCustom', fontName='Helvetica-Bold', fontSize=12,
                         leading=15, textColor=colors.HexColor('#17506a'), spaceBefore=9, spaceAfter=6))
story = []
for index, (title, sections) in enumerate(pages):
    if index:
        story.append(PageBreak())
    story.append(Paragraph(escape(title), styles['Title']))
    story.append(Spacer(1, 9))
    for heading, body in sections:
        story.append(Paragraph(escape(heading), styles['SectionCustom']))
        if heading == 'Directed simulator matrix':
            rows = [['Simulator', 'WIDTH', 'DEPTH', 'Cycles', 'Writes', 'Reads', 'Result']]
            for r in records[:8]:
                fields = dict(re.findall(r'(\w+)=(\d+)', re.search(r'P1_RESULT (.*)',
                    (evidence / (r['name'] + '.log')).read_text()).group(1)))
                rows.append([r['name'].split('-')[0]] + [fields[k] for k in
                    ('width', 'depth', 'cycles', 'writes', 'reads')] + ['PASS'])
            table = Table(rows, colWidths=[90, 64, 64, 72, 72, 72, 72])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#17506a')),
                ('TEXTCOLOR', (0,0), (-1,0), colors.white),
                ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
                ('FONTSIZE', (0,0), (-1,-1), 9),
                ('BOTTOMPADDING', (0,0), (-1,-1), 6),
                ('TOPPADDING', (0,0), (-1,-1), 6),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.HexColor('#edf4f6'), colors.white])]))
            story.append(table)
        else:
            story.append(Paragraph(escape(body).replace('\n', '<br/>'), styles['BodyCustom']))
        if heading == 'Layered interface':
            diagram = Drawing(516, 55)
            for i, label in enumerate(['Stimulus', 'Driver', 'DUT', 'Monitor', 'Checker']):
                x = i * 104
                diagram.add(Rect(x, 12, 92, 30, fillColor=colors.HexColor('#edf4f6'),
                                 strokeColor=colors.HexColor('#17506a')))
                diagram.add(String(x + 46, 23, label, textAnchor='middle', fontSize=10))
                if i < 4:
                    diagram.add(Line(x + 92, 27, x + 104, 27))
            story.append(diagram)

def footer(canvas, doc):
    canvas.setStrokeColor(colors.HexColor('#17506a'))
    canvas.line(48, 43, 564, 43)
    canvas.setFont('Helvetica', 8)
    canvas.drawString(48, 29, 'EEE 4701 | Project 1 | DRAFT - team evidence pending')
    canvas.drawRightString(564, 29, f'{doc.page} / 6')

SimpleDocTemplate(str(ROOT / 'REPORT.pdf'), pagesize=(612, 792),
                  rightMargin=48, leftMargin=48, topMargin=40, bottomMargin=55,
                  title='Project 1 FIFO Verification - Draft').build(
                      story, onFirstPage=footer, onLaterPages=footer)
reader = PdfReader(ROOT / 'REPORT.pdf')
assert len(reader.pages) == 6, f'Unexpected pagination: {len(reader.pages)}'
print('REPORT.pdf: 6 pages')
