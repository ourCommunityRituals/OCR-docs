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
    (brain / 'product-registry.yaml').write_text('products:\n  - product_id: ose\n', encoding='utf-8')
    (brain / 'architectural-invariants.yaml').write_text(
        'invariants:\n' + ''.join(
            f"  - id: {i['id']}\n    status: {i.get('status', 'live')}\n"
            f"    applies_to: {i.get('applies', '[ose]')}\n    test_file: {i['test_file']}\n"
            + ("    sre: owner\n" if i.get('owner') else '') + i.get('extra', '')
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

with tempfile.TemporaryDirectory() as t:
    root = Path(t) / 'review'
    root.mkdir()
    brain, repo = build(root, [
        {'id': 1, 'test_file': 'central.py', 'applies': '[]', 'owner': True},
        {'id': 2, 'test_file': 'tests/x.invariant.spec.ts', 'owner': True},
        {'id': 3, 'test_file': 'elsewhere.invariant.spec.ts', 'owner': True,
         'extra': '    lives_in: [wkrp]\n'},
        {'id': 4, 'test_file': 'guard.py', 'owner': True,
         'extra': '    enforcement_kind: brain_script\n'},
    ], ['archive/x.invariant.spec.ts'], 'run: nothing')
    code, out = run(brain, repo, '--json', str(root / 'o.json'))
    rep = json.loads((root / 'o.json').read_text())
    ids = [r['id'] for r in rep['rows']]
    check('empty applies_to is not applicable', 1 not in ids, str(ids))
    check('a path suffix must match (archive/x does not satisfy tests/x)',
          rep['counts']['declared_no_test'] == 2, str(rep['counts']))
    check('externally owned enforcement is not a local gap',
          3 in ids and rep['external'] == 1, str(rep['counts']))
    check('a brain_script missing from the brain is a gap, not credited',
          [r for r in rep['rows'] if r['id'] == 4][0]['present'] is False)
    code, out = run(root / 'brain', root / 'no-such-repo')
    check('a mistyped --repo is an execution error (2)', code == 2, out)

with tempfile.TemporaryDirectory() as t:
    root = Path(t) / 'round2'
    root.mkdir()
    brain, repo = build(root, [
        {'id': 1, 'test_file': 'tests/x.invariant.spec.ts', 'owner': True},
    ], ['oldtests/x.invariant.spec.ts'], 'run: x.invariant.spec.ts')
    run(brain, repo, '--json', str(root / 'o.json'))
    rep = json.loads((root / 'o.json').read_text())
    check('oldtests/x does not satisfy tests/x (suffix needs a slash)',
          rep['counts']['declared_no_test'] == 1, str(rep['counts']))
    brain2, repo2 = build(root / 'b', [
        {'id': 1, 'test_file': 'tests/x.invariant.spec.ts', 'owner': True},
    ], ['tests/x.invariant.spec.ts', 'archive/x.invariant.spec.ts'], 'run: x.invariant.spec.ts') \
        if (root / 'b').mkdir() is None else (None, None)
    run(brain2, repo2, '--json', str(root / 'o2.json'))
    rep2 = json.loads((root / 'o2.json').read_text())
    check('a second spec with a declared name is still undeclared',
          rep2['counts']['spec_not_declared'] == 1, str(rep2['counts']))
    p = subprocess.run([sys.executable, str(SCRIPT), '--brain', str(brain), '--repo', str(repo),
                        '--product-id', 'wkrpp'], capture_output=True, text=True)
    check('an unknown product id is an execution error (2)', p.returncode == 2, p.stdout + p.stderr)

with tempfile.TemporaryDirectory() as t:
    root = Path(t) / 'round3'
    root.mkdir()
    brain, repo = build(root, [
        {'id': 1, 'test_file': 'tests/red-team/', 'owner': True, 'applies': '[ocr]'},
    ], ['pkg/tests/red-team/a.invariant.spec.ts'], 'run: tests/red-team/')
    (brain / 'product-registry.yaml').write_text(
        'products:\n  - product_id: ocr-docs\n', encoding='utf-8')
    p = subprocess.run([sys.executable, str(SCRIPT), '--brain', str(brain), '--repo', str(repo),
                        '--product-id', 'ocr-docs', '--json', str(root / 'o.json')],
                       capture_output=True, text=True)
    rep = json.loads((root / 'o.json').read_text())
    check('ocr-docs product id selects invariants that say ocr', rep['applicable'] == 1, str(rep))
    check('a directory declaration matches by suffix', rep['present'] == 1, str(rep['counts']))
    check('specs under a declared directory are not undeclared',
          rep['counts']['spec_not_declared'] == 0, str(rep['undeclared_specs']))

print('FAILED: ' + ', '.join(FAILS) if FAILS else 'all contracts hold')
sys.exit(1 if FAILS else 0)
