"""Controlled D01 development run using existing verified R25 installation.

Explicit local execution only. No downloads, installs, PATH changes, personal
notes, holdout, baseline writes or adoption decision.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
import subprocess
import sys
from ruiki.chat import Router
from ruiki.desktop import SERVER_SHA
from ruiki.distill_live_d01 import evaluate
from ruiki.goal_review_r27 import write_latest
from scripts.diagnose_r25 import verified_install, StartupLog, Sampler
from scripts.setup_windows import port_free, wait_ready, hash_file, MODEL_HASH
from scripts.install import resources
from scripts.verify import fingerprint, source_identity

ROOT=Path(__file__).resolve().parents[1]
PORT=18080
GIB=1024**3
REPORT_NAME="live-controlled-latest.json"
EXPERIMENT="D01-controlled-owner-development"
MAX_REPORT_BYTES=2*1024*1024


def destination(directory, baseline):
    """Fixed report name outside both source and baseline; reject unrelated files."""
    directory=Path(directory).resolve()
    baseline=Path(baseline).resolve()
    if directory.is_relative_to(ROOT.resolve()) or directory.is_relative_to(baseline):
        raise ValueError("REPORT_LOCATION")
    path=directory/REPORT_NAME
    if path.is_symlink():
        raise ValueError("REPORT_SYMLINK")
    if path.exists():
        if not path.is_file() or path.stat().st_size>MAX_REPORT_BYTES:
            raise ValueError("REPORT_EXISTING")
        try:
            old=json.loads(path.read_text(encoding="utf-8"))
        except (ValueError,OSError,UnicodeError):
            raise ValueError("REPORT_EXISTING") from None
        if type(old) is not dict or old.get("experiment")!=EXPERIMENT:
            raise ValueError("REPORT_EXISTING")
    return path


def launch_args(model,server,layers):
    if layers!=99:
        raise ValueError("BASELINE_RUNTIME_MISMATCH")
    return [str(server),"-m",str(model),"--host","127.0.0.1","--port",str(PORT),
            "-c","2048","-ngl","99","-np","1","--alias","local",
            "--jinja","--reasoning-budget","0"]


def require_resources(res):
    if type(res.get("available_ram_bytes")) is not int or res["available_ram_bytes"]<10*GIB:
        raise ValueError("LOW_AVAILABLE_RAM")
    if type(res.get("free_vram_bytes")) is not int or res["free_vram_bytes"]<5*GIB:
        raise ValueError("LOW_FREE_VRAM")


def stop_owned(process):
    """Only terminate the process object this runner created."""
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


def run(baseline, directory, repeats=2):
    if type(repeats) is not int or not 1<=repeats<=3:
        raise ValueError("PROBE_REPEATS")
    baseline=Path(baseline).resolve(strict=True)
    path=destination(directory,baseline)
    report={"experiment":EXPERIMENT,"schema":1,"status":"ERROR",
            "updated_utc":datetime.now(timezone.utc).isoformat(),
            "platform":platform.system(),"python":platform.python_version(),
            "acceptance":"NOT_ASSESSED","promotion":"NOT_AUTHORIZED",
            "holdout":"NOT_ACCESSED","source_identity":None,
            "source_stable":None,"baseline_files_stable":None,
            "model":None,"probe":None,"resources":None,"cleanup":"NOT_STARTED",
            "limitations":"Verified model and executable files, owned child process; no hostile endpoint attestation, DLL attestation, true peak memory or controlled prompt cache."}
    process=log=sampler=None
    before=model=server=None
    try:
        before=fingerprint()
        report["source_identity"]=source_identity()
        report["source_sha256"]=before
        model,server,layers,receipt=verified_install(baseline)
        if receipt.get("server_sha256")!=SERVER_SHA or layers!=99:
            raise ValueError("BASELINE_RUNTIME_MISMATCH")
        report["model"]={"model_sha256":MODEL_HASH,"server_sha256":SERVER_SHA,
                         "runtime_tag":receipt["runtime_tag"],"context":2048,
                         "gpu_layers_requested":layers,"gpu_layers_actual":None,
                         "identity":"FILES_VERIFIED_BEFORE_LAUNCH"}
        res=resources()
        report["resources"]={"pre_start":res,"ready":None,"sample_count":0,
                             "sampled_extrema":{},"samples":[]}
        require_resources(res)
        if not port_free(PORT):
            raise ValueError("PORT_BUSY")
        process=subprocess.Popen(launch_args(model,server,layers),cwd=server.parent,
                                 stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                 bufsize=0,shell=False)
        report["cleanup"]="REQUIRED"
        log=StartupLog(process.stdout)
        wait_ready(process,PORT)
        if process.poll() is not None:
            raise ValueError("SERVER_EXIT")
        sampler=Sampler(process.pid)
        report["resources"]["ready"]=sampler.sample("server_ready")
        sampler.start()
        sampler.begin()
        try:
            report["probe"]=evaluate(Router(PORT,"local",deadline=30,adaptive=True),repeats)
        finally:
            sampler.end()
        report["status"]=report["probe"]["status"]
    except (Exception,KeyboardInterrupt) as exc:
        report["status"]="ERROR"
        report["error_type"]=type(exc).__name__
        if type(exc) is ValueError and str(exc) in ("BASELINE_RUNTIME_MISMATCH","BASELINE_HASH_MISMATCH",
                "BASELINE_MODEL_OR_RUNTIME_MISMATCH","BASELINE_CONFIG","BASELINE_PATH",
                "LOW_AVAILABLE_RAM","LOW_FREE_VRAM","PORT_BUSY","SERVER_EXIT","SERVER_NOT_READY"):
            report["error_code"]=str(exc)
    finally:
        if process is not None:
            try:
                stop_owned(process)
                report["cleanup"]="OWNED_PROCESS_STOPPED"
            except Exception as exc:
                report["cleanup"]="FAILED"
                report["cleanup_error_type"]=type(exc).__name__
                report["status"]="ERROR"
        if sampler is not None:
            try:
                sampler.close()
                report["resources"].update(sample_count=sampler.total,
                                           sampled_extrema=dict(sampler.maximum),
                                           samples=list(sampler.samples),
                                           sampling_scope="whole GPU and process tree working sets; sampled, not true peak",
                                           sampler_thread_stopped=not sampler.thread.is_alive())
            except Exception as exc:
                report["resource_error_type"]=type(exc).__name__
        if log is not None:
            log.thread.join(timeout=2)
            report["model"]["gpu_layers_actual"]=log.result
            report["model"]["offload_evidence"]=list(log.evidence)
        if process is not None and process.stdout is not None:
            process.stdout.close()
        try:
            report["source_stable"]=before is not None and before==fingerprint()
            if model is not None and server is not None and report["model"] is not None:
                report["baseline_files_stable"]=(hash_file(model)==MODEL_HASH and hash_file(server)==SERVER_SHA)
        except Exception:
            report["status"]="ERROR"
        if report["status"]=="COLLECTED_COMPLETE" and not (
                report["source_stable"] and report["baseline_files_stable"]
                and report["cleanup"]=="OWNED_PROCESS_STOPPED"):
            report["status"]="INCOMPLETE_OR_FAILED"
        # Recheck the destination before publishing. No unrelated-file overwrite.
        path=destination(directory,baseline)
        if len(json.dumps(report,ensure_ascii=True,indent=2,allow_nan=False).encode("utf-8"))>MAX_REPORT_BYTES:
            raise ValueError("REPORT_LIMIT")
        write_latest(path,report)
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-local",action="store_true")
    parser.add_argument("--baseline",required=True,type=Path)
    parser.add_argument("--report-dir",required=True,type=Path)
    parser.add_argument("--repeats",type=int,choices=(1,2,3),default=2)
    args=parser.parse_args()
    if not args.run_local or sys.platform!="win32" or sys.version_info[:2]!=(3,13):
        parser.error("Explicit --run-local on Windows Python 3.13 required")
    try:
        report=run(args.baseline,args.report_dir,args.repeats)
        print(json.dumps({"status":report["status"],"acceptance":report["acceptance"],
                          "cleanup":report["cleanup"],"error_code":report.get("error_code"),
                          "report_name":REPORT_NAME}))
        return 0 if report["status"]=="COLLECTED_COMPLETE" else 1
    except (Exception,KeyboardInterrupt) as exc:
        print("Controlled probe stopped: "+type(exc).__name__,file=sys.stderr)
        return 1


if __name__=="__main__":
    raise SystemExit(main())
