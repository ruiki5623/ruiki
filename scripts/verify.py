"""Local regression and smoke report; one replaceable bounded JSON file."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile
from time import perf_counter
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.r24 import sqlite_checks, smoke, gpu

MAX_REPORT = 64 * 1024
MAX_ISSUES = 64


def fingerprint():
    digest = sha256()
    paths = [p for folder in ('ruiki', 'tests', 'benchmarks', 'scripts')
             for p in (ROOT / folder).rglob('*.py')]
    paths += [ROOT / 'benchmarks' / name for name in ('r18-tasks.json', 'r18-oracle.json')]
    paths += [ROOT / 'experiments/r17-profile/reference.py']
    for p in sorted(paths):
        digest.update(p.relative_to(ROOT).as_posix().encode() + b'\0')
        digest.update(sha256(p.read_bytes()).digest())
    return digest.hexdigest()

def source_identity():
    """A checkout identity is not inferred from an archive directory name."""
    result = {'git_commit': None, 'git_tracked_dirty': None,
              'git_status': 'UNVERIFIED', 'core_sha256': None,
              'core_scope': 'ruiki/**/*.py; relative names and content hashes'}
    digest = sha256()
    for p in sorted((ROOT/'ruiki').rglob('*.py')):
        digest.update(p.relative_to(ROOT).as_posix().encode() + b'\0')
        digest.update(sha256(p.read_bytes()).digest())
    result['core_sha256'] = digest.hexdigest()
    if not (ROOT/'.git').exists():
        result['git_status'] = 'NO_CHECKOUT_METADATA'
        return result
    def git(*args):
        return subprocess.run(['git','-C',str(ROOT),*args],capture_output=True,
                              text=True,encoding='utf-8',errors='replace',
                              timeout=5,check=True).stdout
    try:
        if Path(git('rev-parse','--show-toplevel').strip()).resolve() != ROOT.resolve():
            return result
        commit = git('rev-parse','HEAD').strip()
        if not re.fullmatch(r'[0-9a-f]{40}|[0-9a-f]{64}',commit): return result
        dirty = bool(git('status','--porcelain','--untracked-files=no').strip())
        result.update(git_commit=commit,git_tracked_dirty=dirty,git_status='CHECKOUT_REPORTED')
    except (OSError,subprocess.SubprocessError,ValueError):
        pass
    return result


class Summary(unittest.TestResult):
    """Retain counters and bounded test identifiers, not traceback or prompt contents."""
    def __init__(self):
        super().__init__()
        self.counts = dict(pass_count=0, failures=0, errors=0, skipped=0, expected_failures=0, unexpected_successes=0)
        self.issues = []

    def issue(self, test, kind):
        self.counts[kind] += 1
        if len(self.issues) < MAX_ISSUES:
            self.issues.append({'test': test.id()[:200], 'kind': kind})

    def addSuccess(self, test): self.counts['pass_count'] += 1
    def addFailure(self, test, err): self.issue(test, 'failures')
    def addError(self, test, err): self.issue(test, 'errors')
    def addSkip(self, test, reason): self.issue(test, 'skipped')
    def addExpectedFailure(self, test, err): self.issue(test, 'expected_failures')
    def addUnexpectedSuccess(self, test): self.issue(test, 'unexpected_successes')
    def addSubTest(self, test, subtest, err):
        if err is not None:
            self.issue(test, 'failures' if issubclass(err[0], test.failureException) else 'errors')

    def summary(self):
        c = self.counts
        bad = c['failures'] + c['errors'] + c['unexpected_successes']
        incomplete = c['skipped'] + c['expected_failures'] or self.testsRun == 0
        return {'status': 'FAIL' if bad else 'INCOMPLETE' if incomplete else 'PASS',
                'tests_run': self.testsRun, **c, 'issues': self.issues,
                'issue_count_truncated': sum(c.values()) - c['pass_count'] > len(self.issues)}


def publish(directory, report):
    directory = Path(directory)
    data = (json.dumps(report, ensure_ascii=True, indent=2, allow_nan=False)+'\n').encode()
    if len(data) > MAX_REPORT: raise ValueError('REPORT_LIMIT')
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / 'latest.json'
    # Reject symbolic links; use a unique temp file and replace only our designated report.
    if path.is_symlink(): raise ValueError('REPORT_SYMLINK')
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=directory, prefix='.latest-', suffix='.tmp', delete=False) as f:
            temp = Path(f.name); f.write(data); f.flush(); os.fsync(f.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None: temp.unlink(missing_ok=True)
    return path


def run(directory, *, gpu_requested=False, gpu_phase='unknown'):
    start = perf_counter()
    before = fingerprint()
    os.chdir(ROOT)
    result = Summary()
    unittest.defaultTestLoader.discover(str(ROOT / 'tests')).run(result)
    tests = result.summary()
    try:
        checks = sqlite_checks()
        measured = smoke(3) if all(checks.values()) else {'status': 'blocked'}
    except Exception:
        checks = {}; measured = {'status': 'error'}
    # Only fixed synthetic data are measured; no conversational payloads are stored.
    after = fingerprint()
    report = {'schema': 1, 'updated_utc': datetime.now(timezone.utc).isoformat(),
              'source_sha256': after, 'source_stable': before == after,
              'python': platform.python_version(), 'os': platform.system(),
              'os_version': platform.version(), 'source_identity': source_identity(),
              'tests': tests, 'sqlite': checks, 'smoke': measured,
              'gpu': gpu() if gpu_requested else {'status': 'not_requested'},
              'vram_snapshot_phase': gpu_phase if gpu_requested else 'not_requested',
              'vram_snapshot_scope': 'whole device; snapshot, not inference peak',
              'real_model_quality': 'NOT_RUN', 'owner_machine_validation': 'NOT_RUN',
              'elapsed_seconds': round(perf_counter()-start, 3)}
    report['status'] = ('FAIL' if tests['status']=='FAIL' or measured['status']!='ok' or before!=after else
                        'INCOMPLETE' if tests['status']!='PASS' else 'PASS_MOCK_ONLY')
    publish(directory, report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--report-dir', type=Path, default=ROOT/'reports')
    p.add_argument('--gpu', action='store_true')
    p.add_argument('--gpu-phase', choices=['unknown','pre_server_start'], default='unknown',
                   help='caller-supplied phase; pre_server_start only for setup before its own server starts')
    a = p.parse_args()
    try:
        report = run(a.report_dir.resolve(), gpu_requested=a.gpu, gpu_phase=a.gpu_phase)
        print(json.dumps(report, indent=2, ensure_ascii=True))
        return int(report['status'] != 'PASS_MOCK_ONLY')
    except (ValueError, OSError) as exc:
        print('Report failed: '+type(exc).__name__, file=sys.stderr)
        return 1


if __name__ == '__main__': sys.exit(main())
