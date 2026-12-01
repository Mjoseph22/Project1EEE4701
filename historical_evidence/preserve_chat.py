from pathlib import Path
import json,hashlib
try:
 import zstandard as zstd
except ImportError:
 zstd=None
out=Path('Project1_Final/historical_evidence'); records=[]
for folder in ['2026/11/10','2026/11/30']:
 for p in (Path('C:/Users/Natalia/.codex/sessions')/folder).glob('*'):
  raw=p.read_bytes()
  if p.suffix=='.zst':
   if zstd is None: continue
   import io
   with zstd.ZstdDecompressor().stream_reader(io.BytesIO(raw)) as r: raw=r.read()
  text=raw.decode('utf-8',errors='replace')
  # Export only task-specific user prompts and execution messages containing
  # FIFO/project paths; do not bulk-copy unrelated chat or account data.
  lines=[]
  for line in text.splitlines():
   try: obj=json.loads(line)
   except ValueError: continue
   if obj.get('type') not in ['response_item','event_msg']: continue
   payload=obj.get('payload',{})
   if any(k in line for k in ['fifo_project1','project1_staging','Lets finish Project 1','Project1EEE4701']):
    lines.append(obj)
  if lines:
   name=p.name.split('.jsonl')[0]+'.selected.jsonl'
   (out/name).write_text('\n'.join(json.dumps(x,ensure_ascii=False) for x in lines),encoding='utf-8')
   records.append({'source':str(p),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'selection':name,'records':len(lines),'limitation':'Filtered relevant records only; current session snapshot is incomplete until task ends.'})
(out/'CHAT_HISTORY_PROVENANCE.json').write_text(json.dumps(records,indent=2))
print(records)
