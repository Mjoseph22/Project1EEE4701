"""Official CLI campaign plus isolated evidence replays; never edits course files."""
import os,json,subprocess,tempfile,csv
from pathlib import Path
from run_campaign import run,ROOT
import yaml
from craft_mutate.mutate import apply_mutant
course=Path(os.environ.get('CRAFT','/home/natalia/craft-vv-student'))
out=ROOT/'evidence/mutation'; out.mkdir(parents=True,exist_ok=True)
env=dict(os.environ,SEED='1',CRV_PROFILE='closure',MAX_CYCLES='5000',SOAK='200',CRV_REQUIRE_CLOSURE='1',RESULTS_DIR=str(out/'official_baseline'))
cmd=['python','-m','craft_mutate.mutate','--tb',str(ROOT/'tb'),'--dut',str(course/'code/dut/fifo.sv'),'--pool',str(course/'code/tb/fifo/mutants_released.yaml'),'--sim','icarus','--timeout','180','--json',str(out/'released.json'),'--gate']
with (out/'released_mutation_results.log').open('w') as log:
 p=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=1200)
(out/'command.json').write_text(json.dumps({'command':cmd,'exit_code':p.returncode,'environment':{k:env[k] for k in ('SEED','CRV_PROFILE','MAX_CYCLES','SOAK','CRV_REQUIRE_CLOSURE','RESULTS_DIR')}},indent=2))
print('Official campaign exit',p.returncode,flush=True)
pool=yaml.safe_load((course/'code/tb/fifo/mutants_released.yaml').read_text())
src=(course/'code/dut/fifo.sv').read_text()
rows=[]
base=run('mutation/clean_baseline',require=True,cycles=5000)
(out/'clean_baseline.log').write_bytes((out/'clean_baseline/run.log').read_bytes())
for m in pool['mutants']:
 with tempfile.TemporaryDirectory(prefix='p1_mut_') as td:
  dut=Path(td)/'fifo.sv'; dut.write_text(apply_mutant(src,m))
  rec=run('mutation/'+m['id'],require=True,cycles=5000,dut=dut)
  log=(out/m['id']/'run.log').read_text()
  first=next((line.strip() for line in log.splitlines() if 'first divergence' in line),'')
  valid=rec['tests']>0 and rec['failures']>0
  rows.append({'id':m['id'],'found_by_assertion':valid,'tests':rec['tests'],'failures':rec['failures'],'exit_code':rec['exit_code'],'first_divergence':first})
(out/'replay_results.json').write_text(json.dumps(rows,indent=2))
with (out/'mutation_summary.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
assert p.returncode==0 and base['passed'] and all(x['found_by_assertion'] for x in rows)
