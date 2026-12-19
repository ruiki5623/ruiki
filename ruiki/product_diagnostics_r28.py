"""Opt-in product runtime prerequisites, distinct from development WCE.

No installation, capture, microphone access, live inference or file writes.
Only a bounded loopback health request and existing local resource inventory.
"""
from contextlib import closing
import importlib.util
import json
import os
from pathlib import Path
import platform
import sqlite3
import sys
from threading import Event

from .desktop import GIB, SERVER_SHA
from .product_health import health_report
from .interpreter_r28 import native

LANGUAGES = ('vi-VN','en-US')


def status(flag):
    return 'DETECTED' if flag is True else 'MISSING' if flag is False else 'UNKNOWN'


def core_checks():
    try:
        import tkinter
        tk = str(tkinter.TkVersion)
    except (ImportError,OSError):
        tk = None
    fts = False
    try:
        with closing(sqlite3.connect(':memory:')) as db:
            db.execute('CREATE VIRTUAL TABLE probe USING fts5(body)')
            db.execute("INSERT INTO probe VALUES ('ruiki')")
            fts = db.execute("SELECT count(*) FROM probe WHERE probe MATCH 'ruiki'").fetchone()[0] == 1
    except sqlite3.Error:
        pass
    return {'python':platform.python_version(),'python_supported':sys.version_info[:2] == (3,13),
            'platform':platform.system(),'tk_version':tk,'tk_root':'NOT_TESTED',
            'sqlite_fts5':fts}


def inventory(language):
    if sys.platform != 'win32':
        return {key:'NOT_WINDOWS' for key in ('uia','ocr','stt','tts')}
    try:
        raw = native('inventory',language,Event())
        data = json.loads(raw)
        if type(data) is not dict:
            raise ValueError('INVENTORY_SCHEMA')
        return {key:status(data.get(key)) for key in ('uia','ocr','stt','tts')}
    except (OSError,ValueError,KeyError):
        return {key:'UNKNOWN' for key in ('uia','ocr','stt','tts')}


def optional_vosk(language):
    try:
        libs = all(importlib.util.find_spec(name) is not None for name in ('vosk','sounddevice'))
    except (ImportError,ValueError,AttributeError):
        libs = False
    configured = bool(os.environ.get('RUIKI_VOSK_'+language[:2].upper()))
    # Do not access configured paths; a configured location is not verified.
    return {'libraries_detected':libs,'path_configured':configured,
            'model_verified':False,'status':'CONFIGURED_UNVERIFIED' if libs and configured else 'NOT_CONFIGURED'}


def resources_observed():
    out={'available_ram_bytes':None,'free_vram_bytes':None,'gpus':[], 'owned_gpu_headroom':'UNKNOWN'}
    try:
        from scripts.install import resources
        observed=resources()
        for key in ('available_ram_bytes','free_vram_bytes'):
            value=observed.get(key)
            if type(value) is int and value >= 0:
                out[key]=value
        rows=observed.get('gpus',[])
        if type(rows) is list:
            for d in rows[:16]:
                if type(d) is dict:
                    out['gpus'].append({k:d[k] for k in ('name','driver','total_mib','used_mib')
                                        if type(d.get(k)) in (str,int)})
        ram,vram=out['available_ram_bytes'],out['free_vram_bytes']
        if (ram is not None and ram < 10*GIB) or (vram is not None and vram < 5*GIB):
            out['owned_gpu_headroom']='BELOW_MINIMUM'
        elif ram is not None and vram is not None:
            out['owned_gpu_headroom']='MINIMUM_OBSERVED'
    except Exception:
        pass
    return out


def baseline_observed(baseline, verify):
    if not verify:
        return {'status':'NOT_CHECKED','inference':'NOT_RUN'}
    try:
        from scripts.diagnose_r25 import verified_install
        model,server,layers,receipt=verified_install(Path(baseline).resolve(strict=True))
        if receipt.get('server_sha256') != SERVER_SHA or layers != 99:
            raise ValueError('BASELINE_RUNTIME_MISMATCH')
        return {'status':'HASH_VERIFIED','model_bytes':model.stat().st_size,'inference':'NOT_RUN'}
    except Exception:
        return {'status':'NOT_VERIFIED','inference':'NOT_RUN'}


def report(port,baseline,*,verify_baseline=False):
    core=core_checks()
    langs={lang:{**inventory(lang),'vosk':optional_vosk(lang)} for lang in LANGUAGES}
    return {'schema':'ruiki.runtime.diagnostics.01','release':'R28',
            'status':'OBSERVED_ONLY','acceptance':'NOT_ASSESSED',
            'core':core,'languages':langs,'resources':resources_observed(),
            'model_endpoint':health_report(port),
            'baseline':baseline_observed(baseline,verify_baseline),
            'limitations':['No live model, OCR, microphone, hotkey, TTS or Tk root exercised.',
                           'GPU headroom is a point observation, not actual GPU offload.',
                           'No external server shutdown, installation or automatic fallback download.']}
