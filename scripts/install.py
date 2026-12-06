"""Fresh, offline Ruiki installation with a chosen root and optional verified local GGUF."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from benchmarks.r24 import gpu, memory

GIB = 1024**3
RESERVE = 256 * 1024**2
# Conservative planning estimates for 4-bit weights at a short initial context.
# These are not model compatibility or throughput guarantees.
PROFILES = {'light': ('1-2B Q4', 3, 6), 'balanced': ('3-4B Q4', 5, 10),
            'large': ('7-9B Q4', 9, 18)}
CANDIDATES = {'light': 'Qwen3.5-2B Q4_K_M', 'balanced': 'Qwen3.5-4B Q4_K_M',
              'large': 'Qwen3.5-9B Q4_K_M'}
DIRS = ('models', 'runtime', 'data', 'backups', 'reports', 'config')


def resources():
    ram = memory()['available_bytes']
    if ram is None and sys.platform.startswith('linux'):
        try:
            m = re.search(r'^MemAvailable:\s+(\d+) kB$', Path('/proc/meminfo').read_text(), re.M)
            if m: ram = int(m[1]) * 1024
        except OSError: pass
    if ram is None and sys.platform == 'win32':
        try:
            import ctypes
            class MemoryStatus(ctypes.Structure):
                _fields_ = [('length', ctypes.c_uint32), ('load', ctypes.c_uint32)] + [(n, ctypes.c_uint64) for n in ('total','available','page_total','page_available','virtual_total','virtual_available','extended')]
            status = MemoryStatus(); status.length = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)): ram = status.available
        except (AttributeError, OSError): pass
    devices = gpu().get('devices', [])
    free = max((max(0, d['total_mib']-d['used_mib'])*1024**2 for d in devices), default=None)
    return {'available_ram_bytes': ram, 'free_vram_bytes': free, 'logical_cpus': os.cpu_count(), 'gpus': devices}


def recommend(res):
    ram, vram = res['available_ram_bytes'], res['free_vram_bytes']
    if ram is None: return {'profile': None, 'backend': None, 'reason': 'RAM_UNKNOWN'}
    for name, (_, g, r) in reversed(tuple(PROFILES.items())):
        if vram is not None and vram >= g*GIB and ram >= r*GIB:
            return {'profile': name, 'backend': 'gpu_candidate', 'reason': 'ESTIMATE_ONLY'}
    for name, (_, _, r) in reversed(tuple(PROFILES.items())[:2]):
        if ram >= r*GIB: return {'profile': name, 'backend': 'cpu_candidate', 'reason': 'ESTIMATE_ONLY'}
    return {'profile': None, 'backend': None, 'reason': 'LOW_AVAILABLE_RAM'}


def source_files():
    paths = [p for folder in ('ruiki','tests','benchmarks','scripts')
             for p in (ROOT/folder).rglob('*.py')]
    paths += [ROOT/'benchmarks'/n for n in ('r18-tasks.json','r18-oracle.json','r25-e02-tasks-draft.json')]
    paths += [ROOT/'experiments/r17-profile/reference.py']
    paths += [ROOT/n for n in ('README.md','LICENSE','LICENSE.md') if (ROOT/n).is_file()]
    if any(not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(ROOT) for p in paths):
        raise ValueError('SOURCE_LAYOUT')
    return sorted(paths)


def plan(root, profile='auto', model=None, digest=None):
    if sys.version_info[:2] != (3,13): raise ValueError('PYTHON_3_13_REQUIRED')
    root = Path(root).resolve()
    if root.exists() or not root.parent.is_dir(): raise ValueError('NEW_ROOT_REQUIRED')
    if root.is_relative_to(ROOT): raise ValueError('ROOT_INSIDE_SOURCE')
    if profile not in (*PROFILES, 'auto', 'custom', 'none'): raise ValueError('PROFILE')
    if (model is None) != (digest is None) or (model is not None and profile=='none') or (profile=='custom' and model is None):
        raise ValueError('MODEL_AND_HASH_REQUIRED')
    model_bytes = 0
    if model is not None:
        model = Path(model).resolve(strict=True)
        if not model.is_file() or model.suffix.lower()!='.gguf' or not re.fullmatch(r'[0-9a-fA-F]{64}', digest): raise ValueError('MODEL_FILE')
        with model.open('rb') as f:
            if f.read(4) != b'GGUF': raise ValueError('MODEL_HEADER')
        model_bytes = model.stat().st_size
    res = resources(); rec = recommend(res)
    needed = RESERVE + model_bytes + sum(p.stat().st_size for p in source_files())
    free = shutil.disk_usage(root.parent).free
    if free < needed: raise ValueError('DISK_SPACE')
    selected = rec['profile'] if profile=='auto' else profile
    return {'status':'plan','root':str(root),'resources':res,'recommendation':rec,
            'selected_profile':selected,'profiles':PROFILES,'model_examples':CANDIDATES,'initial_context':2048,
            'model_bytes':model_bytes,'free_disk_bytes':free,'minimum_disk_bytes':needed,
            'model':None if model is None else 'models/selected.gguf',
            'model_sha256':None if digest is None else digest.lower(),
            'network_downloads':False,'server_installed':False,'runtime_validated':False}


def copy_model(source, dest, expected, expected_size):
    h = sha256(); size = 0
    with Path(source).open('rb') as src, dest.open('xb') as dst:
        for block in iter(lambda: src.read(1024*1024), b''):
            size += len(block)
            if size > expected_size: raise ValueError('MODEL_SIZE_CHANGED')
            h.update(block); dst.write(block)
    if size != expected_size or h.hexdigest()!=expected: raise ValueError('MODEL_HASH')
    with dest.open('rb') as f:
        if f.read(4)!=b'GGUF': raise ValueError('MODEL_HEADER')


def install(root, profile='auto', model=None, digest=None, *, apply=False):
    report = plan(root, profile, model, digest)
    if not apply: return report
    root = Path(report['root']); root.mkdir(mode=0o700, exist_ok=False)
    # Cleanup only an exclusively-created private scratch directory. Never remove
    # root, an existing installation, shared dependencies or user-owned models.
    with tempfile.TemporaryDirectory(prefix='.install-', dir=root) as name:
        scratch = Path(name)
        if model is not None:
            copy_model(model, scratch/'model.gguf', report['model_sha256'], report['model_bytes'])
        for directory in DIRS: (root/directory).mkdir()
        for src in source_files():
            dst = root/src.relative_to(ROOT); dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)
        env = os.environ.copy()
        env.update(TEMP=name, TMP=name, TMPDIR=name, PYTHONDONTWRITEBYTECODE='1')
        p = subprocess.run([sys.executable, str(root/'scripts/bootstrap.py'), '--apply'],
                           cwd=root, env=env, capture_output=True, timeout=90)
        if p.returncode: raise ValueError('BOOTSTRAP_FAILED; partial root retained')
        check = json.loads(p.stdout)
        if check.get('status')!='ok' or not all(check['preflight']['sqlite_checks'].values()):
            raise ValueError('PREFLIGHT_FAILED; partial root retained')
        if model is not None: (scratch/'model.gguf').replace(root/report['model'])
        report.update(status='ok', model_file_verified=model is not None, scratch_cleaned=False)
    report['scratch_cleaned'] = True
    # A single receipt, never an accumulating install history.
    (root/'config/install.json').write_text(json.dumps(report, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root', type=Path, required=True)
    p.add_argument('--profile', choices=['auto','none','custom',*PROFILES], default='auto')
    p.add_argument('--model-file', type=Path); p.add_argument('--sha256')
    p.add_argument('--apply', action='store_true')
    a = p.parse_args()
    try: print(json.dumps(install(a.root,a.profile,a.model_file,a.sha256,apply=a.apply),indent=2,ensure_ascii=True))
    except (ValueError,OSError,subprocess.SubprocessError) as exc: p.exit(1,'Rejected: '+str(exc)+'\n')

if __name__=='__main__': main()
