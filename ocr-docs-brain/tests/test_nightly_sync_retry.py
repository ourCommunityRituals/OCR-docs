#!/usr/bin/env python3
"""
test_nightly_sync_retry.py — lock that nightly-sync-check.yml survives a
transient GitHub API error (sibling to test_nightly_sync_dedup.py).

Why this exists
================
On 9 Dec 2026 the nightly run went red at "Create or update issue" on one
`HTTP 502: 502 Bad Gateway (https://api.github.com/graphql)`; the repos
themselves were fine. The step now wraps each `gh` call in `retry`, and a
retried `gh issue create` first looks for the title so it never duplicates.

This test extracts the `retry` shell function from the workflow and runs it
in bash against a stub `gh`, so it checks behaviour, not only wording.

Exit codes: 0 all hold, 1 at least one failed.
"""
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
WORKFLOW = REPO_ROOT / '.github' / 'workflows' / 'nightly-sync-check.yml'
results = []


def check(name, fn):
    try:
        results.append((name, 'PASS', fn() or ''))
    except AssertionError as e:
        results.append((name, 'FAIL', str(e)))
    except Exception as e:
        results.append((name, 'FAIL', f'{type(e).__name__}: {e}'))


def step_text():
    wf = yaml.safe_load(WORKFLOW.read_text(encoding='utf-8'))
    for step in wf['jobs']['sync-check']['steps']:
        if step.get('name') == 'Create or update issue':
            return step['run']
    raise AssertionError('step "Create or update issue" not found')


def retry_function(text):
    m = re.search(r'^( *)retry\(\) \{\n.*?^\1\}\n', text, re.S | re.M)
    assert m, 'no retry() function in the "Create or update issue" step'
    return m.group(0)


def run_retry(stub, args, title='t'):
    """Run retry() with a stub gh; return (exit code, number of gh calls)."""
    fn = retry_function(step_text()).replace('sleep $((n * 5))', 'sleep 0')
    with tempfile.TemporaryDirectory() as d:
        gh = Path(d) / 'gh'
        gh.write_text(stub)
        gh.chmod(0o755)
        env = dict(os.environ, PATH=f'{d}:{os.environ["PATH"]}', TITLE=title,
                   COUNT=str(Path(d) / 'count'))
        p = subprocess.run(['bash', '-c', f'{fn}\nretry {args}'], env=env,
                           capture_output=True, text=True)
        c = Path(d) / 'count'
        return p.returncode, int(c.read_text()) if c.exists() else 0


FAIL_TWICE = '''#!/bin/bash
n=$(cat "$COUNT" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "$COUNT"
[ "$n" -lt 3 ] && { echo "HTTP 502" >&2; exit 1; }
exit 0
'''
ALWAYS_FAIL = '''#!/bin/bash
n=$(cat "$COUNT" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "$COUNT"
exit 1
'''
CREATE_THEN_502 = '''#!/bin/bash
# create "fails" with a 502 even though the issue exists; list finds it
if [ "$1 $2" = "issue list" ]; then echo 42; exit 0; fi
n=$(cat "$COUNT" 2>/dev/null || echo 0); n=$((n+1)); echo $n > "$COUNT"
exit 1
'''


def test_retries_then_succeeds():
    rc, calls = run_retry(FAIL_TWICE, 'gh issue edit 1')
    assert rc == 0 and calls == 3, f'expected success on 3rd call, got rc={rc} calls={calls}'


def test_gives_up_after_four():
    rc, calls = run_retry(ALWAYS_FAIL, 'gh issue edit 1')
    assert rc != 0 and calls == 4, f'expected failure after 4 calls, got rc={rc} calls={calls}'


def test_create_never_duplicates():
    rc, calls = run_retry(CREATE_THEN_502, 'gh issue create --title t')
    assert rc == 0 and calls == 1, f'create must stop once the title exists, got rc={rc} calls={calls}'


def test_every_write_is_wrapped():
    text = step_text()
    for verb in ('edit', 'comment', 'close', 'create'):
        for line in text.splitlines():
            if re.search(rf'\bgh issue {verb}\b', line) and not line.lstrip().startswith('#'):
                assert 'retry gh issue' in line, f'unwrapped call: {line.strip()}'


check('retry.succeeds_after_transient_error', test_retries_then_succeeds)
check('retry.gives_up_after_four_tries', test_gives_up_after_four)
check('retry.create_never_duplicates', test_create_never_duplicates)
check('retry.every_write_wrapped', test_every_write_is_wrapped)

print('=' * 76)
print('  NIGHTLY-SYNC-CHECK RETRY — SURVIVE A TRANSIENT GITHUB API ERROR')
print('=' * 76)
for name, status, detail in results:
    print(f'  [{status}]  {name:<44} {detail}')
failed = sum(1 for _, s, _ in results if s == 'FAIL')
print('-' * 76)
print(f'  {len(results) - failed} pass / {failed} fail  (total {len(results)})')
sys.exit(0 if failed == 0 else 1)
