"""RAEE-01: bounded Windows idle research, synthetic fixtures only.

No generated code, model calls, network, promotion, or live workspace access.
Run explicitly; one experiment per invocation, then exit.
"""
import argparse
from collections import Counter
import ctypes
from ctypes import wintypes
import json
import math
from .foreground_r28 import foreground_busy
import multiprocessing as mp
import os
from pathlib import Path
import sys
import subprocess
import shutil
import tempfile
import time

SCHEMA = "ruiki.raee.01"
MAX_REPORT_BYTES = 512 * 1024
MAX_RUN_SECONDS = 120
POLL_SECONDS = 1.0
MIN_FREE_DISK_MIB = 512


def admission_reasons(idle_seconds, cpu_percent, available_bytes, *, idle_minutes=15,
                      cpu_limit=60):
    reasons = []
    for name, value, valid, sufficient in (
        ("idle", idle_seconds, lambda x: x >= 0, lambda x: x >= idle_minutes * 60),
        ("cpu", cpu_percent, lambda x: 0 <= x <= 100, lambda x: x <= cpu_limit),
        ("ram", available_bytes, lambda x: x >= 0, lambda x: x >= 2 * 1024**3),
    ):
        if type(value) not in (int, float) or not math.isfinite(value) or not valid(value):
            reasons.append(name + "_unavailable")
        elif not sufficient(value):
            reasons.append(name + "_threshold")
    return reasons


def gpu_sample():
    executable = Path(os.environ["SystemRoot"]) / "System32" / "nvidia-smi.exe"
    data = subprocess.run(
        [str(executable), "--query-gpu=temperature.gpu,memory.free",
         "--format=csv,noheader,nounits"], capture_output=True, text=True,
        encoding="ascii", timeout=3, check=True, creationflags=subprocess.CREATE_NO_WINDOW)
    rows = [tuple(map(int, line.split(","))) for line in data.stdout.splitlines() if line.strip()]
    if not rows or any(len(row) != 2 or not 0 <= row[0] <= 150 or row[1] < 0 for row in rows):
        raise ValueError("INVALID_GPU_TELEMETRY")
    return max(row[0] for row in rows), min(row[1] for row in rows)


def eligible(idle_seconds, cpu_percent, available_bytes, *, idle_minutes=15, cpu_limit=60):
    return not admission_reasons(idle_seconds, cpu_percent, available_bytes,
                                 idle_minutes=idle_minutes, cpu_limit=cpu_limit)


def admitted(monitor, args):
    return not observe_admission(monitor, args, new_diagnostics())


def observe_admission(monitor, args, diagnostics):
    if foreground_busy():
        diagnostics["reasons"]["foreground_busy"] += 1
        return ["foreground_busy"]
    try:
        sample = monitor.sample()
    except OSError:
        diagnostics["sample_failures"] += 1
        diagnostics["reasons"]["system_telemetry_unavailable"] += 1
        return ["system_telemetry_unavailable"]
    diagnostics["samples"] += 1
    reasons = admission_reasons(*sample, idle_minutes=args.idle_minutes,
                                cpu_limit=args.cpu_percent)
    values = dict(zip(("idle_seconds", "cpu_percent", "available_ram_bytes"), sample))
    if getattr(args, "gpu_max_temp_c", None) is not None:
        try:
            temperature, free_mib = gpu_sample()
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            reasons.append("gpu_telemetry_unavailable")
        else:
            values.update(gpu_max_temperature_c=temperature, gpu_min_free_vram_mib=free_mib)
            if temperature > args.gpu_max_temp_c:
                reasons.append("gpu_temperature_threshold")
            if free_mib < args.vram_gb * 1024:
                reasons.append("gpu_vram_threshold")
    diagnostics["reasons"].update(reasons)
    for key, value in values.items():
        if type(value) in (int, float) and math.isfinite(value):
            extremes = diagnostics["extrema"].setdefault(key, {"min": value, "max": value})
            extremes["min"] = min(extremes["min"], value)
            extremes["max"] = max(extremes["max"], value)
    return reasons


def review(batch, profile):
    """Conservative proposal, not an independent or release acceptance gate."""
    cases = profile.get("cases", [])
    expected = {"one", "two", "four", "duplicate", "missing"}
    timing_ok = (len(cases) == len(expected)
                 and {c.get("id") for c in cases} == expected
                 and profile.get("pairs_per_case") == 20
                 and all(c.get("status") == "PASS"
                         and c.get("source_unchanged") is True
                         and c.get("warmups_per_arm") == 2
                         and len(c.get("pairs", [])) == 20
                         and all(p.get("oracle_pass") is True
                                 for p in c["pairs"])
                         and type(c.get("median_paired_change_percent")) in (int, float)
                         and math.isfinite(c["median_paired_change_percent"])
                         and c["median_paired_change_percent"] <= 25
                         for c in cases))
    rows = batch.get("cases", [])
    selects_ok = (batch.get("status") == "PASS"
                  and len(rows) == 6
                  and {c.get("id") for c in rows} == set(range(1, 7))
                  and all(c.get("pass") is True for c in rows)
                  and type(batch.get("candidate_selects")) is int
                  and type(batch.get("baseline_selects")) is int
                  and 0 < batch["candidate_selects"] < batch["baseline_selects"])
    return {"decision": "REVIEW_CANDIDATE" if timing_ok and selects_ok else "REJECT",
            "candidate": "existing batched snapshot implementation",
            "synthetic_selects_gate": selects_ok,
            "exploratory_latency_gate": timing_ok,
            "latency_ceiling_percent": 25,
            "independent_holdout": "NOT_RUN",
            "promotion": "NOT_AUTHORIZED"}


class LastInput(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


class MemoryStatus(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD)] + [
        (name, ctypes.c_ulonglong) for name in
        ("total_phys", "avail_phys", "total_page", "avail_page", "total_virtual",
         "avail_virtual", "avail_extended")]


class ProcessMemory(ctypes.Structure):
    _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
        (name, ctypes.c_size_t) for name in
        ("PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
         "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage",
         "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage")]


class WindowsMonitor:
    def __init__(self):
        if os.name != "nt":
            raise RuntimeError("WINDOWS_REQUIRED")
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.user = ctypes.WinDLL("user32", use_last_error=True)
        self.psapi = ctypes.WinDLL("psapi", use_last_error=True)
        self.kernel.GetTickCount64.restype = ctypes.c_ulonglong
        self.user.GetLastInputInfo.argtypes = [ctypes.POINTER(LastInput)]
        self.kernel.GlobalMemoryStatusEx.argtypes = [ctypes.POINTER(MemoryStatus)]
        self.kernel.GetSystemTimes.argtypes = [ctypes.POINTER(wintypes.FILETIME)] * 3
        self.psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE, ctypes.POINTER(ProcessMemory), wintypes.DWORD]
        self.previous = None
        self.previous_at = None
        self.last_cpu = None

    def sample(self):
        last = LastInput(ctypes.sizeof(LastInput), 0)
        memory = MemoryStatus()
        memory.dwLength = ctypes.sizeof(memory)
        idle, kernel, user = (wintypes.FILETIME() for _ in range(3))
        if not (self.user.GetLastInputInfo(ctypes.byref(last))
                and self.kernel.GlobalMemoryStatusEx(ctypes.byref(memory))
                and self.kernel.GetSystemTimes(ctypes.byref(idle),
                                               ctypes.byref(kernel), ctypes.byref(user))):
            raise OSError("TELEMETRY_UNAVAILABLE")
        def ticks(value):
            return (value.dwHighDateTime << 32) | value.dwLowDateTime
        current = (ticks(idle), ticks(kernel) + ticks(user))
        now = time.monotonic()
        if self.previous is None:
            self.previous, self.previous_at = current, now
        elif now - self.previous_at >= 0.5:
            di, dt = (a-b for a, b in zip(current, self.previous))
            self.last_cpu = 100 * (dt-di) / dt if dt > 0 and 0 <= di <= dt else None
            self.previous, self.previous_at = current, now
        elapsed = ((self.kernel.GetTickCount64() - last.dwTime) & 0xffffffff) / 1000
        # A future/ambiguous input timestamp must not grant an idle window.
        if elapsed > 24 * 3600:
            elapsed = None
        return elapsed, self.last_cpu, memory.avail_phys

    def worker_bytes(self, handle):
        info = ProcessMemory()
        info.cb = ctypes.sizeof(info)
        if not self.psapi.GetProcessMemoryInfo(handle, ctypes.byref(info), info.cb):
            raise OSError("WORKER_MEMORY_UNAVAILABLE")
        return info.WorkingSetSize


def _worker(sender, task, gate):
    try:
        if gate is not None and not gate.wait(MAX_RUN_SECONDS):
            return
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        if not kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x00004000):
            raise OSError("PRIORITY_UNAVAILABLE")
        from .goal_review_r27 import batch_experiment, profile_snapshot
        if task == "batch":
            report = {"batch": batch_experiment()}
        elif task == "profile":
            report = {"profile": profile_snapshot(samples=20)}
        elif task == "combined":
            batch = batch_experiment()
            profile = profile_snapshot(samples=20)
            report = {"batch": batch, "profile": profile, "proposal": review(batch, profile)}
        else:
            raise ValueError("UNKNOWN_TASK")
        payload = json.dumps(report, allow_nan=False).encode("utf-8")
        if len(payload) > MAX_REPORT_BYTES:
            raise ValueError("REPORT_LIMIT")
        sender.send_bytes(payload)
    except Exception as exc:
        sender.send_bytes(json.dumps({"error": type(exc).__name__}).encode("utf-8"))
    finally:
        sender.close()


def stop_reason(args, end):
    if (args.output_dir / "raee.stop").exists():
        return "STOPPED_BY_OWNER"
    if time.monotonic() >= end:
        return "CANCELED_DEADLINE"
    minimum = args.min_free_disk_mib * 1024**2
    try:
        if any(shutil.disk_usage(path).free < minimum
               for path in (args.output_dir, tempfile.gettempdir())):
            return "CANCELED_DISK"
    except OSError:
        return "CANCELED_DISK_TELEMETRY"
    return None


def run_worker(monitor, args, session_end, task="combined", diagnostics=None):
    if diagnostics is None:
        diagnostics = new_diagnostics()
    deadline = min(session_end, time.monotonic() + MAX_RUN_SECONDS)
    if reason := stop_reason(args, deadline):
        return {"status": reason}
    ctx = mp.get_context("spawn")
    receiver, sender = ctx.Pipe(duplex=False)
    gate = ctx.Event() if task != "combined" else None
    process = ctx.Process(target=_worker, args=(sender, task, gate), daemon=True)
    started = False
    job = None
    try:
        if gate is not None:
            from .raee_job_r28 import WorkerJob
            try:
                job = WorkerJob(args.cpu_percent, args.ram_gb * 1024**3)
            except OSError as exc:
                return {"status": "CANCELED_JOB_OBJECT", "winerror": exc.winerror}
        process.start()
        started = True
        sender.close()
        if job is not None:
            try:
                job.assign(process.sentinel)
            except OSError as exc:
                return {"status": "CANCELED_JOB_OBJECT", "winerror": exc.winerror}
            gate.set()
        peak_sample = 0
        while True:
            if reason := stop_reason(args, deadline):
                return {"status": reason}
            if reasons := observe_admission(monitor, args, diagnostics):
                return {"status": "CANCELED_RESOURCE_OR_ACTIVITY", "reasons": reasons}
            if process.is_alive():
                working = monitor.worker_bytes(process.sentinel)
                peak_sample = max(peak_sample, working)
                if working > args.ram_gb * 1024**3:
                    return {"status": "CANCELED_MEMORY"}
            remaining = max(0, deadline - time.monotonic())
            if receiver.poll(min(POLL_SECONDS, remaining)):
                payload = receiver.recv_bytes(MAX_REPORT_BYTES)
                result = json.loads(payload)
                if reason := stop_reason(args, deadline):
                    return {"status": reason}
                if reasons := observe_admission(monitor, args, diagnostics):
                    return {"status": "CANCELED_RESOURCE_OR_ACTIVITY", "reasons": reasons}
                if "error" in result:
                    return {"status": "WORKER_FAILED", "error": result["error"]}
                return {"status": "REVIEW_REQUIRED", "worker_peak_sample_bytes": peak_sample,
                        "evidence": result, "os_job_limits_applied": job is not None}
            if not process.is_alive():
                return {"status": "WORKER_EXITED"}
    except (OSError, EOFError, ValueError):
        return {"status": "WORKER_OR_TELEMETRY_FAILED"}
    finally:
        receiver.close()
        sender.close()
        if job is not None:
            job.close()
        if started:
            if process.is_alive():
                process.terminate()
                process.join(3)
            if process.is_alive():
                process.kill()
                process.join(3)
            if not process.is_alive():
                process.join()
                process.close()


def write_latest(path, report, *, schema=SCHEMA):
    """Replace only a recognized RAEE report in a trusted existing directory."""
    if path.is_symlink() or not path.parent.is_dir():
        raise ValueError("INVALID_REPORT_PATH")
    if path.exists():
        if not path.is_file() or path.stat().st_size > MAX_REPORT_BYTES:
            raise ValueError("UNKNOWN_REPORT")
        with path.open(encoding="utf-8") as source:
            old = json.load(source)
        if not isinstance(old, dict) or old.get("schema") != schema:
            raise ValueError("UNKNOWN_REPORT")
    payload = json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2)
    if len(payload.encode("utf-8")) > MAX_REPORT_BYTES:
        raise ValueError("REPORT_LIMIT")
    temp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False) as output:
            temp = Path(output.name)
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temp, path)
    finally:
        if temp is not None and temp.exists():
            temp.unlink()


def new_diagnostics():
    return {"samples": 0, "sample_failures": 0, "reasons": Counter(), "extrema": {}}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--idle-minutes", type=int, choices=range(1, 61), default=15)
    parser.add_argument("--cpu-percent", type=int, choices=range(10, 81), default=60)
    parser.add_argument("--ram-gb", type=int, choices=range(1, 33), default=22)
    parser.add_argument("--vram-gb", type=int, choices=range(0, 9), default=6)
    parser.add_argument("--watch-minutes", type=int, choices=range(1, 481), default=480)
    parser.add_argument("--min-free-disk-mib", type=int, default=MIN_FREE_DISK_MIB)
    parser.add_argument("--gpu-max-temp-c", type=int, choices=range(40, 96),
                        help="require NVIDIA telemetry, thermal ceiling, and VRAM headroom")
    parser.add_argument("--queue", action="store_true", help="run or resume the fixed synthetic task registry")
    parser.add_argument("--retry-budget", type=int, choices=range(3), default=1)
    parser.add_argument("--short-session", action="store_true",
                        help="use a two-minute session and one-minute native idle gate")
    parser.add_argument("--emotion", choices=("off", "semi", "on"), default="semi")
    args = parser.parse_args(argv)
    if args.short_session:
        args.idle_minutes = 1
        args.watch_minutes = 2
    if args.min_free_disk_mib < 1:
        parser.error("--min-free-disk-mib must be positive")
    if os.name != "nt":
        parser.error("Windows interactive session required")
    if not args.output_dir.is_dir() or args.output_dir.is_symlink():
        parser.error("Choose an existing dedicated, trusted report directory")
    path = args.output_dir / "raee-latest.json"
    lock = args.output_dir / "raee.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        parser.error("RAEE already running or stale lock; inspect before removing")
    os.close(fd)
    started = time.monotonic()
    saved = False
    outcome = {"status": "SUPERVISOR_FAILED"}
    try:
        end = started + args.watch_minutes * 60
        outcome = {"status": "NO_IDLE_WINDOW"}
        diagnostics = new_diagnostics()
        try:
            monitor = WindowsMonitor()
            while time.monotonic() < end:
                if reason := stop_reason(args, end):
                    if reason != "CANCELED_DEADLINE":
                        outcome = {"status": reason}
                        diagnostics["reasons"][reason] += 1
                    break
                reasons = observe_admission(monitor, args, diagnostics)
                if reasons == ["system_telemetry_unavailable"]:
                    outcome = {"status": "SUPERVISOR_FAILED", "error": reasons[0]}
                    break
                if not reasons:
                    if args.queue:
                        from .raee_queue_r28 import run_queue
                        outcome = run_queue(monitor, args, end, diagnostics)
                    else:
                        outcome = run_worker(monitor, args, end, diagnostics=diagnostics)
                    break
                time.sleep(min(POLL_SECONDS, max(0, end - time.monotonic())))
        except KeyboardInterrupt:
            outcome = {"status": "STOPPED_BY_OWNER"}
        except (OSError, ValueError, RuntimeError) as exc:
            outcome = {"status": "SUPERVISOR_FAILED", "error": type(exc).__name__}
        report = {"schema": SCHEMA, "timestamp_unix": int(time.time()),
                  "policy": {"idle_minutes": args.idle_minutes,
                             "cpu_admission_percent": args.cpu_percent,
                             "ram_sample_budget_gb": args.ram_gb,
                             "vram_requested_gb": args.vram_gb,
                             "session_budget_minutes": args.watch_minutes,
                             "minimum_free_disk_mib": args.min_free_disk_mib,
                             "gpu_used": False, "gpu_max_temperature_c": args.gpu_max_temp_c,
                             "job_limits_required_for_queue": args.queue,
                             "promotion": "NOT_AUTHORIZED"},
                  "admission_diagnostics": diagnostics,
                  **outcome}
        write_latest(path, report)
        saved = True
        print(report["status"], flush=True)
        if outcome["status"] == "STOPPED_BY_OWNER":
            return 130
        return 0 if outcome["status"] == "REVIEW_REQUIRED" else 2
    except KeyboardInterrupt:
        outcome = {"status": "STOPPED_BY_OWNER"}
        print("STOPPED_BY_OWNER", flush=True)
        return 130
    except (OSError, ValueError, RuntimeError) as exc:
        print(type(exc).__name__, file=sys.stderr)
        return 2
    finally:
        lock.unlink(missing_ok=True)
        from .raee_signoff import signoff
        message = signoff(outcome, args.emotion, saved=saved, hour=time.localtime().tm_hour,
                          elapsed=time.monotonic() - started)
        try:
            print(message, file=sys.stderr, flush=True)
        except (OSError, UnicodeError):
            pass  # Console availability must not change the exit code.


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
