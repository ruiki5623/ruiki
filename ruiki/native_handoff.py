"""Optional explicit UI Automation handoff. Never uses blind keys or Enter."""
import os
from .desktop import bounded_code


def identity(control):
    elem=control.element_info.element
    rid=tuple(elem.GetRuntimeId())
    if not rid:
        raise ValueError("NO_RUNTIME_ID")
    return (int(elem.CurrentProcessId),rid)


def value_pattern(control):
    elem=control.element_info.element
    if elem.CurrentIsPassword or not elem.CurrentIsEnabled or not control.is_visible():
        raise ValueError("TARGET_DENIED")
    pattern=control.iface_value
    if pattern.CurrentIsReadOnly:
        raise ValueError("READ_ONLY")
    return pattern


def write_empty(control, expected, text):
    text=bounded_code(text)
    if identity(control)!=expected:
        raise ValueError("STALE_TARGET")
    pattern=value_pattern(control)
    if pattern.CurrentValue!="":
        raise ValueError("TARGET_NOT_EMPTY")
    pattern.SetValue(text)
    # The app may process input internally; this verifies the field, not submission.
    if identity(control)!=expected or pattern.CurrentValue!=text:
        raise ValueError("WRITE_UNVERIFIED: inspect target manually; no retry")
    return True


def main():
    import tkinter as tk
    from tkinter import ttk,messagebox
    root=tk.Tk()
    root.title("Ruiki — Chuyển code qua UI Automation")
    root.geometry("860x620")
    if os.name!="nt":
        messagebox.showerror("Ruiki","Chỉ hỗ trợ Windows.",parent=root)
        root.destroy()
        return
    try:
        from pywinauto import Desktop
    except ImportError:
        messagebox.showerror("Ruiki","Thiếu pywinauto. Dùng clipboard thủ công hoặc cài dependency tùy chọn đã duyệt.",parent=root)
        root.destroy()
        return
    ttk.Label(root,text="Copy code → nạp clipboard → chọn cửa sổ và ô Edit trống → xác nhận ghi. Không nhấn Enter.").pack(anchor="w",padx=8,pady=5)
    code=tk.Text(root,height=8,wrap="none")
    code.pack(fill="both",expand=True,padx=8)
    windows=tk.Listbox(root,height=7,exportselection=False)
    windows.pack(fill="both",expand=True,padx=8,pady=4)
    controls=tk.Listbox(root,height=6,exportselection=False)
    controls.pack(fill="both",expand=True,padx=8)
    winrows=[]
    fields=[]
    status=tk.StringVar(value="Chỉ chọn ứng dụng/ô nhập liệu ông tin cậy. Không quét nội dung ChatGPT.")
    ttk.Label(root,textvariable=status,wraplength=820).pack(anchor="w",padx=8,pady=4)

    def guard(fn):
        try:
            fn()
        except Exception as exc:
            messagebox.showerror("Ruiki",str(exc),parent=root)

    def load():
        text=bounded_code(root.clipboard_get())
        if code.get("1.0","end-1c").strip() and not messagebox.askokcancel("Nạp clipboard","Thay nội dung xem trước?",parent=root):
            return
        code.delete("1.0","end")
        code.insert("1.0",text)

    def refresh():
        windows.delete(0,"end")
        controls.delete(0,"end")
        winrows.clear()
        fields.clear()
        for w in Desktop(backend="uia").windows()[:80]:
            try:
                title=w.window_text()
                pid=w.process_id()
                if not title or pid==os.getpid() or not w.handle:
                    continue
                winrows.append((int(w.handle),pid,title))
                windows.insert("end",title[:160]+" [PID "+str(pid)+"]")
            except Exception:
                continue

    def fresh_window(record):
        handle,pid,title=record
        w=Desktop(backend="uia").window(handle=handle).wrapper_object()
        if w.process_id()!=pid or w.window_text()!=title or not w.is_visible():
            raise ValueError("WINDOW_CHANGED: refresh")
        return w

    def inspect():
        idx=windows.curselection()
        if not idx:
            return
        record=winrows[idx[0]]
        if not messagebox.askokcancel("Chọn đích","Tìm ô Edit trống trong cửa sổ:\n"+record[2],parent=root):
            return
        w=fresh_window(record)
        controls.delete(0,"end")
        fields.clear()
        for c in w.descendants(control_type="Edit")[:80]:
            try:
                token=identity(c)
                if token[0]!=record[1] or value_pattern(c).CurrentValue!="":
                    continue
                label=str(c.element_info.name or c.element_info.automation_id or "(Edit không tên)")[:150]
                fields.append((record,token,label))
                controls.insert("end",label+" | "+str(token[1])[:100])
            except Exception:
                continue
        status.set(str(len(fields))+" ô Edit trống có ValuePattern. Nếu không có, dùng clipboard thủ công.")

    def send():
        idx=controls.curselection()
        if not idx:
            return
        record,token,label=fields[idx[0]]
        text=bounded_code(code.get("1.0","end-1c"))
        if not messagebox.askokcancel("Ghi vào ô trống","Cửa sổ: "+record[2]+"\nÔ: "+label+"\n"+str(len(text))+" ký tự. Không gửi, compile hoặc upload. Xác nhận đúng ô soạn thảo.",parent=root):
            return
        w=fresh_window(record)
        matches=[]
        for c in w.descendants(control_type="Edit")[:80]:
            try:
                if identity(c)==token:
                    matches.append(c)
            except Exception:
                continue
        if len(matches)!=1:
            raise ValueError("TARGET_AMBIGUOUS_OR_GONE")
        write_empty(matches[0],token,text)
        status.set("Đã ghi và đọc lại đúng nội dung ô. Kiểm tra ứng dụng đích; chưa gửi/chạy.")

    bar=ttk.Frame(root)
    bar.pack(fill="x",padx=8,pady=6)
    for title,fn in [("Nạp clipboard",load),("Làm mới cửa sổ",refresh),("Tìm ô nhập",inspect),("Ghi vào ô đã chọn",send)]:
        ttk.Button(bar,text=title,command=lambda f=fn:guard(f)).pack(side="left",padx=3)
    root.mainloop()


if __name__=="__main__":
    main()
