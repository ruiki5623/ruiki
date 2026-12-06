"""Disposable preflight and smoke benchmark; no user workspace or network by default."""
import argparse
import csv
import json
import os
import platform
import shutil
import sqlite3
import statistics
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ruiki import Value, __version__
from ruiki.chat import Router, seed
from ruiki.memory import MemoryContext
from ruiki.workspace import Workspace


def memory():
    try:
        import psutil
        vm = psutil.virtual_memory()
        info = psutil.Process().memory_info()
        return {'source':'psutil','total_bytes':vm.total,'available_bytes':vm.available,
                'parent_rss_bytes':info.rss}
    except (ImportError, OSError, RuntimeError):
        return {'source':None,'total_bytes':None,'available_bytes':None,'parent_rss_bytes':None}


def gpu():
    exe = shutil.which('nvidia-smi')
    if exe is None: return {'status':'unavailable'}
    try:
        p = subprocess.run([exe,'--query-gpu=name,memory.total,memory.used,driver_version',
                            '--format=csv,noheader,nounits'],capture_output=True,timeout=5,check=True)
        if len(p.stdout)>16384: return {'status':'error'}
        rows = []
        for name,total,used,driver in csv.reader(p.stdout.decode('utf-8').splitlines()):
            rows.append({'name':name.strip(),'total_mib':int(total),'used_mib':int(used),'driver':driver.strip()})
        return {'status':'ok','devices':rows} if rows else {'status':'unavailable'}
    except (OSError, subprocess.SubprocessError, ValueError): return {'status':'error'}


def sqlite_checks():
    with closing(sqlite3.connect(':memory:')) as db:
        try:
            db.execute('CREATE VIRTUAL TABLE f USING fts5(text)')
            db.execute("INSERT INTO f VALUES('fixture')")
            fts = db.execute("SELECT count(*) FROM f WHERE f MATCH 'fixture'").fetchone()[0]==1
            db.commit()
        except sqlite3.Error: fts=False
        try:
            raw=db.serialize()
            with closing(sqlite3.connect(':memory:')) as other:
                other.deserialize(raw)
                serialization=other.execute('PRAGMA quick_check').fetchone()==('ok',)
        except (sqlite3.Error, AttributeError): serialization=False
    return {'fts5':fts,'serialize_roundtrip':serialization}


def timed(fn, count):
    samples=[]
    for _ in range(count):
        start=perf_counter(); fn(); samples.append((perf_counter()-start)*1000)
    return {'samples':len(samples),'median_ms':statistics.median(samples),'max_ms':max(samples)}


def require(ok):
    if not ok: raise ValueError('SMOKE_ASSERTION')


def smoke(rounds=20):
    if type(rounds) is not int or not 1<=rounds<=200: raise ValueError('ROUNDS')
    with TemporaryDirectory() as d:
        start=perf_counter(); path=Path(d)/'fixture.db'; w=Workspace.create(path)
        try:
            seed(w.core); w.put('project','Thiết kế quạt thử nghiệm',0)
            startup=(perf_counter()-start)*1000
            def scale():
                require(w.core.task('scale','scale',{'length':Value('mm',7),'factor':Value('ratio',3)},{'uniform':True})['out']==Value('mm',21))
            def rpm():
                require(w.core.task('rpm','rpm',{'frequency':Value('hz',10),'pulses':Value('ppr',2)},{'tachometer':True})['out']==Value('rpm',300))
            ctx=MemoryContext(w,['project'])
            def retrieve():
                notes=json.loads(ctx.materialize(ctx.select('thiet ke quat')))['notes']
                require(len(notes)==1 and notes[0]['key']=='project')
            scale(); rpm(); retrieve()
            timings={'scale':timed(scale,rounds),'rpm':timed(rpm,rounds),'memory':timed(retrieve,rounds)}
            require(w.core.task('unknown','unknown',{}, {}) is None)
            backup=w.backup(Path(d)/'fixture-backup.db')
            with closing(Workspace(backup)) as restored:
                require(restored.get('project')['body']=='Thiết kế quạt thử nghiệm')
            return {'status':'ok','setup_ms':startup,'timings':timings,'db_bytes':path.stat().st_size,
                    'parent_memory_after_smoke':memory()}
        finally:w.close()


def model_probe(port, model, deadline):
    start=perf_counter()
    try:
        reply=Router(port,model,deadline,adaptive=True).route('Explain in one short sentence what a triangle is.')
        kind=reply['reply']['kind']
        return {'status':'ok' if kind=='answer' else 'unexpected_reply','kind':kind,
                'elapsed_ms':(perf_counter()-start)*1000,'server_reported_usage':reply['usage'],
                'model_label':model,'identity_verified':False,'quality_evaluated':False}
    except (ValueError, OSError, KeyError, TypeError):
        return {'status':'error','elapsed_ms':(perf_counter()-start)*1000,'model_label':model,'identity_verified':False}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rounds',type=int,default=20); p.add_argument('--gpu',action='store_true')
    p.add_argument('--model-port',type=int); p.add_argument('--model',default='local'); p.add_argument('--deadline',type=float,default=30)
    a=p.parse_args()
    if not 1<=a.rounds<=200: p.error('--rounds must be 1..200')
    checks=sqlite_checks()
    report={'version':__version__,'python':platform.python_version(),'os':platform.system(),
            'machine':platform.machine(),'cpu':platform.processor() or None,'logical_cpus':os.cpu_count(),
            'sqlite':sqlite3.sqlite_version,'sqlite_checks':checks,'memory_before':memory(),
            'gpu':gpu() if a.gpu else {'status':'not_requested'},'model':{'status':'not_requested'}}
    try: report['smoke']=smoke(a.rounds) if checks['fts5'] else {'status':'blocked_fts5'}
    except (ValueError,OSError,sqlite3.Error): report['smoke']={'status':'error'}
    if a.model_port is not None: report['model']=model_probe(a.model_port,a.model,a.deadline)
    print(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False))
    return int(report['smoke']['status']!='ok' or (a.model_port is not None and report['model']['status']!='ok'))

if __name__=='__main__': sys.exit(main())
