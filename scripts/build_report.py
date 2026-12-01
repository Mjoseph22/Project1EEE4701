
"""Document-only builder using bundled ReportLab/PDFium; simulation stays in WSL."""
from pathlib import Path
import json, math
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image
from reportlab.graphics.shapes import Drawing, String, Rect
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.legends import Legend
from reportlab.graphics import renderPDF
import pypdfium2 as pdfium
from pypdf import PdfReader
from PIL import Image as PILImage
from xml.sax.saxutils import escape

ROOT=Path(__file__).resolve().parents[1]
TMP=ROOT/'tmp/pdfs'; TMP.mkdir(parents=True,exist_ok=True)
COV=ROOT/'coverage'
base=json.loads((COV/'baseline_coverage.json').read_text())
imp=json.loads((COV/'improved_random_coverage.json').read_text())
fin=json.loads((COV/'final_coverage.json').read_text())
res=json.loads((ROOT/'evidence/FINAL_RESULTS.json').read_text())
modes=json.loads((COV/'aggregate_modes.json').read_text())
palette=[colors.HexColor('#6B7C93'),colors.HexColor('#197A96'),colors.HexColor('#D08627')]
def plot_save(d,name):
 p=TMP/(name+'.pdf');renderPDF.drawToFile(d,str(p))
 pdf=pdfium.PdfDocument(str(p));pdf[0].render(scale=2).to_pil().save(COV/(name+'.png'));pdf.close()
def legend(d,labels):
 for i,(label,color) in enumerate(zip(labels,palette)):
  x=65+i*150
  d.add(Rect(x,15,10,7,fillColor=color,strokeColor=None))
  d.add(String(x+15,15,label,fontName='Helvetica',fontSize=9,fillColor=colors.black))
d=Drawing(560,260);d.add(String(55,242,'Coverage convergence - seed 1, 8 x 8',fontSize=13,fontName='Helvetica-Bold'))
lp=LinePlot();lp.x=58;lp.y=80;lp.width=460;lp.height=140
lp.data=[[(x['cycle'],x['percent']) for x in v['coverage']['curve']] for v in [base,imp,fin]]
lp.xValueAxis.valueMin=0;lp.xValueAxis.valueMax=2400;lp.xValueAxis.valueStep=400
lp.yValueAxis.valueMin=0;lp.yValueAxis.valueMax=100;lp.yValueAxis.valueStep=20
lp.yValueAxis.visibleGrid=True;lp.yValueAxis.gridStrokeColor=colors.HexColor('#E0E5EB')
for i,c in enumerate(palette):lp.lines[i].strokeColor=c;lp.lines[i].strokeWidth=1.8
d.add(lp);legend(d,['Baseline','Improved random','Final with closure'])
d.add(String(175,43,'Monitored cycles (includes reset and closure)',fontSize=9));d.add(String(8,210,'%',fontSize=10))
plot_save(d,'convergence')
def bars(name,title,labels,series,legends):
 d=Drawing(560,260);d.add(String(55,242,title,fontSize=13,fontName='Helvetica-Bold'))
 b=VerticalBarChart();b.x=58;b.y=55;b.width=460;b.height=165;b.data=series
 b.categoryAxis.categoryNames=labels;b.valueAxis.valueMin=0
 b.valueAxis.valueMax=50;b.valueAxis.valueStep=10;b.valueAxis.visibleGrid=True
 b.valueAxis.gridStrokeColor=colors.HexColor('#E0E5EB')
 for i,c in enumerate(palette):b.bars[i].fillColor=c;b.bars[i].strokeColor=None
 d.add(b);legend(d,legends);d.add(String(8,210,'%',fontSize=10));plot_save(d,name)
bars('occupancy_histogram','Occupancy distribution - normal random draws',[str(i) for i in range(9)],
 [[100*n/x['stimulus']['cycles'] for n in x['stimulus']['occupancy']] for x in [base,imp]]+[[100/9]*9],['Baseline','Improved random','Uniform reference'])
ops=['idle','write','read','simul']
bars('operation_distribution','Requested operations - normal random draws',ops,
 [[100*x['stimulus']['ops'].get(o,0)/x['stimulus']['cycles'] for o in ops] for x in [base,imp,fin]],['Baseline','Improved random','Final random'])
imgs=[PILImage.open(COV/(n+'.png')).convert('RGB') for n in ['occupancy_histogram','operation_distribution']]
combined=PILImage.new('RGB',(imgs[0].width,imgs[0].height*2),'white')
for i,im in enumerate(imgs):combined.paste(im,(0,i*im.height))
combined.save(COV/'stimulus_distribution.png')

styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BodyP1',fontName='Helvetica',fontSize=9.5,leading=13,spaceAfter=7,textColor=colors.HexColor('#233247')))
styles.add(ParagraphStyle(name='TitleP1',fontName='Helvetica-Bold',fontSize=22,leading=25,spaceAfter=12,textColor=colors.HexColor('#123B57')))
styles.add(ParagraphStyle(name='SubP1',fontName='Helvetica-Bold',fontSize=11,leading=14,spaceBefore=7,spaceAfter=6,textColor=colors.HexColor('#197A96')))
styles.add(ParagraphStyle(name='CellP1',fontName='Helvetica',fontSize=8,leading=10))
story=[]; md=[]
def title(n,t):
 story.append(Paragraph(f'{n:02d} / {escape(t)}',styles['TitleP1']));md.append('# '+t+'\n')
def sub(t):story.append(Paragraph(escape(t),styles['SubP1']));md.append('## '+t+'\n')
def para(t):
 story.append(Paragraph(escape(t),styles['BodyP1']));md.append(t+'\n')
def table(rows,widths):
 data=[[Paragraph(escape(str(v)),styles['CellP1']) for v in row] for row in rows]
 t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
 t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E2EDF2')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F5F7FA')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),0.6,colors.HexColor('#197A96'))]))
 story.append(t);story.append(Spacer(1,7))
 md.append('\n'.join('| '+' | '.join(map(str,row))+' |' for row in [rows[0],['---']*len(rows[0]),*rows[1:]])+'\n')
def fig(name,height=180):
 story.append(Image(str(COV/(name+'.png')),width=504,height=height));md.append(f'![{name}](coverage/{name}.png)\n')
def page():story.append(PageBreak());md.append('\n---\n')

title(1,'Objectives and contract')
para('EEE 4701 - Project 1 | Final integration | November 30, 2026 EST')
para('Team source contributors: Natalia Arosemena (Person 1), Melvin Joseph / Mjoseph22, and CWONG25 (preferred full name pending confirmation). This report updates Natalia\'s original six-section November 10 draft with newly measured integrated results. The original archive, report and evidence remain preserved separately.')
sub('Verification objective')
para('Verify the provided synchronous FIFO against code/dut/specs/fifo.md using layered cocotb, pyvsc constrained-random stimulus, functional coverage and the released mutation harness. The final campaign passes 84/84 test executions across 14 runs, closes every required bin in the tested configurations and detects 8/8 released mutants. These results do not imply a hidden-pool score or proof of all possible behaviors.')
sub('Actual specification')
para('WIDTH and DEPTH default to 8. Reset is active-low and synchronous. Write acceptance is wr_en && !full; read acceptance is rd_en && !empty, both evaluated before the active edge. Writes at full are dropped; reads at empty are ignored. rd_data continuously exposes the FIFO head when nonempty, and is undefined when empty. Ordering is strictly FIFO; full and empty must equal count==DEPTH and count==0.')
table([['Feature','Trace to directed tests / checker','Priority'],['F1 / F8 reset','reset_values; reset_mid_traffic; reset crosses','High'],['F2 / F3 boundaries','overflow_underflow; queue acceptance','High'],['F4 simultaneous','simultaneous_boundaries; occupancy x operation','High'],['F5 flags / count','Every test; model and direct invariants','High'],['F6 / F7 order, data, wrap','wrap_all_offsets; pre/post valid head','High'],['F9 / ST1 parameters, trust','Matrix, seed repeat, reset priority and X guards','High / medium']],[95,340,69])
para('All five directed tests also run with test_crv; full feature-to-test and bin traceability is in vplan.md. Risks prioritized are incorrect boundary acceptance, silent data corruption, reset priority and pointer wrap at non-power-of-two depth.')
sub('Interface discrepancy and scope')
para('The assignment narrative mentions almost_full and optional FWFT, but neither feature exists in the supplied interface/specification. The suite verifies the actual always-FWFT contract without adding ports or editing the DUT. Depth one and untested large parameter values remain outside validated scope.')
page()

title(2,'Architecture and integration')
para('The original team checkout could not import crv. Its tests also referenced missing sequences and coverage modules. Integration reused working sources: Natalia\'s driver and passive monitor; the team FifoEnv/reference scoreboard and five directed tests; and the byte-identical CWONG25-uploaded pyvsc transaction class.')
table([['Layer','Data flow / responsibility'],['Sequencer + FifoTxn','Seeded mode, reset and constrained request/data generation'],['Driver -> DUT','Falling-edge request drive; owns clock/reset; no prediction'],['DUT pins -> monitor','Independent falling-edge ReadOnly pre-state and rising-edge ReadOnly post-state'],['Monitor -> scoreboard','Observed requests update unchanged FifoModel deque; compare count, flags and valid head'],['Checked observations -> coverage','Sample only after successful checks; export JSON/YAML, traces and convergence']],[128,376])
sub('Timing and checker correctness')
para('The monitor is armed before stimulus and never receives the driver\'s intended transaction. Pre-state is compared against the queue, including the head consumed by an accepted read. The unchanged course model predicts acceptance using pre-state flags; the post-state is checked after RTL updates. Unknown active inputs or valid outputs fail rather than becoming zero. Empty rd_data is not checked.')
para('The team scoreboard retains direct flag equations, a 16-transaction history and first-divergence messages. Integration adds seed context and count range checks. Cocotb identifies the failing test; messages record local cycle, observed transaction, expected/observed state and history.')
sub('Directed verification and parameters')
para('Retained tests cover initial reset, overflow/underflow, simultaneous requests at empty/middle/full, repeated wrap and occupied reset with enables active. The wrap test was corrected to reset then advance both pointers to each claimed starting offset. All four configurations passed on both Icarus and Verilator: 8x8, 1x2, 16x3 and 9x16.')
sub('Security and Trust')
para('Every Boolean reset/read/write combination is defined by this FIFO contract, so none is falsely labeled illegal. The suite exercises reset-write suppression and empty simultaneous pre-state gating, and asserts against undefined X controls/valid outputs and illegal occupancy. This is the closest defensible interpretation of the assignment\'s security requirement; stable half-cycle stimulus does not verify electrical races.')
para('Protected RTL, specification, golden model, official mutation harness/pool and legacy assignments were not changed. Original main remains adb6389. New integration is on the designated final-integration working branch; no push was made.')
page()

title(3,'Constrained-random evidence')
para('The reused FifoTxn uses 0..99 rolls, hard implication constraints and solve_order for enable and data bias. The baseline uses HW5 fill/drain probabilities around mid-occupancy. The improved sequencer mixes FILL, DRAIN, HOLD_FULL, HOLD_EMPTY, MIXED, BURST_WR, BURST_RD and IDLE, with burst lengths and 1% reset decisions. Explicit pyvsc RandState and separate seeded Python RNGs make replay deterministic.')
fig('occupancy_histogram',176)
para('The baseline spends 1,807/2,000 normal draws at occupancies 3 or 4 and never reaches 7 or 8. Improved random traffic visits all occupancies; its normal-draw histogram is [571,314,154,121,112,117,124,129,335]. The uniform bars are a reference distribution, not a target or independence assumption.')
rows=[['Mode','N, five seeds','P(write) want / measured','P(read) want / measured']]
for k in ['FILL','DRAIN','HOLD_FULL','HOLD_EMPTY','MIXED','IDLE']:
 v=modes[k];rows.append([k,v['cycles'],f"{v['wr_intended']} / {v['wr_measured']:.2f}%",f"{v['rd_intended']} / {v['rd_measured']:.2f}%"])
table(rows,[90,80,167,167])
para('Forced burst modes measured 100/0 and 0/100. Final seed 1 has 2,175 normal draws: 375 idle, 681 write-only, 766 read-only and 353 simultaneous; 25 random reset draws are reported separately. Requested-write data classes are zero 108, ones 122, alternating 72/79 and other 653. Coverage data bins count accepted writes instead, so denominators differ.')
para('A short-run discrepancy matters: seed 1 HOLD_FULL reads measured 48.23% versus intended 40%; the five-seed rate is 40.01%. Observed rates are reported, not assumed exact from comments. Full mode, burst, boundary and reset statistics remain in raw JSON.')
page()

title(4,'Coverage and convergence')
para('No numerical functional target appears in the supplied assignment. The chosen target is every justified reachable required bin, hit at least once per final configuration. cocotb-coverage defines 162 default 8x8 leaf bins: occupancy, requests, occupancy x requests, legal acceptance tuples, data x write condition, bursts, reset crosses, wrap proxies, lifecycle and security.')
fig('convergence',176)
table([['Campaign, seed 1','Random draws','Monitored cycles','Bins'],['Baseline HW5 profile','2,000','2,002','80/162 (49.38%)'],['Improved random','2,000','2,002','144/162 (88.89%)'],['Target missing reset tuples','2,000','2,101','162/162 (100%)'],['Final random soak','2,200','2,301','162/162 (100%)']],[190,88,110,116])
para('Baseline holes included full/near-full, boundary acceptance, long bursts, reset combinations and full traversal. Mode tuning closed every non-reset bin. The remaining measured holes were reset at occupancy 7 and 17 exact reset occupancy/request tuples. Targeted legal setup and reset requests consumed 99 cycles for seed 1; no synthetic coverage hits were inserted.')
para('Finite directed reset setup is justified because low-rate resets otherwise wait for rare joint states. The same driver, monitor and scoreboard check closure traffic. Five seeds needed 99,137,120,94 and 110 targeted cycles, then 200 random soak draws. All close the default model. The raw closed_at field counts random-loop cycles; the plot uses actual monitored cycles including setup/closure.')
sub('Bin validity and independent checks')
para('Legal full writes and empty reads remain required request bins. Impossible acceptance tuples are excluded from goals and fail checks; undefined empty data and ordinary operation sampling during reset are ignored. WIDTH=1 data aliases merge, yielding 69 bins at depth 2; 16x3 has 92 and 9x16 has 274. All close. Accepted-operation counts infer wrap externally; they are not private pointer coverage.')
para('An early stale-cross sampler bug was preserved and corrected before formal campaigns. Independent replay of recorded pin traces reproduces all occupancy, operation, acceptance and reset-cross counters. Complete closure is evidence for this finite model, not exhaustive temporal verification.')
page()

title(5,'Mutation quality and residual risks')
para('The unchanged official released harness ran the final integrated suite at 8x8, Icarus, seed 1. Clean baseline: six passing tests. Released result: 8/8 found, all classified test-failed. Separate isolated replays retain full logs and XML; every detection is an assertion failure, not a timeout, compilation failure or crash.')
table([['Mutant','First failing local cycle','Observed divergence'],['full_offbyone','11','full=1 at count 7; model full=0'],['empty_offbyone','1','empty=0 after reset; expected 1'],['ignore_full','13','count 9 vs 8; head corruption'],['ignore_empty','3','count 15 vs 0'],['count_wr_dec','4','count 15 vs 1'],['rd_data_wrptr','4','unresolved head vs 0xA5'],['mem_corrupt','4','head 0xA6 vs 0xA5'],['wrptr_wrap_early','12','head 0x17 vs 0x10']],[150,110,244])
para('Each cycle is relative to the first failing test, not a global suite counter. Mutation XML contains six testcases per replay with 3-6 failing assertions. The pinned make flow may exit zero on failed assertions, so detection and regression gates inspect XML. FINDINGS.md and evidence/mutation preserve exact commands and full histories.')
sub('No observed released survivors')
para('There are zero released survivors and the hidden pool is unavailable. Therefore two actual survivor analyses cannot be manufactured. Two realistic residual classes are discussed instead, explicitly as hypotheses:')
para('Long-trigger corruption: a rare data/occupancy sequence or very long wrap history may never activate in this finite campaign. The queue detects visible corruption once activated, but single-cycle coverage does not guarantee activation. Longer soaks, sequence coverage and formal properties are plausible extensions; no such extra detection result is claimed.')
para('Timing/transient faults: a glitch outside sampling windows or an electrical reset timing failure can escape stable synchronous stimulus. Legal phase variation, pin-stability properties and timing-aware analysis would address this risk. This suite is not an analog or metastability proof.')
sub('Historical and grading boundaries')
para('Natalia\'s preserved November 10 directed suite also recorded 8/8, but this report\'s score is from a separate final integrated campaign. The official grading weight is 35% for hidden mutation quality, with 90% hidden detection earning full credit. Released 100% cannot predict that score. No experimental mutant pool was substituted.')
page()

title(6,'Reproduction, history and conclusion')
table([['Evidence','Final measured result'],['Final regression','14 runs; 84/84 tests; 42,629 checked cycles'],['Directed / CRV','70/70 directed executions; 14/14 CRV executions'],['Parameter matrix','8/8 simulator/configuration runs pass'],['Distinct default seeds','1, 7, 42, 4701, 4705; seed 1 repeated'],['Functional coverage','100% per final model; no remaining required bins'],['Released mutation','8/8, assertion detections; clean baseline 6/6']],[160,344])
sub('Reproduce and inspect')
para('In Ubuntu, activate /home/natalia/craft-vv-student/.venv, then from the project root run python scripts/run_campaign.py final. Run the released harness through scripts/run_mutation.py with PYTHONPATH=/home/natalia/craft-vv-student/code/lib. scripts/analyze_results.py checks deterministic replay and reconstructs coverage counters. README.md gives exact isolated demo commands and course dependencies.')
para('Python 3.12 / cocotb 1.9.2, Icarus 12.0 and Verilator 5.032 were used; full dependency versions are recorded. Each run preserves command, seed, exit code, log, XML, coverage JSON/YAML and pin trace. Seed 1 matches all deterministic fields excluding wall_s; SHA-256 is 91b53fbc22fd1762caf4d8fdd31b0a691fce16115172085dcda0dcd9941e838f.')
sub('Historical integrity and contributions')
para('The original November 10 ZIP and report remain unchanged with member timestamps and SHA-256 manifest. Git records preserve Nov 6 legacy work and Nov 14 uploads at 85f6393, 82045fe and adb6389. ZIP dates and Git identities have documented provenance limitations; uploader identity does not prove every line\'s authorship. Integration delays and missing components are described from the handoff, without invented communications or submission claims.')
sub('Check the Machine and manual completion')
para('AI proposals predicted center-biased baseline holes, rare reset crosses and narrow-width data aliases. Measurements confirmed those risks; the early cross-order bug and wrap-test setup were corrected and rerun. ai_log.md preserves the original log, actual prompt, predictions, measured discrepancies and fixes. Natalia\'s own prediction/reflection is STUDENT REVIEW REQUIRED, not impersonated.')
para('The technical evidence supports the tested contract and finite model. Team attribution review, an actual demo recording/link, authentic Git commits and push approval, final submission and email sending remain manual. The hidden pool and unsupported interfaces remain unavailable. The optional graduate extension is assessed separately: uniform comparison is available, but probability/correlation experiments are not claimed complete.')
para('Primary evidence: vplan.md; VALIDATION.md; FINDINGS.md; coverage/coverage_report.md; evidence/FINAL_RESULTS.json; evidence/reproducibility.json; historical_evidence/ORIGINAL_GIT_HISTORY.txt. Original report structure was retained while replacing provisional claims with final measurements.')

def footer(canvas,doc):
 canvas.saveState();canvas.setStrokeColor(colors.HexColor('#D6E0E8'));canvas.line(48,42,552,42)
 canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#5C6C7C'))
 canvas.drawString(48,29,'EEE 4701 | Project 1 | Final integration - November 30, 2026')
 canvas.drawRightString(552,29,str(doc.page));canvas.restoreState()
doc=SimpleDocTemplate(str(ROOT/'REPORT.pdf'),pagesize=(600,780),rightMargin=48,leftMargin=48,topMargin=42,bottomMargin=55,title='EEE 4701 Project 1 - Final Integrated Verification',author='Project 1 team; integration by Natalia Arosemena with disclosed AI assistance')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
(ROOT/'REPORT.md').write_text('\n'.join(md),encoding='utf-8')
pdf=PdfReader(ROOT/'REPORT.pdf');assert len(pdf.pages)==6, len(pdf.pages)
preview=ROOT/'evidence/report-preview';preview.mkdir(exist_ok=True)
p=pdfium.PdfDocument(str(ROOT/'REPORT.pdf'));thumbs=[]
for i in range(len(p)):
 im=p[i].render(scale=1.6).to_pil();im.save(preview/f'page-{i+1}.png');im.thumbnail((400,520));thumbs.append(im.copy())
contact=PILImage.new('RGB',(1200,1040),'#dce3e9')
for i,im in enumerate(thumbs):contact.paste(im,((i%3)*400,(i//3)*520))
contact.save(preview/'contact.png');p.close()
# Visual review of the complete official assignment, separate from the report.
p=pdfium.PdfDocument(str(ROOT/'resources/Project 1 - Simulation Seam.pdf'))
ims=[]
for i in range(len(p)):
 im=p[i].render(scale=1.2).to_pil();im.thumbnail((510,730));ims.append(im.copy())
c=PILImage.new('RGB',(510*len(ims),730),'white')
for i,im in enumerate(ims):c.paste(im,(510*i,0))
c.save(TMP/'assignment-contact.png');p.close()
print('Created six-page REPORT.pdf, Markdown, measured plots and page previews')
