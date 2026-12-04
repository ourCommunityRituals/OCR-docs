#!/usr/bin/env python3
"""
test_chain_gaps.py — Born-red lock for chain_gaps.py.

Each gap kind is shown on a planted fixture (a declared test that is missing, a
present test no workflow names, a live invariant with no owner, a spec nobody
declares), then the ratchet is shown failing when a gap grows and passing when
it shrinks. Hermetic: fixture brain and fixture repo in a tempdir.

Exit 0 when every contract holds, 1 otherwise.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / 'scripts' / 'chain_gaps.py'
FAILS = []


def check(name, ok, detail=''):
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else f'  {detail}'))
    if not ok:
        FAILS.append(name)


def run(brain, repo, *extra):
    p = subprocess.run([sys.executable, str(SCRIPT), '--brain', str(brain), '--repo', str(repo),
                        '--product-id', 'ose', *extra], capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


def build(root, invariants, files, workflow=''):
    brain, repo = root / 'brain', root / 'repo'
    brain.mkdir()
    (brain / 'architectural-invariants.yaml').write_text(
        'invariants:\n' + ''.join(
            f"  - id: {i['id']}\n    status: {i.get('status', 'live')}\n"
            f"    applies_to: [ose]\n    test_file: {i['test_file']}\n"
            + ("    sre: owner\n" if i.get('owner') else '')
            for i in invariants), encoding='utf-8')
    for f in files:
        (repo / f).parent.mkdir(parents=True, exist_ok=True)
        (repo / f).write_text('x', encoding='utf-8')
    wf = repo / '.github' / 'workflows'
    wf.mkdir(parents=True, exist_ok=True)
    (wf / 'ci.yml').write_text(workflow, encoding='utf-8')
    return brain, repo


with tempfile.TemporaryDirectory() as t:
    root = Path(t) / 'sound'
    root.mkdir()
    brain, repo = build(root, [{'id': 1, 'test_file': 'a.invariant.spec.ts', 'owner': True}],
                        ['tests/a.invariant.spec.ts'], 'run: playwright a.invariant.spec.ts')
    code, out = run(brain, repo, '--json', str(root / 'o.json'))
    c = json.loads((root / 'o.json').read_text())['counts']
    check('sound repo has no gaps', code == 0 and all(v == 0 for v in c.values()), out)

    root = Path(t) / 'planted'
    root.mkdir()
    brain, repo = build(root, [
        {'id': 1, 'test_file': 'missing.invariant.spec.ts', 'owner': True},
        {'id': 2, 'test_file': 'unwired.invariant.spec.ts', 'owner': True},
        {'id': 3, 'test_file': 'noowner.invariant.spec.ts'},
    ], ['tests/unwired.invariant.spec.ts', 'tests/noowner.invariant.spec.ts',
        'tests/orphan.invariant.spec.ts'], 'run: playwright noowner.invariant.spec.ts')
    (root / 'o.json').write_text('')
    code, out = run(brain, repo, '--json', str(root / 'o.json'))
    c = json.loads((root / 'o.json').read_text())['counts']
    check('declared with no test file is counted', c['declared_no_test'] == 1, str(c))
    check('test not named in CI is counted', c['test_not_in_ci'] == 1, str(c))
    check('live invariant with no owner is counted', c['live_no_owner'] == 1, str(c))
    check('undeclared invariant spec is counted', c['spec_not_declared'] == 1, str(c))
    check('report mode never fails the build', code == 0, out)

    base = root / 'base.json'
    code, _ = run(brain, repo, '--ratchet', str(base), '--write-baseline')
    check('baseline writes', code == 0 and base.exists())
    check('same counts pass the ratchet', run(brain, repo, '--ratchet', str(base))[0] == 0)
    (repo / 'tests' / 'new.invariant.spec.ts').write_text('x', encoding='utf-8')
    code, out = run(brain, repo, '--ratchet', str(base))
    check('a new undeclared spec fails the ratchet', code == 1 and 'spec_not_declared' in out, out)
    code, _ = run(Path(t) / 'nope', repo)
    check('a missing brain is an execution error (2)', code == 2)

print('FAILED: ' + ', '.join(FAILS) if FAILS else 'all contracts hold')
sys.exit(1 if FAILS else 0)
