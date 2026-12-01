"""Run in the existing course venv; every subprocess gets isolated evidence/builds."""
import argparse
import datetime
import json
import os
from pathlib import Path
import subprocess
import tempfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


def run(tag, seed=1, profile='closure', width=8, depth=8, sim='icarus', cycles=2000,
        require=False, testcase=None, dut=None):
    out = ROOT / 'evidence' / tag
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, ENABLE_TARGETED_CLOSURE=os.environ.get('ENABLE_TARGETED_CLOSURE','1'), SEED=str(seed), CRV_PROFILE=profile,
               MAX_CYCLES=str(cycles), SOAK='200', CRV_REQUIRE_CLOSURE=str(int(require)),
               RESULTS_DIR=str(out))
    cmd = ['make', '-C', str(ROOT / 'tb'), f'SIM={sim}', f'FIFO_WIDTH={width}',
           f'FIFO_DEPTH={depth}', f'SIM_BUILD={tempfile.mkdtemp(prefix="p1_build_")}',
           f'COCOTB_RESULTS_FILE=../evidence/{tag}/results.xml']
    if dut:
        cmd.append('DUT=' + str(dut))
    if testcase:
        cmd.append('TESTCASE=' + testcase)
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with (out / 'run.log').open('w') as log:
        proc = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=240)
    xml = out / 'results.xml'
    tests = list(ET.parse(xml).getroot().iter('testcase')) if xml.exists() else []
    bad = sum(any(x.tag in ('failure', 'error') for x in t) for t in tests)
    record = dict(tag=tag, command=cmd, cwd=str(ROOT),
                  environment={k: env[k] for k in ('SEED', 'CRV_PROFILE', 'MAX_CYCLES', 'SOAK', 'CRV_REQUIRE_CLOSURE', 'RESULTS_DIR', 'ENABLE_TARGETED_CLOSURE')},
                  started_utc=start, exit_code=proc.returncode, tests=len(tests), failures=bad,
                  passed=proc.returncode == 0 and bool(tests) and bad == 0)
    (out / 'command.json').write_text(json.dumps(record, indent=2))
    print(json.dumps(record), flush=True)
    return record


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('stage', choices=['explore', 'final'])
    args = p.parse_args()
    rows = []
    if args.stage == 'explore':
        rows.append(run('coverage_baseline', profile='baseline'))
        os.environ['ENABLE_TARGETED_CLOSURE'] = '0'
        rows.append(run('improved_random', profile='closure'))
    else:
        for seed in (1, 7, 42, 4701, 4705):
            rows.append(run(f'final_seed{seed}', seed=seed, require=True, cycles=5000))
        rows.append(run('repeat_seed1', seed=1, require=True, cycles=5000))
        for sim in ('icarus', 'verilator'):
            for w, d in ((8, 8), (1, 2), (16, 3), (9, 16)):
                rows.append(run(f'matrix_{sim}_{w}_{d}', width=w, depth=d, sim=sim,
                                seed=7, cycles=5000, require=True))
    (ROOT / 'evidence' / f'{args.stage}_campaign.json').write_text(json.dumps(rows, indent=2))
    raise SystemExit(0 if all(r['passed'] for r in rows) else 1)

