"""R27 desktop preview: deterministic, user-initiated browser and code handoff."""
import argparse
from contextlib import contextmanager
import os
from pathlib import Path
import re
import socket
import errno
import time
import subprocess
import sys
from urllib.parse import parse_qs, urlencode, urlsplit
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
BASELINE = Path(r"L:\Ruiki\R25")
CHATGPT = "https://chatgpt.com/"
YOUTUBE = "https://www.youtube.com/"
GOOGLE = "https://www.google.com/search?"
SERVER_SHA = "fb6373f102b4a5ef2f5f245fdd0f550d2041d3058e9039822544a3441c03a5f2"
MAX_QUERY = 1500
MAX_CODE = 256 * 1024


def watch_url(value):
    value = value.strip()
    if len(value) > MAX_QUERY:
        raise ValueError("URL_TOO_LONG")
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", value):
        vid = value
    else:
        p = urlsplit(value)
        if p.scheme != "https" or p.username or p.password or p.port is not None:
            raise ValueError("YOUTUBE_URL_REQUIRED")
        if p.hostname in ("youtube.com", "www.youtube.com", "m.youtube.com") and p.path == "/watch":
            values = parse_qs(p.query).get("v", [])
            vid = values[0] if len(values) == 1 else ""
        elif p.hostname == "youtu.be":
            vid = p.path.removeprefix("/")
        else:
            raise ValueError("YOUTUBE_URL_REQUIRED")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
        raise ValueError("VIDEO_ID_REQUIRED")
    return YOUTUBE + "watch?" + urlencode({"v": vid})


def parse_command(text):
    """Only a small documented set of deterministic intents; never shell code."""
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= MAX_QUERY:
        raise ValueError("COMMAND_SIZE")
    text = text.strip()
    exact = {"mở youtube": YOUTUBE, "youtube": YOUTUBE,
             "mở chatgpt": CHATGPT, "chatgpt": CHATGPT,
             "mở google": "https://www.google.com/", "google": "https://www.google.com/"}
    if text.casefold() in exact:
        return "open", exact[text.casefold()]
    for pattern, action in [
        (r"(?:hỏi chatgpt|/ask)\s+(.+)", "ask"),
        (r"(?:mở video|/play)\s+(.+)", "play"),
        (r"(?:mở youtube|tìm youtube|mở nhạc|tìm nhạc|/youtube)\s+(.+)", "youtube"),
        (r"(?:tìm kiếm|tra google|tìm google|/search|tìm)\s+(.+)", "search"),
    ]:
        m = re.fullmatch(pattern, text, re.IGNORECASE)
        if m:
            value = m.group(1).strip()
            if not value:
                raise ValueError("EMPTY_QUERY")
            if action == "ask":
                return action, value
            if action == "play":
                return "open", watch_url(value)
            if action == "youtube":
                return "open", YOUTUBE + "results?" + urlencode({"search_query": value})
            return "open", GOOGLE + urlencode({"q": value})
    raise ValueError("UNKNOWN_COMMAND: use a documented command")


def chrome_path():
    if os.name != "nt":
        return None
    for key in ("LOCALAPPDATA", "PROGRAMFILES", "PROGRAMFILES(X86)"):
        value = os.environ.get(key)
        if value:
            p = Path(value) / "Google/Chrome/Application/chrome.exe"
            if p.is_file():
                return p
    return None


def open_browser(url):
    # Only the caller's fixed HTTPS URLs, or the sanitized YouTube URL.
    p = urlsplit(url)
    if p.scheme != "https" or p.hostname not in ("www.google.com", "www.youtube.com", "chatgpt.com") or p.username or p.password or p.port is not None:
        raise ValueError("BROWSER_TARGET_DENIED")
    chrome = chrome_path()
    if chrome:
        subprocess.Popen([str(chrome), url], shell=False)
        return "Đã yêu cầu Chrome mở trang (chưa xác nhận tải thành công)."
    if not webbrowser.open(url, new=2):
        raise RuntimeError("BROWSER_LAUNCH_FAILED")
    return "Đã yêu cầu trình duyệt mặc định mở trang (không tìm thấy Chrome)."


def bounded_code(text):
    if not isinstance(text, str) or not text.strip() or len(text.encode("utf-8")) > MAX_CODE or "\0" in text:
        raise ValueError("CODE_EMPTY_OR_TOO_LARGE")
    return text


def save_new_sketch(path, text):
    path = Path(path)
    text = bounded_code(text)
    if path.suffix.lower() != ".ino" or path.parent.name != path.stem:
        raise ValueError("SKETCH_FOLDER_MUST_MATCH_FILENAME")
    # Exclusive creation; never overwrite a sketch.
    with path.open("x", encoding="utf-8", newline="\n") as f:
        f.write(text)
    return path


GIB = 1024**3


def require_resources(res):
    """Minimum observed headroom for the existing pinned GPU configuration."""
    if type(res.get("available_ram_bytes")) is not int or res["available_ram_bytes"]<10*GIB:
        raise ValueError("LOW_AVAILABLE_RAM")
    if type(res.get("free_vram_bytes")) is not int or res["free_vram_bytes"]<5*GIB:
        raise ValueError("LOW_FREE_VRAM")


def port_available(port):
    """Advisory exclusive bind. Unexpected errors retain their OS error code."""
    with socket.socket() as sock:
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        try:
            sock.bind(("127.0.0.1", port))
        except OSError as exc:
            if exc.errno == errno.EADDRINUSE or getattr(exc, "winerror", None) == 10048:
                return False
            raise
    return True


def wait_for_model_port(port):
    for attempt in range(4):
        if port_available(port):
            return
        if attempt < 3:
            time.sleep(.25)
    raise ValueError("PORT_BUSY")


def stop_owned(process):
    """Only terminate the process object this runner created."""
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)


@contextmanager
def owned_model(baseline):
    """Own only the verified child process; reuse the existing pinned setup."""
    from scripts.diagnose_r25 import verified_install
    from scripts.install import resources
    from scripts.setup_windows import wait_ready
    model, server, layers, receipt = verified_install(Path(baseline).resolve(strict=True))
    if receipt.get("server_sha256") != SERVER_SHA or layers != 99:
        raise ValueError("BASELINE_RUNTIME_MISMATCH")
    require_resources(resources())
    wait_for_model_port(8080)
    args = [str(server), "-m", str(model), "--host", "127.0.0.1", "--port", "8080",
            "-c", "2048", "-ngl", "99", "-np", "1", "--alias", "local",
            "--jinja", "--reasoning-budget", "0"]
    print("Starting verified baseline files; requested GPU layers=99. Waiting for health check.", flush=True)
    process = subprocess.Popen(args, cwd=server.parent, shell=False)
    try:
        wait_ready(process,8080)
        if process.poll() is not None:
            raise ValueError("SERVER_EXIT")
        print("Loopback health check passed; model quality and actual offload not verified.", flush=True)
        yield process
    finally:
        stop_owned(process)


def start_model(baseline):
    try:
        with owned_model(baseline) as process:
            print("Ctrl+C to stop the owned model.", flush=True)
            return process.wait()
    except KeyboardInterrupt:
        return 130


def console(args):
    kw = {"cwd": ROOT, "shell": False}
    if os.name == "nt":
        kw["creationflags"] = subprocess.CREATE_NEW_CONSOLE
    return subprocess.Popen([sys.executable, "-B", *args], **kw)


def gui(baseline):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    root = tk.Tk()
    root.title("Ruiki R27 — Desktop preview")
    root.geometry("850x690")
    root.minsize(660, 520)
    panel = ttk.Frame(root, padding=12)
    panel.pack(fill="both", expand=True)
    status = tk.StringVar(value="Các công cụ web/clipboard không cần model.")
    command = tk.StringVar()
    ttk.Label(panel, text="RUIKI / Desktop", font=("Segoe UI", 18, "bold")).pack(anchor="w")
    ttk.Label(panel, text="Lệnh mẫu: mở youtube | mở nhạc <tên> | tìm kiếm <từ khóa> | hỏi chatgpt <câu hỏi>").pack(anchor="w", pady=(8, 4))
    bar = ttk.Frame(panel)
    bar.pack(fill="x")
    entry = ttk.Entry(bar, textvariable=command)
    entry.pack(side="left", fill="x", expand=True)

    def guarded(fn):
        try:
            fn()
        except Exception as exc:
            messagebox.showerror("Ruiki", str(exc), parent=root)

    def copy_text(text):
        root.clipboard_clear()
        root.clipboard_append(text)
        root.update_idletasks()

    def run_command():
        task = command.get().strip()
        if re.match(r"^(?:tìm file|/find-file|đọc ghi chú|/note|tìm ghi chú|/notes|tra wikipedia|/wiki|tìm video|/videos)\s+", task, re.I):
            workflow_tools(task)
            return
        try:
            kind, value = parse_command(task)
        except ValueError:
            workflow_tools(task)
            return
        if kind == "ask":
            if not messagebox.askokcancel("Chuẩn bị câu hỏi", "Sao chép câu hỏi vào clipboard và mở ChatGPT?\nBạn tự dán, kiểm tra và gửi.", parent=root):
                return
            copy_text(value)
            status.set(open_browser(CHATGPT) + " Dán câu hỏi bằng Ctrl+V rồi tự gửi.")
        else:
            status.set(open_browser(value))

    ttk.Button(bar, text="Thực hiện", command=lambda: guarded(run_command)).pack(side="left", padx=(6,0))
    entry.bind("<Return>", lambda _: guarded(run_command))
    quick = ttk.Frame(panel)
    quick.pack(fill="x", pady=8)
    for title, url in [("Google", "https://www.google.com/"), ("YouTube", YOUTUBE), ("ChatGPT", CHATGPT)]:
        ttk.Button(quick, text=title, command=lambda u=url: guarded(lambda: status.set(open_browser(u)))).pack(side="left", padx=(0,5))

    def choose_app():
        if os.name != "nt":
            raise ValueError("WINDOWS_ONLY")
        path = filedialog.askopenfilename(parent=root, title="Chọn ứng dụng do bạn tin cậy", filetypes=[("Windows executable", "*.exe")])
        if not path:
            return
        p = Path(path).resolve(strict=True)
        if p.suffix.lower() != ".exe" or not p.is_file():
            raise ValueError("EXE_REQUIRED")
        if messagebox.askokcancel("Mở ứng dụng", str(p), parent=root):
            subprocess.Popen([str(p)], cwd=p.parent, shell=False)
            status.set("Đã yêu cầu mở ứng dụng. Chưa xác nhận cửa sổ sẵn sàng.")

    def choose_file():
        if os.name != "nt":
            raise ValueError("WINDOWS_ONLY")
        path = filedialog.askopenfilename(parent=root, title="Chọn tài liệu")
        if not path:
            return
        p = Path(path).resolve(strict=True)
        # Only common passive document/media extensions, no scripts/shortcuts.
        if p.suffix.lower() not in {".txt",".md",".pdf",".png",".jpg",".jpeg",".wav",".mp3",".csv",".docx",".xlsx",".pptx",".ino"}:
            raise ValueError("FILE_TYPE_NOT_ALLOWED")
        if messagebox.askokcancel("Mở tài liệu", str(p), parent=root):
            os.startfile(str(p))
            status.set("Đã yêu cầu Windows mở tài liệu.")

    ttk.Button(quick, text="Mở ứng dụng…", command=lambda: guarded(choose_app)).pack(side="left", padx=(0,5))
    ttk.Button(quick, text="Mở file…", command=lambda: guarded(choose_file)).pack(side="left")
    def personal_tools():
        from .personal_ui import open_panel
        open_panel(root, ROOT/"data"/"r27-personal.db")

    ttk.Button(quick, text="Kho tri thức / Tra cứu", command=lambda: guarded(personal_tools)).pack(side="left", padx=5)
    def workflow_tools(initial=""):
        from .workflow_ui import open_panel
        open_panel(root, ROOT/"data"/"r27-personal.db", initial)

    extra = ttk.Frame(panel)
    extra.pack(fill="x", pady=(0,5))
    ttk.Button(extra, text="Trợ lý / Tác vụ", command=lambda: guarded(workflow_tools)).pack(side="left", padx=(0,6))
    ttk.Button(extra, text="Chuyển code vào ô Windows…", command=lambda: guarded(lambda: console(["-m","ruiki.native_handoff"]))).pack(side="left")
    ttk.Separator(panel).pack(fill="x", pady=8)
    ttk.Label(panel, text="Chuyển code / văn bản", font=("Segoe UI", 12, "bold")).pack(anchor="w")
    ttk.Label(panel, text="Copy đoạn cần dùng trên web → Nạp clipboard → xem/sửa → Copy → tự Ctrl+V vào đúng IDE.").pack(anchor="w")
    editor = tk.Text(panel, wrap="none", undo=True, font=("Consolas", 10))
    editor.pack(fill="both", expand=True, pady=6)

    def load_clip():
        value = bounded_code(root.clipboard_get())
        if editor.get("1.0","end-1c").strip() and not messagebox.askokcancel("Thay nội dung", "Thay nội dung trong ô xem trước?", parent=root):
            return
        editor.delete("1.0", "end")
        editor.insert("1.0", value)
        status.set("Đã nạp clipboard theo yêu cầu. Không chạy hoặc gửi code.")

    # User-armed, single clipboard handoff. No background storage or upload.
    capture = {"active": False, "generation": 0}

    def stop_capture():
        capture["active"] = False
        capture["generation"] += 1
        status.set("Đã dừng chờ clipboard.")

    def wait_clipboard():
        from time import monotonic
        if capture["active"]:
            stop_capture()
            return
        if not messagebox.askokcancel("Nhận code một lần", "Theo dõi thay đổi clipboard trong tối đa 60 giây. Không lưu hoặc gửi dữ liệu. Kiểm tra đoạn văn bản mới trước khi nạp; tránh sao chép mật khẩu trong thời gian này.", parent=root):
            return
        try:
            previous = root.clipboard_get()
        except tk.TclError:
            previous = None
        capture["generation"] += 1
        generation = capture["generation"]
        capture["active"] = True
        deadline = monotonic() + 60
        status.set("Đang chờ một thay đổi clipboard (60s). Bấm nút lần nữa để dừng.")
        def poll():
            if not capture["active"] or generation != capture["generation"]:
                return
            if monotonic() >= deadline:
                stop_capture()
                status.set("Hết thời gian chờ clipboard.")
                return
            try:
                value = root.clipboard_get()
            except tk.TclError:
                value = None
            if value is None or value == previous:
                root.after(350, poll)
                return
            stop_capture()
            try:
                value = bounded_code(value)
            except ValueError:
                status.set("Clipboard không hợp lệ hoặc vượt giới hạn. Đã dừng.")
                return
            if messagebox.askokcancel("Nạp clipboard mới", "Có văn bản mới ("+str(len(value))+" ký tự). Nạp vào ô xem trước và thay nội dung cũ? Không thực thi.", parent=root):
                editor.delete("1.0", "end")
                editor.insert("1.0", value)
                status.set("Đã nhận văn bản vào ô xem trước. Kiểm tra trước khi chuyển.")
        root.after(350, poll)

    def copy_code():
        try:
            value = editor.get("sel.first", "sel.last")
        except tk.TclError:
            value = editor.get("1.0", "end-1c")
        copy_text(bounded_code(value))
        status.set("Đã copy. Chọn đúng ô soạn thảo Codex/Arduino IDE và tự Ctrl+V; kiểm tra trước khi chạy.")

    def export_sketch():
        value = bounded_code(editor.get("1.0","end-1c"))
        path = filedialog.asksaveasfilename(parent=root, defaultextension=".ino", filetypes=[("Arduino sketch","*.ino")], title="Lưu sketch mới (thư mục trùng tên sketch)")
        if path:
            save_new_sketch(path, value)
            status.set("Đã lưu sketch mới, chưa compile/upload.")

    tools = ttk.Frame(panel)
    tools.pack(fill="x")
    for title, fn in [("Nạp clipboard",load_clip),("Chờ copy / Dừng",wait_clipboard),("Copy code",copy_code),("Lưu .ino mới",export_sketch)]:
        ttk.Button(tools,text=title,command=lambda f=fn: guarded(f)).pack(side="left",padx=(0,6))
    ttk.Separator(panel).pack(fill="x", pady=8)
    local = ttk.Frame(panel)
    local.pack(fill="x")

    def start():
        if messagebox.askokcancel("Local model", "Kiểm tra hash và chạy runtime R25 đã cài?\nKhông tải model, không thay baseline. Dừng bằng cách đóng console model.", parent=root):
            console(["-m","ruiki.desktop","--start-model","--baseline",str(baseline)])
            status.set("Đã yêu cầu khởi động model; kiểm tra console trước khi chat.")

    def chat():
        console(["-m","ruiki","shell","--model-port","8080","--adaptive","--session","--deadline","30"])
        status.set("Đã yêu cầu mở hội thoại local. Model cần sẵn sàng ở 127.0.0.1:8080.")

    ttk.Button(local,text="Khởi động model R25",command=lambda: guarded(start)).pack(side="left",padx=(0,6))
    ttk.Button(local,text="Hội thoại local",command=lambda: guarded(chat)).pack(side="left",padx=(0,6))
    ttk.Button(local,text="Tính toán offline",command=lambda: guarded(lambda: console(["-m","ruiki","shell"]))).pack(side="left")
    ttk.Label(panel,textvariable=status,wraplength=780).pack(anchor="w",pady=(8,0))
    entry.focus_set()
    root.mainloop()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline", type=Path, default=BASELINE)
    group = p.add_mutually_exclusive_group()
    group.add_argument("--start-model", action="store_true")
    group.add_argument("--command")
    group.add_argument("--preflight", action="store_true")
    p.add_argument("--verify-baseline", action="store_true", help="read and verify existing model/runtime hashes during preflight")
    p.add_argument("--gui-smoke", action="store_true", help="construct a Tk root during preflight")
    p.add_argument("--check-resources", action="store_true", help="observe RAM/VRAM headroom without starting the model")
    a = p.parse_args()
    if (a.verify_baseline or a.gui_smoke or a.check_resources) and not a.preflight:
        p.error("preflight options require --preflight")
    try:
        if a.preflight:
            from .preflight_r27 import report
            return report(a.baseline,verify_baseline=a.verify_baseline,gui_smoke=a.gui_smoke,check_resources=a.check_resources)
        if a.start_model:
            return start_model(a.baseline)
        if a.command is not None:
            kind, value = parse_command(a.command)
            if kind != "open":
                raise ValueError("ASK_REQUIRES_GUI_CLIPBOARD")
            print(open_browser(value))
            return 0
        gui(a.baseline)
        return 0
    except (ValueError, OSError, RuntimeError, ImportError) as exc:
        print("Ruiki:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
