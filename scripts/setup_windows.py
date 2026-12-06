"""Windows one-step R25 setup: reuse the existing installer and evaluation tools."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.install import resources, recommend, GIB
from scripts.verify import publish, fingerprint, source_identity

TAG='b13023'
BASE='https://github.com/ggml-org/llama.cpp/releases/download/'+TAG+'/'
ASSETS={
    'cpu': [('llama-b13023-bin-win-cpu-x64.zip','f82fe1590fae667387a3700be3f91430d489ef65ae8855db50af7112c7e903dd',25622384)],
    'cuda': [('llama-b13023-bin-win-cuda-12.4-x64.zip','78a501b5dd5603aaa9228e50e91d18124e1ddd4f66525d9f7743e22cba670296',375825095),
             ('cudart-llama-bin-win-cuda-12.4-x64.zip','8c79a9b226de4b3cacfd1f83d24f962d0773be79f1e7b75c6af4ded7e32ae1d6',391443627)]
}
MODEL_URL='https://huggingface.co/ggml-org/Qwen3.5-4B-GGUF/resolve/8d43d97/Qwen3.5-4B-Q4_K_M.gguf'
MODEL_HASH='217002fa8008ef4fc6d548353a3aebef055a96e6ff8e0e2c0953ef8254a89c14'
MODEL_LIMIT=4*GIB

def hash_file(path):
    with Path(path).open('rb') as f: return __import__('hashlib').file_digest(f,'sha256').hexdigest()

def download(url,path,digest,limit,exact=None):
    print('Downloading',url,flush=True)
    h=sha256(); size=0; last=0
    req=urllib.request.Request(url,headers={'User-Agent':'Ruiki-R25-setup/1'})
    with urllib.request.urlopen(req,timeout=60) as src,Path(path).open('xb') as out:
        if not src.geturl().startswith('https://'): raise ValueError('HTTPS_REQUIRED')
        while block:=src.read(1024*1024):
            size+=len(block)
            if size>limit: raise ValueError('DOWNLOAD_LIMIT')
            h.update(block);out.write(block)
            if size-last>=64*1024**2:
                print('Downloaded MiB:',size//1024**2,flush=True);last=size
    if h.hexdigest()!=digest or (exact is not None and size!=exact): raise ValueError('DOWNLOAD_HASH')
    return size

def extract(archive,dest):
    # Only pinned archives; reject traversal, links, collisions and excessive expansion.
    with zipfile.ZipFile(archive) as z:
        items=z.infolist()
        if len(items)>4096 or sum(i.file_size for i in items)>4*GIB: raise ValueError('ZIP_LIMIT')
        for i in items:
            name=i.filename.replace('\\','/')
            parts=name.rstrip('/').split('/')
            if not name or any(p in ('','.','..') or ':' in p or p.endswith((' ','.')) for p in parts): raise ValueError('ZIP_PATH')
            if (i.external_attr>>16)&0o170000==0o120000: raise ValueError('ZIP_LINK')
            target=dest.joinpath(*parts)
            if not target.resolve().is_relative_to(dest.resolve()): raise ValueError('ZIP_PATH')
            if i.is_dir(): target.mkdir(parents=True,exist_ok=True);continue
            target.parent.mkdir(parents=True,exist_ok=True)
            if target.exists():
                # Identical files from the two vendor archives are allowed only by hash.
                with z.open(i) as f: digest=__import__('hashlib').file_digest(f,'sha256').hexdigest()
                if not target.is_file() or hash_file(target)!=digest: raise ValueError('ZIP_COLLISION')
                continue
            with z.open(i) as src,target.open('xb') as out: shutil.copyfileobj(src,out)

def run(exe,args,root,accepted=(0,),timeout=None):
    print('Running:',Path(exe).name,*args,flush=True)
    p=subprocess.run([str(exe),*map(str,args)],cwd=root,timeout=timeout)
    if p.returncode not in accepted: raise ValueError('STEP_FAILED:'+str(args[0])+':'+str(p.returncode))
    return p.returncode

def validate_root(path):
    path=Path(path).expanduser()
    if not path.is_absolute(): raise ValueError('Enter a full path, e.g. F:/Ruiki-R25.')
    if os.path.lexists(path): raise ValueError('Folder already exists: '+str(path)+'; existing data will not be overwritten.')
    root=path.resolve()
    if root.exists(): raise ValueError('Folder already exists: '+str(root))
    if root.is_relative_to(ROOT): raise ValueError('Installation must be outside the extracted setup folder.')
    if not root.parent.is_dir(): raise ValueError('Parent folder does not exist: '+str(root.parent))
    return root

def suggest_root(base):
    base=Path(base)
    for suffix in ['', '-R25', *('-R25-'+str(i) for i in range(2,101))]:
        candidate=base.with_name(base.name+suffix)
        try:return validate_root(candidate)
        except (ValueError,OSError,RuntimeError):continue
    raise ValueError('No free default folder; specify --root with a new absolute path.')

def choose_root():
    base=Path('F:/Ruiki') if Path('F:/').is_dir() else Path.home()/'Ruiki'
    default=suggest_root(base)
    while True:
        value=input('Install folder ['+str(default)+'] (Q to cancel): ').strip().strip('"')
        if value.lower()=='q': raise KeyboardInterrupt
        try:return validate_root(value or default)
        except (ValueError,OSError,RuntimeError) as exc:
            print('Invalid folder:',exc,flush=True)
            print('Choose a NEW folder. Do not delete existing files.',flush=True)

def port_free(port):
    import socket
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET,socket.SO_EXCLUSIVEADDRUSE,1)
        try:s.bind(('127.0.0.1',port))
        except OSError:return False
    return True

def wait_ready(p,port):
    # Disable proxies for all local health checks.
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    deadline=time.monotonic()+180
    while time.monotonic()<deadline:
        if p.poll() is not None: raise ValueError('SERVER_EXIT:'+str(p.returncode))
        try:
            with opener.open(f'http://127.0.0.1:{port}/health',timeout=2) as r:
                if json.loads(r.read(4096)).get('status')=='ok': return
        except (OSError,ValueError): pass
        time.sleep(2)
    raise ValueError('SERVER_NOT_READY')

def setup(a):
    root=validate_root(a.root) if a.root is not None else choose_root()
    res=resources(); rec=recommend(res)
    print(json.dumps({'resources':res,'recommendation':rec},indent=2))
    mode=a.mode
    if mode is None:
        mode=input('Model: [1] recommended Qwen3.5-4B Q4_K_M (3.03 GB) [2] local GGUF [3] host-only; default 1: ').strip() or '1'
    if mode not in ('1','2','3'): raise ValueError('MODEL_MODE')
    backend='cuda' if res['free_vram_bytes'] is not None and res['free_vram_bytes']>=5*GIB else 'cpu'
    if a.backend!='auto': backend=a.backend
    if mode!='3' and (res['available_ram_bytes'] is None or res['available_ram_bytes']<10*GIB): raise ValueError('LOW_AVAILABLE_RAM')
    if mode!='3' and backend=='cuda' and (res['free_vram_bytes'] or 0)<5*GIB: raise ValueError('LOW_FREE_VRAM')
    custom=None; digest=None
    if mode=='2':
        custom=Path(a.model_file or input('Trusted GGUF path: ').strip().strip('"')).resolve(strict=True)
        digest=(a.model_sha256 or input('Expected SHA256 from publisher: ').strip()).lower()
        if not custom.is_file() or custom.suffix.lower()!='.gguf' or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest): raise ValueError('CUSTOM_MODEL')
    required=2*GIB if mode=='3' else 9*GIB+(custom.stat().st_size if custom else 0)
    if shutil.disk_usage(root.parent).free<required: raise ValueError('DISK_SPACE')
    if mode!='3' and not port_free(a.port): raise ValueError('PORT_BUSY')
    print('Plan:',root,'mode',mode,'backend',backend,'required free GiB',required/GIB)
    if not a.yes and input('Install and run synthetic checks? [y/N]: ').strip().lower()!='y': return 2
    report={'schema':1,'started_utc':datetime.now(timezone.utc).isoformat(),'root':str(root),
            'source_sha256':fingerprint(),'source_identity':source_identity(),'resources':res,
            'vram_snapshot_phase':'pre_server_start','installation_status':'PENDING',
            'endpoint_status':'NOT_RUN','evaluation_status':'NOT_RUN',
            'gpu_layers_actual':None,'recommendation':rec,'mode':mode,'backend':backend,
            'status':'INSTALLING','host':'NOT_RUN','ai':'NOT_RUN','system':'NOT_RUN','acceptance':'NOT_ASSESSED'}
    owned=False
    try:
        # Existing offline installer owns source copying, venv and preflight.
        args=['scripts/install.py','--root',root,'--profile','none' if mode!='2' else 'custom','--apply']
        if custom: args+=['--model-file',custom,'--sha256',digest]
        run(sys.executable,args,ROOT,timeout=300)
        owned=True
        report['installation_status']='CORE_INSTALLED'
        py=root/'.venv/Scripts/python.exe'
        # Optional crypto/psutil are intentionally not installed implicitly.
        run(py,['scripts/verify.py','--gpu','--gpu-phase','pre_server_start'],root,accepted=(0,1),timeout=300)
        host=json.loads((root/'reports/latest.json').read_text())
        report['host']=host['status']
        if host['status'] not in ('PASS_MOCK_ONLY','INCOMPLETE'): raise ValueError('HOST_REGRESSION')
        run(py,['scripts/evaluate_system.py'],root,accepted=(2,),timeout=120)
        if mode=='3':
            report['status']='HOST_ONLY_INCOMPLETE' if host['status']=='INCOMPLETE' else 'HOST_ONLY_READY'
            return 0
        # Download/extract only into fresh private staging. Model moves on same volume.
        with tempfile.TemporaryDirectory(prefix='.setup-',dir=root) as td:
            stage=Path(td); runtime=stage/'runtime';runtime.mkdir()
            for name,dig,size in ASSETS[backend]:
                file=stage/name;download(BASE+name,file,dig,size,exact=size);extract(file,runtime);file.unlink()
            servers=list(runtime.rglob('llama-server.exe'))
            if len(servers)!=1: raise ValueError('SERVER_LAYOUT')
            rel=servers[0].relative_to(runtime)
            dest=root/'runtime'/TAG
            if dest.exists(): raise ValueError('RUNTIME_EXISTS')
            runtime.rename(dest);server=dest/rel
            if custom: model=root/'models/selected.gguf'
            else:
                file=stage/'selected.gguf'
                download(MODEL_URL,file,MODEL_HASH,MODEL_LIMIT)
                with file.open('rb') as f:
                    if f.read(4)!=b'GGUF': raise ValueError('MODEL_HEADER')
                model=root/'models/selected.gguf'
                if model.exists():raise ValueError('MODEL_EXISTS')
                file.rename(model)
        report.update(runtime_tag=TAG,runtime_assets=[{'name':n,'sha256':h,'bytes':s} for n,h,s in ASSETS[backend]],
                      server_sha256=hash_file(server),model_sha256=hash_file(model),model_bytes=model.stat().st_size,
                      server_relative=str(server.relative_to(root)),context=2048,port=a.port,
                      gpu_layers=99 if backend=='cuda' else 0)
        if report['model_sha256']!=(digest if custom else MODEL_HASH): raise ValueError('MODEL_HASH')
        if not port_free(a.port):raise ValueError('PORT_BUSY')
        args=[str(server),'-m',str(model),'--host','127.0.0.1','--port',str(a.port),'-c','2048','-ngl',str(report['gpu_layers']),'-np','1','--alias','local','--jinja','--reasoning-budget','0']
        report['server_args']=args[3:]
        # Synthetic fixtures only; no persistent server, no tools enabled, no log file.
        p=subprocess.Popen(args,cwd=server.parent,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            wait_ready(p,a.port)
            report['endpoint']='READY'
            report['endpoint_status']='READY'
            report['installation_status']='CORE_RUNTIME_MODEL_READY'
            report['loaded_resource_snapshot']={'phase':'server_ready_before_evaluation','scope':'whole device and system; not inference peak','resources':resources()}
            report['evaluation_status']='RUNNING'
            run(py,['scripts/evaluate_ai.py','--target','both','--profile','quick','--port',a.port,'--model','local'],root,accepted=(0,1,2),timeout=1800)
            report['ai']=json.loads((root/'reports/evaluation/latest.json').read_text())['status']
            run(py,['scripts/evaluate_system.py','--live','--port',a.port,'--gpu'],root,accepted=(0,1,2),timeout=900)
            report['system']=json.loads((root/'reports/evaluation/system/latest.json').read_text())['status']
        finally:
            if p.poll() is None:
                p.terminate()
                try:p.wait(timeout=10)
                except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
        report['evaluation_status']='FAIL' if 'FAIL' in (report['ai'],report['system']) else 'INCOMPLETE'
        report['status']='MEASUREMENTS_INCOMPLETE'
        if 'FAIL' in (report['ai'],report['system']): report['status']='EVALUATION_FAIL';return 1
        return 0
    except Exception as exc:
        report['status']='FAILED';report['error']=str(exc)[:240]
        if report['evaluation_status']=='RUNNING':report['evaluation_status']='ERROR'
        raise
    finally:
        if owned:
            publish(root/'reports/setup',report)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path);p.add_argument('--mode',choices=['1','2','3'])
    p.add_argument('--backend',choices=['auto','cuda','cpu'],default='auto')
    p.add_argument('--model-file');p.add_argument('--model-sha256')
    p.add_argument('--port',type=int,default=8080);p.add_argument('--yes',action='store_true')
    a=p.parse_args()
    if sys.platform!='win32' or sys.version_info[:2]!=(3,13):p.error('Windows Python 3.13 required')
    if not 1<=a.port<=65535:p.error('port')
    try:return setup(a)
    except (Exception,KeyboardInterrupt) as exc:
        print('Setup stopped:',type(exc).__name__,str(exc)[:240],file=sys.stderr)
        print('Existing files retained. Do not delete an existing installation automatically.',file=sys.stderr)
        return 1

if __name__=='__main__':sys.exit(main())
