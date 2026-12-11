"""Standalone Windows package smoke; never starts a model or changes policy."""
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


def main():
    if sys.platform != 'win32':
        raise SystemExit('This gate requires Windows PowerShell.')
    root = Path(__file__).resolve().parents[1]
    powershell = Path(os.environ['SystemRoot']) / 'System32' / 'WindowsPowerShell' / 'v1.0' / 'powershell.exe'
    command = [str(powershell), '-NoLogo', '-NoProfile', '-NonInteractive', '-File',
               str(root / 'Start-Ruiki.ps1'), '-Python', sys.executable]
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
            assert server.requests == ['/health', '/health'], server.requests
        finally:
            server.shutdown()
            thread.join()


if __name__ == '__main__':
    main()
