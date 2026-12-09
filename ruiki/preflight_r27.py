"""Offline deployment preflight; never starts inference, downloads or accesses user data."""
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import sqlite3
import sys
from tempfile import TemporaryDirectory
from .desktop import ROOT, SERVER_SHA, chrome_path, port_available, require_resources


def preflight(baseline, *, verify_baseline=False, gui_smoke=False, check_resources=False):
    checks={}
    def check(name,fn,required=True):
        try:
            value=fn()
            checks[name]={"status":"PASS","required":required,"detail":value}
        except Exception as exc:
            # Avoid echoing private paths, receipt content or secrets.
            checks[name]={"status":"FAIL","required":required,"detail":type(exc).__name__}
    def skipped(name,detail):
        checks[name]={"status":"NOT_RUN","required":False,"detail":detail}
    def python_check():
        if sys.version_info[:2]!=(3,13):
            raise ValueError("PYTHON_313_REQUIRED")
        return platform.python_version()
    def tk_import():
        import tkinter
        return str(tkinter.TkVersion)
    def gui_check():
        import tkinter as tk
        root=tk.Tk()
        try:
            root.withdraw()
            root.update_idletasks()
            return "Tk root constructed; full application UI NOT tested"
        finally:
            root.destroy()
    def synthetic():
        from .skill_validation_r27 import run_validation
        report=run_validation()
        if report["status"]!="PASS":
            raise ValueError("SYNTHETIC_VALIDATION_FAILED")
        return {"cases":len(report["cases"]),"reads":report["reads"],
                "dynamic_counterexample_detected":report["dynamic_counterexample_detected"],
                "scope":report["scope"]}
    def db_check():
        with TemporaryDirectory(prefix="ruiki-preflight-") as tmp:
            path=Path(tmp)/"probe.db"
            db=sqlite3.connect(path)
            try:
                db.execute("CREATE VIRTUAL TABLE probe USING fts5(body)")
                db.execute("INSERT INTO probe VALUES('ruiki')")
                if db.execute("SELECT count(*) FROM probe WHERE probe MATCH 'ruiki'").fetchone()[0]!=1:
                    raise ValueError("FTS5")
                db.commit()
            finally:
                db.close()
        return sqlite3.sqlite_version
    def check_baseline():
        from scripts.diagnose_r25 import verified_install
        model,server,layers,receipt=verified_install(Path(baseline).resolve(strict=True))
        if receipt.get("server_sha256")!=SERVER_SHA or layers!=99:
            raise ValueError("BASELINE_RUNTIME_MISMATCH")
        return {"runtime_tag":receipt["runtime_tag"],"model_sha256":receipt["model_sha256"],
                "server_sha256":receipt["server_sha256"],"requested_layers":layers,
                "actual_layers":None,"model_bytes":model.stat().st_size}
    def port():
        if not port_available(8080):
            raise ValueError("PORT_BUSY")
        return "Free at probe time only"
    check("python_313",python_check)
    check("tkinter_import",tk_import)
    check("sqlite_fts5",db_check)
    check("synthetic_transfer",synthetic)
    if gui_smoke:
        check("tk_root",gui_check)
    else:
        skipped("tk_root","Use --gui-smoke on the interactive host.")
    if verify_baseline:
        check("baseline_hashes",check_baseline,required=False)
    else:
        skipped("baseline_hashes","Use --verify-baseline; no model started.")
    check("loopback_8080",port,required=False)
    if check_resources:
        try:
            from scripts.install import resources
            res=resources()
            detail={k:res.get(k) if type(res.get(k)) is int and res[k]>=0 else None
                    for k in ("available_ram_bytes","free_vram_bytes")}
            try:
                require_resources(res)
                checks["gpu_headroom"]={"status":"PASS","required":False,"detail":detail}
            except ValueError as exc:
                detail["reason"]=str(exc)
                checks["gpu_headroom"]={"status":"FAIL","required":False,"detail":detail}
        except Exception:
            checks["gpu_headroom"]={"status":"FAIL","required":False,"detail":"RESOURCE_PROBE_FAILED"}
    else:
        skipped("gpu_headroom","Use --check-resources; no model started.")
    checks["chrome"]={"status":"PASS" if chrome_path() else "NOT_FOUND","required":False,
                      "detail":"Chrome detection only; default browser fallback not tested."}
    checks["uia_optional"]={"status":"DETECTED" if importlib.util.find_spec("pywinauto") else "NOT_FOUND",
                            "required":False,"detail":"Importability and actual UIA compatibility not verified."}
    required_ok=all(r["status"]=="PASS" for r in checks.values() if r["required"])
    return {"schema":1,"release":"R27-RC1","status":"READY_FOR_HOST_TESTS" if required_ok else "BLOCKED",
            "platform":platform.system(),"python":platform.python_version(),"logical_cpus":os.cpu_count(),
            "source_volume_free_bytes":shutil.disk_usage(ROOT).free,"checks":checks,
            "model_status":"HASH_VERIFIED_NOT_STARTED" if checks["baseline_hashes"]["status"]=="PASS" else "NOT_VERIFIED",
            "acceptance":"NOT_ASSESSED","holdout":"NOT_ACCESSED",
            "live_data_security":{"status":"BLOCKED","reason":"PLAINTEXT_LIVE_DATABASE",
                                  "encrypted_backup_is_not_live_encryption":True},
            "limitations":"No actual app workflows, inference, playback, external APIs, GPU measurement or UIA tested."}


def report(baseline,**kwargs):
    data=preflight(baseline,**kwargs)
    print(json.dumps(data,ensure_ascii=True,indent=2,allow_nan=False))
    return 0 if data["status"]=="READY_FOR_HOST_TESTS" else 1
