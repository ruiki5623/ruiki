"""Session-only desktop companion. No chat input, approval or model callbacks."""
from pathlib import PureWindowsPath
import re
import sys

# Suggested basenames only. Users can edit these for different installations.
SUGGESTED = ('GenshinImpact.exe', 'YuanShen.exe', 'ZenlessZoneZero.exe',
             'Wuthering Waves.exe', 'Client-Win64-Shipping.exe')
KEY = '#ff00fe'
PANEL = '#152336'
MINT = '#80f3dc'
INK = '#132039'
ICE = '#f5f9ff'


def exclusions(text):
    """One exact Windows basename per line. Reject paths and pattern syntax."""
    names = set()
    for line in text.splitlines():
        name = line.strip()
        if not name:
            continue
        if (len(name) > 255 or not name.casefold().endswith('.exe')
                or not name[:-4].strip() or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)):
            raise ValueError('Mỗi dòng cần một tên tệp .exe, không kèm đường dẫn hay ký tự đại diện.')
        names.add(name.casefold())
        if len(names) > 64:
            raise ValueError('Tối đa 64 tên ứng dụng.')
    return frozenset(names)


def blocked_windows(names):
    """Look only at process names in a read-only snapshot. Never open processes."""
    import ctypes as ct
    from ctypes import wintypes as wt

    class Entry(ct.Structure):
        _fields_ = [('size', wt.DWORD), ('usage', wt.DWORD), ('pid', wt.DWORD),
                    ('heap', ct.c_size_t), ('module', wt.DWORD), ('threads', wt.DWORD),
                    ('parent', wt.DWORD), ('priority', wt.LONG), ('flags', wt.DWORD),
                    ('exe', wt.WCHAR * 260)]

    api = ct.WinDLL('kernel32', use_last_error=True)
    snapshot = api.CreateToolhelp32Snapshot
    snapshot.argtypes, snapshot.restype = [wt.DWORD, wt.DWORD], wt.HANDLE
    first, advance = api.Process32FirstW, api.Process32NextW
    for fn in (first, advance):
        fn.argtypes, fn.restype = [wt.HANDLE, ct.POINTER(Entry)], wt.BOOL
    close = api.CloseHandle
    close.argtypes, close.restype = [wt.HANDLE], wt.BOOL
    row = Entry()
    row.size = ct.sizeof(row)
    handle = snapshot(2, 0)  # TH32CS_SNAPPROCESS
    if handle in (None, ct.c_void_p(-1).value):
        raise ct.WinError(ct.get_last_error())
    try:
        if not first(handle, ct.byref(row)):
            raise ct.WinError(ct.get_last_error())
        while True:
            if row.exe.casefold() in names:
                return True
            if not advance(handle, ct.byref(row)):
                error = ct.get_last_error()
                if error == 18:  # ERROR_NO_MORE_FILES
                    return False
                raise ct.WinError(error)
    finally:
        close(handle)


def draw(canvas, mode, blink=False):
    """Draw Ruiki's little orbital cat entirely from Tk primitives."""
    canvas.delete('all')
    def oval(box, color, edge=INK, width=3):
        canvas.create_oval(*box, fill=color, outline=edge, width=width)

    def shape(points, color, edge=INK, width=3):
        canvas.create_polygon(*points, fill=color, outline=edge, width=width,
                              smooth=True, splinesteps=24)

    def line(points, color, width):
        canvas.create_line(*points, fill=color, width=width, smooth=True,
                           capstyle='round', joinstyle='round')

    accent = {'review': '#ffca70', 'busy': '#a8abff', 'quiet': '#b0dfff'}.get(mode, MINT)
    # Tail, body, shoulder panels and floating paws
    line((118, 151, 158, 157, 173, 134, 162, 121), INK, 17)
    line((118, 151, 158, 157, 173, 134, 162, 121), '#829cc8', 10)
    oval((153, 113, 170, 130), accent)
    shape((62, 106, 28, 154, 44, 167, 70, 144), '#cadcf3')
    shape((130, 106, 164, 154, 147, 167, 121, 144), '#cadcf3')
    oval((54, 147, 88, 178), '#a0b9dd')
    oval((104, 147, 138, 178), '#a0b9dd')
    shape((64, 103, 44, 155, 96, 174, 148, 155, 128, 103), ICE)
    shape((55, 111, 46, 140, 96, 136, 146, 140, 137, 111), accent)
    oval((85, 130, 107, 152), INK)
    line((91, 141, 96, 145, 101, 139), accent, 3)
    # Ears and helmet
    for side in (1, -1):
        def x(v):
            return 96 + side * (v - 96)
        shape((x(30), 68, x(24), 5, x(35), 5, x(81), 39), '#dae8ff')
        shape((x(37), 50, x(33), 15, x(65), 41), '#879dd4', INK, 2)
    oval((13, 66, 44, 104), accent)
    oval((148, 66, 179, 104), accent)
    shape((96, 22, 158, 27, 173, 87, 148, 122, 96, 126,
           44, 122, 19, 87, 34, 27), ICE)
    shape((96, 49, 148, 45, 160, 85, 137, 110, 96, 113,
           55, 110, 32, 85, 44, 45), '#213454')
    line((52, 64, 61, 56, 78, 55), '#435a81', 4)
    shape((85, 31, 107, 31, 96, 48), accent, INK, 2)
    for cx in (68, 124):
        if blink or mode == 'happy':
            line((cx-8, 82, cx, 82 if blink else 65, cx+8, 82), accent, 5)
        elif mode == 'busy':
            line((cx-7, 79, cx+7, 79), accent, 5)
        else:
            oval((cx-6, 68, cx+6, 89), accent, '', 0)
            oval((cx-3, 70, cx+2, 75), ICE, '', 0)
        line((cx-6, 96, cx+6, 96), '#f6afbb', 3)
    line((89, 88, 96, 84 if mode == 'quiet' else 96, 103, 88), accent, 3)
    # Compact host status, never a model response or approval control.
    oval((32, 185, 62, 213), INK, '', 0)
    oval((130, 185, 160, 213), INK, '', 0)
    canvas.create_rectangle(47, 185, 145, 213, fill=INK, outline='')
    oval((44, 195, 52, 203), accent, '', 0)
    label = {'review': 'Chờ duyệt', 'busy': 'Đang xử lý'}.get(mode, 'Mở chat')
    canvas.create_text(103, 199, text=label, font=('Segoe UI', -14, 'bold'), fill=ICE)


class Companion:
    """A separate non-transient window stays available when chat is minimized."""
    def __init__(self, root, open_chat, *, check=blocked_windows):
        import tkinter as tk
        self.root, self.open_chat, self.check = root, open_chat, check
        self.windows = sys.platform == 'win32'
        self.editor = self.window = self.timer = self.drag = None
        self.enabled = self.visible = False
        self.mode = 'ready'
        self.ticks = 0
        self.subtitle = self.caption_timer = None
        self.names = frozenset()
        self.source = '\n'.join(SUGGESTED) if self.windows else ''
        self.status = tk.StringVar(root, 'Đã tắt')
        self.button = tk.StringVar(root, 'Overlay')

    def _build(self):
        import tkinter as tk
        win = self.window = tk.Toplevel(self.root)
        win.withdraw()
        win.title('Ruiki Overlay')
        win.overrideredirect(True)
        win.attributes('-topmost', True)
        bg = KEY if self.windows else PANEL
        win.configure(background=bg)
        if self.windows:
            win.attributes('-transparentcolor', KEY)
        self.canvas = tk.Canvas(win, width=192, height=218, bg=bg,
                                highlightthickness=0, borderwidth=0, cursor='hand2')
        self.canvas.pack()
        self.canvas.bind('<ButtonPress-1>', self._down)
        self.canvas.bind('<B1-Motion>', self._move)
        self.canvas.bind('<ButtonRelease-1>', self._up)
        self.canvas.bind('<Button-3>', lambda e: self.stop())
        win.protocol('WM_DELETE_WINDOW', self.stop)
        self.place(24, self.root.winfo_screenheight()-302)

    def place(self, x, y):
        x = max(0, min(x, self.root.winfo_screenwidth()-192))
        y = max(0, min(y, self.root.winfo_screenheight()-218))
        self.window.geometry(f'192x218+{x}+{y}')

    def _down(self, e):
        self.drag = (e.x_root, e.y_root, self.window.winfo_x(), self.window.winfo_y())

    def _move(self, e):
        if self.drag:
            x, y, left, top = self.drag
            if abs(e.x_root-x)+abs(e.y_root-y) > 5:
                self.place(left+e.x_root-x, top+e.y_root-y)

    def _up(self, e):
        if self.drag and self.visible:
            x, y, *_ = self.drag
            self.drag = None
            if abs(e.x_root-x)+abs(e.y_root-y) <= 5:
                self.open_chat()

    def state(self, mode):
        if mode != self.mode:
            self.mode = mode
            if self.visible:
                draw(self.canvas, mode)

    def configure_exclusions(self, text):
        # Session policy survives toggling the companion window off.
        self.names, self.source = exclusions(text), text

    def block_reason(self):
        # A failed snapshot cannot prove that the configured applications are absent.
        try:
            return 'EXCLUDED_PROCESS' if self.names and self.check(self.names) else None
        except (OSError, AttributeError):
            return 'PROCESS_SNAPSHOT_UNAVAILABLE'

    def start(self, text):
        import tkinter as tk
        self.configure_exclusions(text)
        self.stop()
        if self.window is None:
            try:
                self._build()
            except tk.TclError:
                if self.window is not None:
                    self.window.destroy()
                    self.window = None
                self.status.set('Không tạo được cửa sổ nổi.')
                return
        self.enabled = True
        self._tick()

    def _tick(self):
        self.timer = None
        if not self.enabled:
            return
        # Check before the first map, including when an excluded game is minimized.
        block = self.block_reason()
        blocked = block is not None
        reason = ('Đang ẩn vì không đọc được danh sách tiến trình'
                  if block == 'PROCESS_SNAPSHOT_UNAVAILABLE' else
                  'Tự ẩn theo danh sách' if blocked else 'Đang hiện')
        if self.status.get() != reason:
            self.status.set(reason)
            self.button.set('Overlay · Ẩn' if blocked else 'Overlay · Bật')
        if blocked and self.visible:
            self.clear_caption()
            self.window.withdraw()
            self.visible = False
            self.drag = None
        elif not blocked and not self.visible:
            draw(self.canvas, self.mode)
            self.window.deiconify()
            self.visible = True
            self.ticks = 0
        # Blink without a busy render loop.
        self.ticks = (self.ticks + 1) % 20
        if self.visible and self.ticks in (0, 1):
            draw(self.canvas, self.mode, self.ticks == 0)
        self.timer = self.root.after(250 if self.visible and self.ticks == 0 else 1000, self._tick)

    def clear_caption(self):
        if self.caption_timer is not None:
            self.root.after_cancel(self.caption_timer)
            self.caption_timer = None
        if self.subtitle is not None:
            self.subtitle.destroy()
            self.subtitle = None

    def caption(self, text):
        import tkinter as tk
        self.clear_caption()
        if not self.visible:
            return False
        win = self.subtitle = tk.Toplevel(self.root, bg=INK)
        win.withdraw()
        win.overrideredirect(True)
        win.attributes('-topmost', True)
        width = min(720, self.root.winfo_screenwidth()-60)
        excerpt = ' '.join(text.split())
        if len(excerpt) > 230:
            excerpt = excerpt[:229]+'…'
        tk.Label(win, text='RUIKI   /   BẢN DỊCH THỬ', bg=INK, fg=MINT,
                 font=('Segoe UI', -12, 'bold'), pady=4).pack()
        tk.Label(win, text=excerpt, wraplength=width-32, bg=INK, fg=ICE,
                 font=('Segoe UI', -18), padx=16, pady=8).pack()
        win.bind('<Button-1>', lambda _: self.clear_caption())
        win.update_idletasks()
        x = (self.root.winfo_screenwidth()-win.winfo_reqwidth())//2
        y = self.root.winfo_screenheight()-win.winfo_reqheight()-75
        win.geometry(f'+{max(0,x)}+{max(0,y)}')
        win.deiconify()
        self.caption_timer = self.root.after(12000, self.clear_caption)
        return True

    def stop(self):
        self.clear_caption()
        self.enabled = self.visible = False
        self.drag = None
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer = None
        if self.window is not None:
            self.window.withdraw()
        self.status.set('Đã tắt')
        self.button.set('Overlay')

    def close(self):
        self.stop()
        if self.window is not None:
            self.window.destroy()
            self.window = None
        if self.editor is not None:
            self.editor.destroy()
            self.editor = None
        self.open_chat = None

    def settings(self):
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        if self.editor is not None:
            self.editor.lift()
            return
        dialog = self.editor = tk.Toplevel(self.root, bg='#101722')
        dialog.title('Ruiki · Overlay')
        dialog.transient(self.root)
        frame = ttk.Frame(dialog, padding=16)
        frame.pack(fill='both', expand=True)

        def dismiss():
            dialog.destroy()
            self.editor = None

        def apply():
            try:
                self.start(field.get('1.0', 'end-1c'))
            except ValueError as exc:
                messagebox.showwarning('Overlay', str(exc), parent=dialog)
                return
            if self.enabled:
                dismiss()

        def apply_list():
            try:
                self.configure_exclusions(field.get('1.0', 'end-1c'))
            except ValueError as exc:
                messagebox.showwarning('Overlay', str(exc), parent=dialog)
                return
            dismiss()

        def add():
            path = filedialog.askopenfilename(parent=dialog, filetypes=[('Ứng dụng', '*.exe')])
            if path and dialog.winfo_exists():
                field.insert('end', '\n'+PureWindowsPath(path).name)

        dialog.protocol('WM_DELETE_WINDOW', dismiss)
        ttk.Label(frame, text='Linh vật Ruiki', style='Title.TLabel').pack(anchor='w')
        ttk.Label(frame, textvariable=self.status, foreground=MINT).pack(anchor='w')
        ttk.Label(frame, text='Bấm để mở chat  ·  Kéo để di chuyển  ·  Chuột phải để tắt',
                  style='Muted.TLabel').pack(anchor='w', pady=(4, 14))
        ttk.Label(frame, text='Ứng dụng loại trừ trong phiên (mỗi dòng một tên .exe)').pack(anchor='w')
        field = tk.Text(frame, bg=PANEL, fg=ICE, insertbackground=ICE, relief='flat',
                        width=48, height=6, padx=8, pady=6, wrap='none')
        field.pack(fill='both', expand=True, pady=6)
        field.insert('1.0', self.source)
        if self.windows:
            ttk.Button(frame, text='+ Chọn ứng dụng…', command=add).pack(anchor='w')
            ttk.Button(frame, text='Áp dụng danh sách, không bật overlay',
                       command=apply_list).pack(anchor='w')
            note = ('Sau khi áp dụng, Ruiki sẽ tạm dừng nếu ứng dụng có tên khớp đang chạy '
                    'hoặc không đọc được tiến trình, kể cả khi overlay tắt. Giữ phiên RAM. Khi tiếp tục, hãy mở lại phiên dịch nếu cần. '
                    'Kiểm tra có độ trễ và chưa chứng nhận anti-cheat: hãy đóng Ruiki trước khi chơi.')
        else:
            field.configure(state='disabled')
            note = 'Bản xem thử ngoài Windows dùng nền đặc và không dò tiến trình.'
        ttk.Label(frame, text=note+' Cài đặt chỉ giữ trong phiên này.', wraplength=402,
                  justify='left', foreground='#f3be71').pack(anchor='w', pady=10)
        row = ttk.Frame(frame)
        row.pack(fill='x')
        ttk.Button(row, text='Tắt overlay', command=self.stop).pack(side='left')
        ttk.Button(row, text='Bật / Áp dụng', style='Accent.TButton', command=apply).pack(side='right')
