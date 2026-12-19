"""Development-only Windows compatibility evidence; never launches Ruiki."""
import argparse
from contextlib import closing
import importlib.util
import json
import os
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys

SCHEMA = "ruiki.wce.01"
LANG = ("vi-VN", "en-US", "ja-JP", "ko-KR", "zh-CN", "fr-FR", "de-DE")
GIB = 1024**3
MAX_REPORT = 65536
ROOT = Path(__file__).resolve().parents[1]

# Fixed source, no user data. Assembly and language inventory only;
# no focus/selection, screenshots, hotkey registration or audio device open.
NATIVE_PROBE = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$r = @{ uia = $null; ocr_languages = $null; stt_languages = $null; tts_languages = $null }
try { Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes; $r.uia = $true } catch { $r.uia = $false }
try {
    Add-Type -AssemblyName System.Runtime.WindowsRuntime
    $null = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
    $r.ocr_languages = @([Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object { $_.LanguageTag })
} catch {}
try {
    Add-Type -AssemblyName System.Speech
    $r.stt_languages = @([System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() |
        ForEach-Object { $_.Culture.Name })
} catch {}
try {
    Add-Type -AssemblyName System.Speech
    $s = [System.Speech.Synthesis.SpeechSynthesizer]::new()
    $r.tts_languages = @($s.GetInstalledVoices() | Where-Object { $_.Enabled } |
        ForEach-Object { $_.VoiceInfo.Culture.Name })
} catch {} finally { if ($s) { $s.Dispose() } }
[Console]::Write(($r | ConvertTo-Json -Depth 3 -Compress))
"""


def fts5():
    try:
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE VIRTUAL TABLE test USING fts5(body)")
            db.execute("INSERT INTO test VALUES ('ruiki')")
            return db.execute("SELECT count(*) FROM test WHERE test MATCH 'ruiki'").fetchone()[0] == 1
    except sqlite3.Error:
        return False


def symbols(library, names):
    try:
        import ctypes
        api = ctypes.WinDLL(library)
        return all(hasattr(api, name) for name in names)
    except (OSError, AttributeError):
        return False


def native_probe(exe):
    blank = dict(uia=None, ocr_languages=None, stt_languages=None, tts_languages=None)
    try:
        p = subprocess.run([str(exe), "-NoProfile", "-NoLogo", "-NonInteractive",
                            "-STA", "-Command", NATIVE_PROBE],
                           shell=False, capture_output=True, timeout=25,
                           creationflags=subprocess.CREATE_NO_WINDOW)
        if p.returncode or len(p.stdout) > MAX_REPORT:
            return blank
        data = json.loads(p.stdout.decode("utf-8-sig"))
        if type(data) is not dict:
            return blank
        blank["uia"] = data.get("uia") if type(data.get("uia")) is bool else None
        for k in ("ocr_languages", "stt_languages", "tts_languages"):
            v = data.get(k)
            if type(v) is list and all(type(x) is str for x in v):
                blank[k] = [x for x in LANG if x.casefold() in {item.casefold() for item in v}]
        return blank
    except (OSError, ValueError, subprocess.SubprocessError):
        return blank


def probe(*, gui=False, native=False, resources=False):
    windows = sys.platform == "win32"
    result = dict(schema=SCHEMA, scope="DEVELOPMENT_ONLY", system=platform.system(),
                  os_version=platform.version(), python=platform.python_version(),
                  architecture=platform.machine(), fts5=fts5(), tk=None,
                  tk_root=None, process_snapshot=None, hotkeys=None, idle_monitor=None,
                  powershell=None, uia=None, ocr_languages=None,
                  stt_languages=None, tts_languages=None, vosk_languages=None,
                  available_ram_bytes=None, free_vram_bytes=None)
    try:
        import tkinter as tk
        result["tk"] = str(tk.TkVersion)
        if gui:
            r = tk.Tk()
            try:
                r.withdraw()
                r.update_idletasks()
                result["tk_root"] = True
            finally:
                r.destroy()
    except Exception:
        if gui:
            result["tk_root"] = False
    if windows:
        result["process_snapshot"] = symbols("kernel32", ("CreateToolhelp32Snapshot",
            "Process32FirstW", "Process32NextW", "CloseHandle"))
        result["hotkeys"] = symbols("user32", ("RegisterHotKey","UnregisterHotKey",
            "PeekMessageW","GetForegroundWindow"))
        result["idle_monitor"] = symbols("user32", ("GetLastInputInfo",)) and symbols(
            "kernel32", ("GetTickCount64","GetSystemTimes","GlobalMemoryStatusEx"))
        root = os.environ.get("SystemRoot")
        exe = Path(root)/"System32/WindowsPowerShell/v1.0/powershell.exe" if root else None
        result["powershell"] = bool(exe and exe.is_file())
        if native and result["powershell"]:
            result.update(native_probe(exe))
        if native:
            try:
                installed = all(importlib.util.find_spec(x) is not None for x in ("vosk","sounddevice"))
                result["vosk_languages"] = [lang for lang in LANG if installed and
                    os.environ.get("RUIKI_VOSK_"+lang[:2].upper()) and
                    Path(os.environ["RUIKI_VOSK_"+lang[:2].upper()]).is_dir()]
            except (OSError, ImportError, ValueError):
                pass
    if resources:
        try:
            sys.path.insert(0, str(ROOT))
            from scripts.install import resources as observe
            data = observe()
            for name in ("available_ram_bytes","free_vram_bytes"):
                value = data.get(name)
                result[name] = value if type(value) is int and value >= 0 else None
        except Exception:
            pass
    return result


def architecture(value):
    if type(value) is not str or not value.strip():
        return None
    name = value.casefold().strip()
    return {"amd64":"x86_64","x64":"x86_64","aarch64":"arm64"}.get(name,name)


def python_family(value):
    if type(value) is not str:
        return None
    parts = value.split(".")
    if len(parts) < 2 or not all(p.isdecimal() for p in parts[:2]):
        return None
    return ".".join(parts[:2])


def compare(source, target, *, language="vi-VN"):
    if source.get("schema") != SCHEMA or target.get("schema") != SCHEMA or language not in LANG:
        raise ValueError("WCE_SCHEMA_OR_LANGUAGE")
    findings = {}
    def row(component, status, explanation):
        findings[component] = {"status":status, "reason":explanation, "workflow_verified":False}
    def dependency(component, keys, explanation):
        if target.get("system") != "Windows":
            row(component,"INCOMPATIBLE","Target is not Windows.")
        elif any(target.get(k) is False for k in keys):
            row(component,"INCOMPATIBLE","A required Windows capability is unavailable.")
        elif not all(target.get(k) is True for k in keys):
            row(component,"UNKNOWN","Required capability not probed.")
        else:
            row(component,"CONDITIONAL",explanation)
    py = target.get("python")
    if type(py) is not str:
        row("core","UNKNOWN","Target Python version not observed.")
    elif not py.startswith("3.13.") or target.get("fts5") is False:
        row("core","INCOMPATIBLE","Python 3.13 and SQLite FTS5 are required.")
    elif source.get("python","").startswith("3.13.") and source.get("fts5") is True and target.get("fts5") is True:
        row("core","PREDICTED_COMPATIBLE","Both hosts support the required Python/FTS5 primitives; run regressions.")
    else:
        row("core","CONDITIONAL","Source or target primitive evidence incomplete/different.")
    dependency("exclusion",("process_snapshot",),"Toolhelp symbols exist; exact application detection and behaviour not verified.")
    dependency("hotkeys",("hotkeys",),"Symbols exist; actual registration, conflicts and focus must be tested.")
    dependency("selection",("powershell","uia"),"UIA assembly loads; actual application TextPattern and privilege boundaries unverified.")
    dependency("raee",("idle_monitor",),"Idle telemetry symbols exist; actual idle window, resource limits and workload unverified.")
    if target.get("system") != "Windows":
        row("overlay","INCOMPATIBLE","Native transparent Windows overlay; fallback preview is a different capability.")
    elif not target.get("tk") or target.get("tk_root") is False:
        row("overlay","UNKNOWN" if not target.get("tk") else "INCOMPATIBLE","Tk import/root not verified or failed.")
    else:
        row("overlay","CONDITIONAL","Tk available; verify transparency, ordering, DPI and app exclusion.")
    def language_capability(component, key, description, alternate=None):
        if target.get("system") != "Windows" or target.get("powershell") is False:
            row(component,"INCOMPATIBLE","Windows PowerShell capability required.")
            return
        langs = target.get(key)
        others = target.get(alternate) if alternate else []
        if language in (langs if type(langs) is list else []) or language in (others if type(others) is list else []):
            row(component,"CONDITIONAL",description)
        elif type(langs) is list and type(others) is list:
            row(component,"INCOMPATIBLE","No detected language "+language+"; install/choose a supported language before retry.")
        else:
            row(component,"UNKNOWN","Language capability not established.")
    language_capability("ocr","ocr_languages","OCR recognizer listed; test region capture and DPI.")
    language_capability("stt","stt_languages","Native recognizer or optional Vosk directory detected; microphone access and accuracy unknown.","vosk_languages")
    language_capability("tts","tts_languages","Voice culture listed; audio playback unverified.")
    ram, vram = target.get("available_ram_bytes"), target.get("free_vram_bytes")
    if not all(type(v) is int and v >= 0 for v in (ram,vram)):
        row("owned_gpu_model","UNKNOWN","Actual free RAM/VRAM not observed.")
    elif ram < 10*GIB or vram < 5*GIB:
        row("owned_gpu_model","INCOMPATIBLE","Below pinned launcher's minimum observed headroom.")
    else:
        row("owned_gpu_model","CONDITIONAL","Minimum headroom observed; hashes, actual offload, model quality and throughput not verified.")
    sa, ta = architecture(source.get("architecture")), architecture(target.get("architecture"))
    sp, tp = python_family(source.get("python")), python_family(target.get("python"))
    return {"schema":SCHEMA,"scope":"DEVELOPMENT_ONLY","acceptance":"NOT_ASSESSED",
            "comparison":{"system_match":source.get("system")==target.get("system"),
                          "architecture_match":sa is not None and sa==ta,
                          "python_family_match":sp is not None and sp==tp,
                          "python_match":bool(source.get("python")) and source.get("python")==target.get("python"),
                          "tk_match":bool(source.get("tk")) and source.get("tk")==target.get("tk")},
            "target_language":language,"findings":findings}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--native",action="store_true",help="Windows assembly/language inventory only")
    p.add_argument("--gui",action="store_true",help="explicitly construct a Tk root (no overlay)")
    p.add_argument("--resources",action="store_true",help="read-only existing RAM/GPU resource probe")
    p.add_argument("--compare",type=Path,help="target machine's WCE JSON report")
    p.add_argument("--language",choices=LANG,default="vi-VN")
    a=p.parse_args()
    source=probe(gui=a.gui,native=a.native,resources=a.resources)
    data=source
    if a.compare:
        with a.compare.open("rb") as f:
            raw=f.read(MAX_REPORT+1)
        if len(raw)>MAX_REPORT:
            p.error("WCE_REPORT_SIZE")
        try:
            target=json.loads(raw)
            if type(target) is not dict:
                raise ValueError("WCE_REPORT_TYPE")
            data=compare(source,target,language=a.language)
        except (ValueError,TypeError,AttributeError):
            p.error("WCE_REPORT_INVALID")
    print(json.dumps(data,ensure_ascii=True,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
