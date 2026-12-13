"""Standalone Windows package smoke; never starts a model or changes policy."""
import argparse
from hashlib import file_digest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Thread


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.requests.append(self.path)
        if self.path != '/health':
            self.send_error(404)
            return
        ready = self.server.ready
        payload = b'{"status":"ok"}' if ready else b'{"status":"loading"}'
        self.send_response(200 if ready else 503)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_POST(self):
        self.server.requests.append('POST '+self.path)
        self.send_error(405)

    def log_message(self, format, *args):
        pass


def check(command, cwd, env, ready):
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True,
                            encoding='utf-8', errors='replace', timeout=30)
    expected = 0 if ready else 2
    if result.returncode != expected or result.stderr.strip():
        raise AssertionError(f'launcher exit {result.returncode}, expected {expected}; '
                             f'stdout={result.stdout!r}, stderr={result.stderr!r}')
    report = json.loads(result.stdout)
    assert report == {
        'endpoint': '127.0.0.1', 'port': 8080,
        'status': 'READY_REPORTED' if ready else 'UNAVAILABLE',
        'reason': None if ready else 'HTTP_STATUS',
        'model_identity': 'NOT_VERIFIED', 'inference': 'NOT_RUN',
    }, report
    print(f"Packaged launcher: {report['status']}, exit {expected}, inference NOT_RUN")


def check_no_model(command, cwd, env):
    result = subprocess.run(
        [*command, '-NoModel', '-Cli'], cwd=cwd, env=env,
        input=b'/fact demo.key = NOVA-7\n/get demo.key\nrpm 10 2\nno\nexplain DNS\nquit\n',
        capture_output=True, timeout=30,
    )
    assert result.returncode == 0, (result.returncode, result.stdout, result.stderr)
    assert not result.stderr.strip(), result.stderr
    assert b'Rejected: MODEL_DISABLED' in result.stdout, result.stdout
    assert b'endpoint reported ready' not in result.stdout, result.stdout
    rows = [json.loads(line) for line in result.stdout.splitlines() if line.startswith(b'{')]
    assert rows[0]['fact']['value'] == rows[1]['fact']['value'] == 'NOVA-7', rows
    assert rows[2]['proposal']['goal'] == 'rpm' and rows[3] == {'result': None}, rows
    print('Packaged launcher: NoModel command session, fact readback, RPM declined, AI blocked, exit 0')


def file_fingerprint(root):
    """Name and content only; do not depend on mtimes or read user folders."""
    items = {}
    for path in root.rglob('*'):
        if path.is_file():
            with path.open('rb') as stream:
                items[path.relative_to(root).as_posix()] = file_digest(stream, 'sha256').hexdigest()
    assert 'Start-Ruiki.ps1' in items and 'ruiki/product.py' in items, root
    return items


def check_rollback(previous, current, command_for, cwd, env):
    assert previous != current, 'rehearsal requires separate source folders'
    prior_tree = file_fingerprint(previous)
    current_tree = file_fingerprint(current)
    for root, marker in ((previous, 'OLD-11'), (current, 'NEW-23'), (previous, 'BACK-34')):
        result = subprocess.run(
            [*command_for(root), '-NoModel', '-Cli'],
            cwd=cwd, env=env, capture_output=True, timeout=30,
            input=f'/facts\n/fact rollback.fixture = {marker}\n/get rollback.fixture\nquit\n'.encode('ascii'),
        )
        assert result.returncode == 0 and not result.stderr.strip(), (result.returncode, result.stdout, result.stderr)
        rows = [json.loads(line) for line in result.stdout.splitlines() if line.startswith(b'{')]
        assert len(rows) == 3 and rows[0]['facts'] == [], rows
        assert rows[1]['fact']['value'] == rows[2]['fact']['value'] == marker, rows
    assert file_fingerprint(previous) == prior_tree, 'previous candidate files changed'
    assert file_fingerprint(current) == current_tree, 'current candidate files changed'
    print('Package rollback: old -> new -> old; fresh session each time, both source trees unchanged')


def main():
    if sys.platform != 'win32':
        raise SystemExit('This gate requires Windows PowerShell.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--previous', type=Path, help='separate test-only archive reconstructed from a pinned commit')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    powershell = Path(os.environ['SystemRoot']) / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
    def command_for(candidate):
        return [str(powershell), '-NoLogo', '-NoProfile', '-NonInteractive', '-File',
                str(candidate / 'Start-Ruiki.ps1'), '-Python', sys.executable]
    command = command_for(root)
    env = {**os.environ, 'PYTHONUTF8': 'invalid-for-test'}
    # Do not silently use or stop any other listener if this dedicated port is busy.
    with ThreadingHTTPServer(('127.0.0.1', 8080), HealthHandler) as server:
        server.requests = []
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with TemporaryDirectory(prefix='Ruiki launcher caller ') as cwd:
                for ready in (True, False):
                    server.ready = ready
                    check([*command, '-Check'], cwd, env, ready)
                check_no_model(command, cwd, env)
                if args.previous is not None:
                    check_rollback(args.previous.resolve(strict=True), root, command_for, cwd, env)
            assert server.requests == ['/health', '/health'], server.requests
        finally:
            server.shutdown()
            thread.join()


if __name__ == '__main__':
    main()
