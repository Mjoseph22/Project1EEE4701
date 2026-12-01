import json,hashlib,csv,re,ast
from pathlib import Path
from collections import Counter,deque
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'coverage';out.mkdir(exist_ok=True)
def load(tag):
 return json.loads(next((ROOT/'evidence'/tag).glob('crv_*.json')).read_text())
base=load('coverage_baseline'); improved=load('improved_random'); final=load('final_seed1')
for name,data in [('baseline',base),('improved_random',improved),('final',final)]:
 (out/(name+'_coverage.json')).write_text(json.dumps(data,indent=2))
a=load('final_seed1'); b=load('repeat_seed1')
a.pop('wall_s');b.pop('wall_s')
repeat={'equal_excluding_wall_s':a==b,'stimulus_sha256':a['stimulus_sha256'],'compared_fields':list(a)}
assert a==b, 'Identical seed replay changed deterministic results'
(ROOT/'evidence/reproducibility.json').write_text(json.dumps(repeat,indent=2))
# Independently reconstruct bins from recorded pin observations. No DUT-private state.
checks=[]
for folder in sorted((ROOT/'evidence').glob('final_seed*'))+sorted((ROOT/'evidence').glob('matrix_*'))+[ROOT/'evidence/repeat_seed1']:
 d=json.loads(next(folder.glob('crv_*.json')).read_text())
 trace=json.loads(next(folder.glob('trace_*.json')).read_text())
 depth=d['depth']; width=d['width']; n=0; occ=Counter(); cross=Counter(); accept=Counter(); resets=Counter()
 for rst,w,rd,data in trace:
  assert w in (0,1) and rd in (0,1) and rst in (0,1) and 0<=data<2**width
  op=('idle','read','write','simul')[2*w+rd]
  if rst:
   resets[str((n,op))]+=1;n=0
  else:
   dw=int(w and n<depth); dr=int(rd and n>0)
   occ[str(n)]+=1;cross[str((n,op))]+=1;accept[str((n,op,dw,dr))]+=1
   n+=dw-dr
  assert 0<=n<=depth
 bins=d['coverage']['bins']
 for name,counts in [('fifo.occ',occ),('fifo.occ_op',cross),('fifo.acceptance',accept),('fifo.reset_cross',resets)]:
  assert bins[name]=={k:counts[k] for k in bins[name]}, (folder,name)
 assert hashlib.sha256(json.dumps(trace).encode()).hexdigest()==d['stimulus_sha256']
 checks.append({'run':folder.name,'trace_cycles':len(trace),'independent_bin_check':'PASS'})
(ROOT/'evidence/coverage_selfcheck.json').write_text(json.dumps(checks,indent=2))
with (out/'convergence.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['campaign','cycle','hit','total','percent'])
 for name,d in [('baseline',base),('improved_random',improved),('final',final)]:
  for row in d['coverage']['curve']:w.writerow([name,row['cycle'],row['hit'],row['total'],row['percent']])
campaign=json.loads((ROOT/'evidence/final_campaign.json').read_text())
summary=[]
for row in campaign:
 d=load(row['tag']);log=(ROOT/'evidence'/row['tag']/'run.log').read_text()
 directed=sum(int(x) for x in re.findall(r'DIRECTED_CHECKS test=\w+ cycles=(\d+)',log))
 summary.append({'run':row['tag'],'passed':row['passed'],'tests':row['tests'],'directed_checks':directed,'crv_checks':d['checks'],'coverage':d['coverage']['percent'],'bins':d['coverage']['total'],'random_cycles':d['cycles'],'closure_cycles':(d['closure'] or {}).get('cycles',0),'seed':d['seed']})
result={'runs':summary,'total_tests':sum(x['tests'] for x in summary),'total_checked_cycles':sum(x['directed_checks']+x['crv_checks'] for x in summary),'baseline':base['coverage']['percent'],'improved':improved['coverage']['percent'],'final':final['coverage']['percent'],'reproducible':repeat['equal_excluding_wall_s']}
(ROOT/'evidence/FINAL_RESULTS.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result,indent=2))
