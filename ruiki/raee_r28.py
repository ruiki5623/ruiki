"""RAEE-01: bounded Windows idle research, synthetic fixtures only.

No generated code, model calls, network, promotion, or live workspace access.
Run explicitly; one experiment per invocation, then exit.
"""
import argparse
import ctypes
from ctypes import wintypes
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import sys
import tempfile
import time
from .foreground_r28 import foreground_busy

SCHEMA = "ruiki.raee.01"
MAX_REPORT_BYTES = 512 * 1024
MAX_RUN_SECONDS = 120
POLL_SECONDS = 1.0


def eligible(idle_seconds, cpu_percent, available_bytes, *, idle_minutes=15,
             cpu_limit=60):
    """Admission only; missing/invalid telemetry fails closed."""
    return (all(type(x) in (int, float) and math.isfinite(x)
                for x in (idle_seconds, cpu_percent, available_bytes))
            and idle_seconds >= idle_minutes * 60
            and 0 <= cpu_percent <= cpu_limit
            and available_bytes >= 2 * 1024**3)


def admitted(monitor, args):
    return (not foreground_busy() and
            eligible(*monitor.sample(), idle_minutes=args.idle_minutes,
                     cpu_limit=args.cpu_percent))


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


def _worker(sender):
    try:
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        kernel.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        if not kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x00004000):
            raise OSError("PRIORITY_UNAVAILABLE")
        from .goal_review_r27 import batch_experiment, profile_snapshot
        batch = batch_experiment()
        profile = profile_snapshot(samples=20)
        report = {"batch": batch, "profile": profile, "proposal": review(batch, profile)}
        payload = json.dumps(report, allow_nan=False).encode("utf-8")
        if len(payload) > MAX_REPORT_BYTES:
            raise ValueError("REPORT_LIMIT")
        sender.send_bytes(payload)
    except Exception as exc:
        sender.send_bytes(json.dumps({"error": type(exc).__name__}).encode("utf-8"))
    finally:
        sender.close()


def run_worker(monitor, args):
    ctx = mp.get_context("spawn")
    receiver, sender = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_worker, args=(sender,), daemon=True)
    started = False
    try:
        process.start()
        started = True
        sender.close()
        deadline = time.monotonic() + MAX_RUN_SECONDS
        peak_sample = 0
        while time.monotonic() < deadline:
            if not admitted(monitor,args):
                return {"status": "CANCELED_RESOURCE_OR_ACTIVITY"}
            if process.is_alive():
                working = monitor.worker_bytes(process.sentinel)
                peak_sample = max(peak_sample, working)
                if working > args.ram_gb * 1024**3:
                    return {"status": "CANCELED_MEMORY"}
            if receiver.poll(POLL_SECONDS):
                payload = receiver.recv_bytes(MAX_REPORT_BYTES)
                result = json.loads(payload)
                if not admitted(monitor,args):
                    return {"status": "CANCELED_RESOURCE_OR_ACTIVITY"}
                if "error" in result:
                    return {"status": "WORKER_FAILED", "error": result["error"]}
                return {"status": "REVIEW_REQUIRED", "worker_peak_sample_bytes": peak_sample,
                        "evidence": result}
            if not process.is_alive():
                return {"status": "WORKER_EXITED"}
        return {"status": "CANCELED_DEADLINE"}
    except (OSError, EOFError, ValueError):
        return {"status": "WORKER_OR_TELEMETRY_FAILED"}
    finally:
        receiver.close()
        sender.close()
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


def write_latest(path, report):
    """Replace only a recognized RAEE report in a trusted existing directory."""
    if path.is_symlink() or not path.parent.is_dir():
        raise ValueError("INVALID_REPORT_PATH")
    if path.exists():
        if not path.is_file() or path.stat().st_size > MAX_REPORT_BYTES:
            raise ValueError("UNKNOWN_REPORT")
        with path.open(encoding="utf-8") as source:
            old = json.load(source)
        if not isinstance(old, dict) or old.get("schema") != SCHEMA:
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--idle-minutes", type=int, choices=range(1, 61), default=15)
    parser.add_argument("--cpu-percent", type=int, choices=range(10, 81), default=60)
    parser.add_argument("--ram-gb", type=int, choices=range(1, 33), default=22)
    parser.add_argument("--vram-gb", type=int, choices=range(0, 9), default=6)
    parser.add_argument("--watch-minutes", type=int, choices=range(1, 481), default=480)
    args = parser.parse_args(argv)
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
    try:
        monitor = WindowsMonitor()
        end = time.monotonic() + args.watch_minutes * 60
        outcome = {"status": "NO_IDLE_WINDOW"}
        while time.monotonic() < end:
            if admitted(monitor,args):
                outcome = run_worker(monitor, args)
                break
            time.sleep(POLL_SECONDS)
        report = {"schema": SCHEMA, "timestamp_unix": int(time.time()),
                  "policy": {"idle_minutes": args.idle_minutes,
                             "cpu_admission_percent": args.cpu_percent,
                             "ram_sample_budget_gb": args.ram_gb,
                             "vram_requested_gb": args.vram_gb,
                             "gpu_used": False, "foreground_signal": "WINDOWS_SESSION_MUTEX",
                             "thermal_gate": "NOT_IMPLEMENTED",
                             "hard_resource_cap": False,
                             "promotion": "NOT_AUTHORIZED"},
                  **outcome}
        write_latest(path, report)
        print(report["status"], flush=True)
        return 0 if outcome["status"] == "REVIEW_REQUIRED" else 2
    except KeyboardInterrupt:
        print("STOPPED_BY_OWNER", flush=True)
        return 130
    except (OSError, ValueError, RuntimeError) as exc:
        print(type(exc).__name__, file=sys.stderr)
        return 2
    finally:
        lock.unlink(missing_ok=True)


if __name__ == "__main__":
    mp.freeze_support()
    raise SystemExit(main())
