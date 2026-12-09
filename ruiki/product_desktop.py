"""Ruiki product candidate desktop. Tk is imported only when requested."""
from queue import Empty
from threading import Thread
from .product_bridge import InputBridge


def run_desktop(runtime):
    import tkinter as tk
    from tkinter import ttk, messagebox
    root=tk.Tk()
    root.title('Ruiki • Local assistant | Candidate')
    root.geometry('1000x720')
    root.minsize(700,500)
    bridge=InputBridge()
    pending=None
    closing=False
    panel=ttk.Frame(root,padding=16)
    panel.pack(fill='both',expand=True)
    ttk.Label(panel,text='RUIKI',font=('Segoe UI',22,'bold')).pack(anchor='w')
    ttk.Label(panel,text='Local-first • RAM-only • Chỉ dùng dữ liệu thử nghiệm, không nhập bí mật').pack(anchor='w')
    status=tk.StringVar(value='Đang mở phiên…')
    ttk.Label(panel,textvariable=status).pack(anchor='w',pady=6)
    transcript=tk.Text(panel,wrap='word',state='disabled',font=('Segoe UI',11),height=24)
    transcript.pack(fill='both',expand=True)
    line=tk.StringVar()
    row=ttk.Frame(panel)
    row.pack(fill='x',pady=8)
    entry=ttk.Entry(row,textvariable=line)
    entry.pack(side='left',fill='x',expand=True)

    def append(text):
        transcript.configure(state='normal')
        transcript.insert('end',text)
        # Retain at most 40k displayed characters, independently of core history.
        count=int((transcript.count('1.0','end-1c','chars') or (0,))[0])
        if count>40000:
            transcript.delete('1.0',f'1.0+{count-40000}c')
        transcript.see('end')
        transcript.configure(state='disabled')

    def controls():
        command=not closing and pending is not None and pending[1]=='command'
        confirm=not closing and pending is not None and pending[1]=='confirm'
        entry.configure(state='normal' if command else 'disabled')
        send.configure(state='normal' if command else 'disabled')
        yes.configure(state='normal' if confirm else 'disabled')
        no.configure(state='normal' if confirm else 'disabled')
        for b in shortcuts:
            b.configure(state='normal' if command else 'disabled')

    def submit(text,kind):
        nonlocal pending
        if closing or pending is None or pending[1]!=kind:
            return
        try:
            bridge.submit(pending,text)
        except ValueError as exc:
            messagebox.showwarning('Ruiki',str(exc),parent=root)
            return
        if kind=='command' and text.strip()=='/reset':
            transcript.configure(state='normal')
            transcript.delete('1.0','end')
            transcript.configure(state='disabled')
        append('\nBạn: '+text+'\n')
        pending=None
        line.set('')
        status.set('Đang xử lý…')
        controls()

    send=ttk.Button(row,text='Gửi',command=lambda:submit(line.get(),'command'))
    send.pack(side='left',padx=6)
    entry.bind('<Return>',lambda _:submit(line.get(),'command'))
    yes=ttk.Button(row,text='Xác nhận',command=lambda:submit('yes','confirm'))
    yes.pack(side='left')
    no=ttk.Button(row,text='Từ chối',command=lambda:submit('no','confirm'))
    no.pack(side='left',padx=4)
    quick=ttk.Frame(panel)
    quick.pack(fill='x')
    shortcuts=[]
    for title,command in [('Dữ kiện','/facts'),('Mục tiêu','/goals'),('Phạm vi','/focus'),('Kế hoạch','/plan-status'),('Bước tiếp','/plan-next'),('Đánh giá','/plan-reflect'),('Kỹ năng','/skills'),('Làm mới','/reset')]:
        def action(cmd=command):
            if cmd!='/reset' or messagebox.askyesno('Reset','Xóa hội thoại, dữ kiện, mục tiêu, kế hoạch và kỹ năng phiên trong RAM?',parent=root):
                submit(cmd,'command')
        b=ttk.Button(quick,text=title,command=action)
        b.pack(side='left',padx=(0,5))
        shortcuts.append(b)
    ttk.Label(panel,text='Ghi nhớ: … | /fact KEY = VALUE | /goal fan.temp < 35 °C | /observe fan.temp 38 °C | rpm 10 2',wraplength=900).pack(anchor='w',pady=5)

    def worker():
        try:
            runtime.run(bridge,bridge,on_input=bridge.on_input)
        except Exception:
            bridge.events.put(('output','\nPhiên bị lỗi. Đóng cửa sổ và kiểm tra model/thiết lập; không ghi dữ liệu lỗi ra đĩa.\n'))
        finally:
            bridge.close()
            bridge.events.put(('done',None))

    def poll():
        nonlocal pending
        try:
            while True:
                kind,value=bridge.events.get_nowait()
                if kind=='output':
                    append(value)
                elif kind=='input' and not closing:
                    pending=value
                    status.set('Sẵn sàng' if value[1]=='command' else 'Kiểm tra nội dung trên trước khi xác nhận')
                    controls()
                elif kind=='done':
                    pending=None
                    controls()
                    status.set('Phiên đã đóng')
        except Empty:
            pass
        root.after(50,poll)

    def close():
        nonlocal pending,closing
        if closing:
            return
        closing=True
        bridge.close()
        pending=None
        controls()
        status.set('Đang đóng phiên; không nhận thêm yêu cầu…')
        def finish():
            if thread.is_alive():
                root.after(100,finish)
            else:
                root.destroy()
        finish()

    controls()
    thread=Thread(target=worker,name='ruiki-product-session',daemon=False)
    thread.start()
    root.protocol('WM_DELETE_WINDOW',close)
    root.after(50,poll)
    try:
        root.mainloop()
    finally:
        bridge.close()
        thread.join()
