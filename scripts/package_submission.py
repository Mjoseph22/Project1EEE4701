"""Create a clean package, validate extraction, and run the packaged six-test suite."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,tempfile,zipfile,datetime
import xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'Project1_Final'
ZIP=ROOT/'Project1_Final_Submission.zip'
if DEST.exists() or ZIP.exists():
    raise SystemExit('Refusing to overwrite an existing package; inspect it first.')
DEST.mkdir()
docs=['README.md','vplan.md','FINDINGS.md','REPORT.md','REPORT.pdf','ai_log.md',
      'CONTRIBUTIONS.md','PROJECT_TIMELINE.md','IMPLEMENTATION_INTEGRATION.md',
      'RUBRIC_AUDIT.md','VALIDATION.md','DEMO.md','DEMO_LINK.md','EMAIL_DRAFT.txt',
      'WORK_PROGRESS.md','OPTIONAL_EXTENSION.md']
folders=['tb','crv','coverage_model','coverage','scripts','evidence','historical_evidence','resources']
def include(p):
    return '__pycache__' not in p.parts and '.git' not in p.parts and not any(x.startswith('sim_build') for x in p.parts) and p.suffix not in ('.pyc','.o','.vvp','.vcd') and ':Zone.Identifier' not in p.name
for name in docs:shutil.copy2(ROOT/name,DEST/name)
for name in folders:
    for p in (ROOT/name).rglob('*'):
        if p.is_file() and include(p):
            dest=DEST/p.relative_to(ROOT);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)
def write_manifest():
    files=sorted(p for p in DEST.rglob('*') if p.is_file() and p.name!='PACKAGE_SHA256.txt')
    (DEST/'PACKAGE_SHA256.txt').write_text('\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(DEST).as_posix() for p in files)+'\n')
def archive():
    write_manifest()
    with zipfile.ZipFile(ZIP,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(DEST.rglob('*')):
            if p.is_file():z.write(p,Path('Project1_Final')/p.relative_to(DEST))
    with zipfile.ZipFile(ZIP) as z:assert z.testzip() is None
archive()
extract=Path(tempfile.mkdtemp(prefix='p1_submission_extract_'))
with zipfile.ZipFile(ZIP) as z:z.extractall(extract)
testroot=extract/'Project1_Final'
out=ROOT/'evidence/package_smoke';out.mkdir()
env=dict(os.environ,SEED='42',CRV_PROFILE='closure',MAX_CYCLES='5000',SOAK='200',
         CRV_REQUIRE_CLOSURE='1',ENABLE_TARGETED_CLOSURE='1',RESULTS_DIR=str(out))
cmd=['make','-C',str(testroot/'tb'),'SIM=icarus','CRAFT=/home/natalia/craft-vv-student',
     'SIM_BUILD='+tempfile.mkdtemp(prefix='p1_package_build_'),
     'COCOTB_RESULTS_FILE='+str(out/'results.xml')]
with (out/'run.log').open('w') as f:p=subprocess.run(cmd,env=env,stdout=f,stderr=subprocess.STDOUT,timeout=180)
tests=list(ET.parse(out/'results.xml').getroot().iter('testcase'))
bad=sum(any(c.tag in ('failure','error') for c in t) for t in tests)
assert p.returncode==0 and len(tests)==6 and bad==0
source_manifest=json.loads((ROOT/'evidence/FINAL_SOURCE_SHA256.json').read_text())
assert all(hashlib.sha256((testroot/n).read_bytes()).hexdigest()==h for n,h in source_manifest.items())
record={'verified_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),
        'command':cmd,'environment':{k:env[k] for k in ['SEED','CRV_PROFILE','MAX_CYCLES','SOAK','CRV_REQUIRE_CLOSURE','ENABLE_TARGETED_CLOSURE','RESULTS_DIR']},
        'exit_code':p.returncode,'tests':len(tests),'failures':bad,'extraction_path':str(testroot),
        'source_manifest_matches':True,'archive_crc_check':'PASS',
        'method':'Initial ZIP extracted and full six-test suite passed. Only evidence/docs updated afterwards; final packaged source bytes rechecked against tested extraction.'}
(ROOT/'evidence/package_validation.json').write_text(json.dumps(record,indent=2))
with (ROOT/'WORK_PROGRESS.md').open('a') as f:f.write('\nPackaging complete: fresh ZIP extraction passed all six tests at 8x8, seed 42; final source hashes match tested extraction. CRC and per-file SHA-256 verified. All technical phases complete within documented scope; manual review, demo, authentic commits/push, submission/email remain.\n')
with (ROOT/'VALIDATION.md').open('a') as f:f.write('\n## Fresh package smoke\nA fresh isolated extraction of the submission passed all six tests at 8x8 on Icarus, seed 42, with full closure enabled. Source bytes match the final manifest. Exact command, XML and logs: evidence/package_validation.json and evidence/package_smoke/. This extra run is excluded from the 84-test/42,629-cycle final campaign total.\n')
for name in ['WORK_PROGRESS.md','VALIDATION.md']:shutil.copy2(ROOT/name,DEST/name)
for p in [ROOT/'evidence/package_validation.json',*out.rglob('*')]:
    if p.is_file():
        target=DEST/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
archive()
with zipfile.ZipFile(ZIP) as z:
    for name,h in source_manifest.items():assert hashlib.sha256(z.read('Project1_Final/'+name)).hexdigest()==h
    assert not any(any(s in n for s in ['__pycache__','/.git/','/.venv/']) for n in z.namelist())
sha=hashlib.sha256(ZIP.read_bytes()).hexdigest()
(ROOT/'Project1_Final_Submission.zip.sha256').write_text(sha+'  Project1_Final_Submission.zip\n')
print(json.dumps({'zip':str(ZIP),'bytes':ZIP.stat().st_size,'sha256':sha,'smoke':record},indent=2))
