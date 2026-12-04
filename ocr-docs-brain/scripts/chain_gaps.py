#!/usr/bin/env python3
"""
chain_gaps.py
=============
One question, asked the same way of every product repo: for each invariant the
brain says applies to this product, how far along the chain does it get?

    declared (brain) -> test file present -> run by a workflow
                     -> declares a runtime/monitor owner (sre field)

and the other direction: which invariant specs exist in the repo that no
brain entry names (a test nobody declared).

This is the join that was missing. check_brain_contract.py proves the first
two links. This proves the third, and counts the holes, for any repo, with no
product knowledge in the script: the brain file says what applies, the repo's
own files say what exists and what CI names.

Read-only. It never writes to the brain or to a spoke. A gap is a finding for
a person (the same doctrine as Invariant #23: a gap renders as a gap).

"Run by a workflow" is a static check: the test file's name appears in a
workflow file under .github/workflows. It does not prove the run passed on a
SHA. That is the next link (results), not this one, and the report says so.

Modes
  report   (default)  print the table, write JSON, exit 0.
  --ratchet BASELINE  exit 1 if any gap count is HIGHER than the baseline
                      file records (gaps may only shrink). --write-baseline
                      writes the current counts to that file.

Exit codes: 0 ok, 1 ratchet failed, 2 execution error.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import yaml

TEST_GLOBS = ('*.spec.ts', '*.test.ts', '*.spec.js', '*.test.js', '*.test.py', 'test_*.py')
SKIP_DIRS = {'node_modules', '.git', 'dist', 'build', '.wrangler', 'coverage'}
# The brain's applies_to uses 'ocr' for the governance repo; the registry id is 'ocr-docs'.
PRODUCT_ALIASES = {'ocr-docs': {'ocr-docs', 'ocr'}}
GAP_KEYS = ('declared_no_test', 'test_not_in_ci', 'live_no_owner', 'spec_not_declared')


def find_files(repo: Path):
    out = []
    for p in repo.rglob('*'):
        if p.is_file() and not (set(p.relative_to(repo).parts) & SKIP_DIRS):
            out.append(p)
    return out


def workflow_text(repo: Path) -> str:
    wf = repo / '.github' / 'workflows'
    if not wf.is_dir():
        return ''
    return '\n'.join(p.read_text(encoding='utf-8', errors='replace')
                     for p in sorted(wf.iterdir()) if p.suffix in ('.yml', '.yaml'))


def analyse(brain: Path, repo: Path, product: str) -> dict:
    data = yaml.safe_load((brain / 'architectural-invariants.yaml').read_text(encoding='utf-8'))
    invariants = data.get('invariants') or []
    files = find_files(repo)
    by_name = {}
    for p in files:
        by_name.setdefault(p.name, []).append(p)
    ci = workflow_text(repo)
    all_rel = [p.relative_to(repo).as_posix() for p in files]
    dirs_in_repo = {'/'.join(r.split('/')[:i]) for r in all_rel
                    for i in range(1, len(r.split('/')))}

    def locate(token: str):
        """Repo files matching a declared path: the whole declared suffix must match,
        so tests/x.spec.ts is not satisfied by archive/x.spec.ts. A bare file name
        (no directory) matches anywhere."""
        want = Path(token).as_posix()
        cands = by_name.get(Path(token).name, [])
        if '/' not in want:
            return cands
        return [c for c in cands
                if c.relative_to(repo).as_posix() == want
                or c.relative_to(repo).as_posix().endswith('/' + want)]

    rows, declared_names, matched_paths = [], set(), set()
    for inv in invariants:
        if inv.get('status') == 'retired':
            continue
        # An empty applies_to is not a wildcard (#13 uses [] for central enforcement).
        if not (set(inv.get('applies_to') or []) & PRODUCT_ALIASES.get(product, {product})):
            continue
        tf = inv.get('test_file')
        row = {'id': inv.get('id'), 'status': inv.get('status'), 'test_file': tf,
               'kind': 'local', 'present': False, 'in_ci': False,
               'owner': bool(inv.get('sre') or inv.get('enforcement_kind'))}
        if tf:
            # The field sometimes carries a note after the path; the path is the first token.
            token = str(tf).split()[0]
            row['test_file'] = token
            declared_names.add(Path(token).name)
            if inv.get('enforcement_kind') == 'brain_script':
                # The guard lives in the brain; the spoke must invoke it (Invariant #22).
                row['kind'] = 'brain_script'
                row['present'] = (brain / 'scripts' / Path(token).name).is_file()
                row['in_ci'] = row['present'] and Path(token).name in ci
            elif inv.get('lives_in') is not None and product not in (
                    inv['lives_in'] if isinstance(inv['lives_in'], list) else [inv['lives_in']]):
                # Intentionally external: the owner repo's CI validates it (lives_in axis).
                row['kind'] = 'external'
            elif token.endswith('/'):
                # A directory matches by whole-path suffix; its spec files count as declared.
                want = token.rstrip('/')
                dirs = [d for d in dirs_in_repo
                        if d == want or d.endswith('/' + want)]
                row['present'] = bool(dirs)
                row['in_ci'] = row['present'] and token in ci
                for d in dirs:
                    matched_paths.update(f for f in all_rel if f.startswith(d + '/'))
            else:
                hits = locate(token)
                matched_paths.update(h.relative_to(repo).as_posix() for h in hits)
                row['present'] = bool(hits)
                row['in_ci'] = row['present'] and Path(token).name in ci
        rows.append(row)

    # Compare individual spec paths, so a second file with a declared name still counts.
    spec_files = {p.relative_to(repo).as_posix() for p in files
                  if '.invariant.' in p.name and p.suffix in ('.ts', '.js')}
    undeclared = sorted(spec_files - matched_paths)

    counts = {
        'declared_no_test': sum(1 for r in rows if r['test_file'] and r['kind'] != 'external'
                                and not r['present']),
        'test_not_in_ci': sum(1 for r in rows if r['present'] and r['kind'] != 'external'
                              and not r['in_ci']),
        'live_no_owner': sum(1 for r in rows if r['status'] == 'live' and not r['owner']),
        'spec_not_declared': len(undeclared),
    }
    return {
        'product': product,
        'applicable': len(rows),
        'external': sum(1 for r in rows if r['kind'] == 'external'),
        'present': sum(1 for r in rows if r['present']),
        'in_ci': sum(1 for r in rows if r['in_ci']),
        'counts': counts,
        'rows': rows,
        'undeclared_specs': undeclared,
        'not_checked': 'whether the run passed on a SHA, and whether a monitor watches it',
    }


def render(rep: dict) -> str:
    c = rep['counts']
    lines = [
        f"Invariant chain, product {rep['product']}: {rep['applicable']} apply; "
        f"{rep['present']} have their test file; {rep['in_ci']} are named in a workflow; "
        f"{rep['external']} are enforced in another repo (not counted as gaps).",
        f"Gaps: declared but no test file {c['declared_no_test']}; test file not named in CI "
        f"{c['test_not_in_ci']}; live with no owner field {c['live_no_owner']}; "
        f"invariant specs the brain does not declare {c['spec_not_declared']}.",
        f"Not checked: {rep['not_checked']}.",
    ]
    for r in rep['rows']:
        if r['kind'] == 'external':
            continue
        if r['test_file'] and not r['present']:
            lines.append(f"  GAP #{r['id']}: declares {r['test_file']}, not in repo")
        elif r['present'] and not r['in_ci']:
            lines.append(f"  GAP #{r['id']}: {r['test_file']} is not named in any workflow")
    for n in rep['undeclared_specs']:
        lines.append(f"  GAP: {n} exists but no invariant declares it")
    return '\n'.join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[1])
    ap.add_argument('--brain', required=True)
    ap.add_argument('--repo', required=True)
    ap.add_argument('--product-id', required=True)
    ap.add_argument('--json', dest='json_out')
    ap.add_argument('--ratchet')
    ap.add_argument('--write-baseline', action='store_true')
    a = ap.parse_args(argv)
    try:
        for label, d in (('--brain', a.brain), ('--repo', a.repo)):
            if not Path(d).is_dir():
                raise FileNotFoundError(f'{label} is not a directory: {d}')
        reg = yaml.safe_load((Path(a.brain) / 'product-registry.yaml').read_text(encoding='utf-8'))
        known = {x.get('product_id') for x in (reg.get('products') or [])}
        if a.product_id not in known:
            raise ValueError(f'product id "{a.product_id}" is not in the brain registry')
        rep = analyse(Path(a.brain), Path(a.repo), a.product_id)
    except Exception as e:  # noqa: BLE001
        print(f'chain_gaps: cannot run: {e}', file=sys.stderr)
        return 2
    print(render(rep))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(rep, indent=2) + '\n', encoding='utf-8')
    if a.ratchet:
        base_path = Path(a.ratchet)
        if a.write_baseline:
            base_path.write_text(json.dumps(rep['counts'], indent=2) + '\n', encoding='utf-8')
            return 0
        try:
            base = json.loads(base_path.read_text(encoding='utf-8'))
        except Exception as e:  # noqa: BLE001
            print(f'chain_gaps: cannot read baseline: {e}', file=sys.stderr)
            return 2
        worse = {k: (base.get(k, 0), rep['counts'][k]) for k in GAP_KEYS
                 if rep['counts'][k] > base.get(k, 0)}
        if worse:
            for k, (was, now) in worse.items():
                print(f'RATCHET FAIL {k}: {was} -> {now} (gaps may only shrink)')
            return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
