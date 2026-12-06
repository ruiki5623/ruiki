"""Offline provisioning: explicit --apply creates a new local venv, no package downloads."""
import argparse
import json
from pathlib import Path
import subprocess
import shutil
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]
MIN_FREE_BYTES = 256 * 1024 * 1024


def provision(destination, apply=False):
    destination = Path(destination).resolve()
    if sys.version_info[:2] != (3,13): raise ValueError('PYTHON_3_13_REQUIRED')
    report = {'python':sys.version.split()[0], 'destination':str(destination), 'network_downloads':False,
              'model_installed':False, 'status':'plan'}
    if destination.exists(): raise ValueError('DESTINATION_EXISTS')
    if not destination.parent.is_dir(): raise ValueError('DESTINATION_PARENT')
    report['disk_free_bytes'] = shutil.disk_usage(destination.parent).free
    report['minimum_free_bytes'] = MIN_FREE_BYTES
    if report['disk_free_bytes'] < MIN_FREE_BYTES: raise ValueError('DISK_SPACE')
    if not apply: return report
    destination.mkdir(parents=False, exist_ok=False)
    # No pip, packages, activation, PATH changes or elevated permissions required.
    venv.EnvBuilder(with_pip=False, clear=False).create(destination)
    exe = destination / ('Scripts/python.exe' if sys.platform=='win32' else 'bin/python')
    result = subprocess.run([str(exe),str(ROOT/'benchmarks/r24.py'),'--rounds','3'],
                            cwd=ROOT,capture_output=True,timeout=60)
    if result.returncode: raise ValueError('PREFLIGHT_FAILED; new environment retained for inspection')
    report.update(status='ok', executable=str(exe), preflight=json.loads(result.stdout))
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--destination',type=Path,default=ROOT/'.venv')
    p.add_argument('--apply',action='store_true')
    a=p.parse_args()
    try: print(json.dumps(provision(a.destination,a.apply),ensure_ascii=True,indent=2))
    except (ValueError,OSError,subprocess.SubprocessError) as exc: p.exit(1,'Rejected: '+str(exc)+'\n')

if __name__=='__main__': main()
