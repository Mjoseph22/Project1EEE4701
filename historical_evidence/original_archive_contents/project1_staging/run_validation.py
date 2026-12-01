"""Run from this directory using the course venv; preserve command evidence."""
import json
import os
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EVIDENCE = HERE / 'evidence'
EVIDENCE.mkdir(exist_ok=True)
SCRATCH = Path.home() / '.vvtemp' / 'project1'
env = dict(os.environ, PYTHONPATH=str(ROOT / 'code/lib'), PYTHONDONTWRITEBYTECODE='1')
records = []

def run(name, command, xml=None):
    if xml and xml.exists():
        xml.unlink()
    result = subprocess.run(command, cwd=HERE, env=env, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, text=True, timeout=120)
    (EVIDENCE / (name + '.log')).write_text(result.stdout)
    record = dict(name=name, command=command, returncode=result.returncode)
    if xml:
        cases = list(ET.parse(xml).iter('testcase')) if xml.exists() else []
        record.update(tests=len(cases), failures=sum(
            c.find('failure') is not None or c.find('error') is not None for c in cases))
        record['passed'] = result.returncode == 0 and bool(cases) and not record['failures']
    else:
        record['passed'] = result.returncode == 0
    records.append(record)
    (EVIDENCE / 'validation.json').write_text(json.dumps(records, indent=2))
    print(name, record, flush=True)

for sim in ('icarus', 'verilator'):
    for width, depth in ((8, 8), (1, 2), (16, 3), (9, 16)):
        name = f'{sim}-{width}-{depth}'
        xml = EVIDENCE / (name + '.xml')
        run(name, ['make', f'SIM={sim}', f'WIDTH={width}', f'DEPTH={depth}',
                   f'SIM_BUILD={SCRATCH / name}', f'COCOTB_RESULTS_FILE={xml}'], xml)
for bench in ('fifo', 'fifo_crv'):
    for repetition in range(2 if bench == 'fifo_crv' else 1):
        name = f'{bench}-{repetition}'
        xml = EVIDENCE / (name + '.xml')
        run(name, ['make', '-C', str(HERE.parent / bench), 'SIM=icarus',
                   f'SIM_BUILD={SCRATCH / name}', f'COCOTB_RESULTS_FILE={xml}'], xml)
run('mutation', ['python', '-m', 'craft_mutate.mutate', '--tb', str(HERE),
                 '--pool', str(HERE.parent / 'fifo/mutants_released.yaml'),
                 '--sim', 'icarus', '--json', str(EVIDENCE / 'mutation.json'), '--gate'])
raise SystemExit(0 if all(r['passed'] for r in records) else 1)
