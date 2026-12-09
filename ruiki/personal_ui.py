"""Personal library and explicit public-source lookup in desktop preview."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import webbrowser
from .personal import Library, file_text, wikipedia, youtube


def open_panel(parent, data_path):
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    path=Path(data_path)
    path.parent.mkdir(parents=True,exist_ok=True)
    library=Library(path)
    window=tk.Toplevel(parent)
    window.title("Ruiki — Kho tri thức & tra cứu")
    window.geometry("900x650")
    tabs=ttk.Notebook(window)
    tabs.pack(fill="both",expand=True,padx=8,pady=8)
    mem=ttk.Frame(tabs,padding=8)
    net=ttk.Frame(tabs,padding=8)
    tabs.add(mem,text="Bộ nhớ local")
    tabs.add(net,text="Nguồn công khai")
    key=tk.StringVar()
    query=tk.StringVar()
    status=tk.StringVar(value="Chỉ lưu khi bấm Lưu. Không ghi tự động hội thoại.")
    source=tk.StringVar(value="user")
    digest=[None]
    results=[]
    ttk.Label(mem,text="CẢNH BÁO: kho dữ liệu plaintext, chỉ dùng dữ liệu giả lập/không nhạy cảm. Thu hồi không xóa lịch sử.",wraplength=850).pack(anchor="w")
    ttk.Label(mem,text="Khóa ghi chú / tài liệu (tên cố định)").pack(anchor="w")
    ttk.Entry(mem,textvariable=key).pack(fill="x")
    body=tk.Text(mem,height=9,wrap="word",undo=True)
    body.pack(fill="both",expand=True,pady=4)
    ttk.Label(mem,textvariable=source,wraplength=850).pack(anchor="w")
    actions=ttk.Frame(mem)
    actions.pack(fill="x")

    def guard(fn):
        try:
            fn()
        except Exception as exc:
            messagebox.showerror("Ruiki",str(exc),parent=window)

    def set_body(text,src="user",hash_=None):
        body.delete("1.0","end")
        body.insert("1.0",text)
        source.set(src)
        digest[0]=hash_

    def save():
        name=key.get()
        value=body.get("1.0","end-1c")
        # Editing is a user revision, never claim unchanged file provenance.
        original=library.get(name)
        warning="Lưu nội dung vào SQLite chưa mã hóa? Chỉ dùng dữ liệu không nhạy cảm."
        if original:
            warning+=" Phiên bản cũ vẫn được giữ."
        if not messagebox.askokcancel("Xác nhận lưu plaintext",warning,parent=window):
            return
        library.put(name,value,source="user")
        source.set("user")
        digest[0]=None
        status.set("Đã lưu phiên bản người dùng. Không phải tri thức đã kiểm chứng.")

    def load_file():
        filename=filedialog.askopenfilename(parent=window,filetypes=[("UTF-8 text","*.txt *.md *.csv *.json *.py *.ino *.log")])
        if not filename:
            return
        text,src,hash_=file_text(filename)
        name=key.get().strip() or Path(filename).name
        if not messagebox.askokcancel("Nhập bản chụp tài liệu","Lưu bản sao nội dung plaintext vào kho local với khóa "+name+"? Phiên bản cũ được giữ.",parent=window):
            return
        library.put(name,text,source=src,digest=hash_)
        key.set(name)
        set_body(text,src,hash_)
        status.set("Đã nhập bản chụp; không tự đọc lại khi file nguồn thay đổi.")

    def load():
        row=library.get(key.get())
        if not row:
            set_body("")
            status.set("UNKNOWN — không có phiên bản hiện hành; ô xem trước đã xóa.")
            return
        set_body(row["body"],row["source"],row["digest"])
        status.set("Revision "+str(row["id"])+" · "+row["recorded"]+" · SHA-256 "+row["digest"])

    def revoke():
        if messagebox.askokcancel("Thu hồi","Bỏ giá trị hiện hành, giữ lịch sử? Không phục hồi bản cũ tự động.",parent=window):
            library.put(key.get(),"",revoke=True)
            set_body("")
            status.set("Đã thu hồi; trạng thái hiện hành UNKNOWN.")

    def history():
        rows=library.history(key.get())
        text="\n".join(str(r["id"])+" · "+r["recorded"]+" · "+("REVOKED" if r["revoked"] else r["source"]) for r in rows)
        h=tk.Toplevel(window)
        h.title("Lịch sử ghi chú — chỉ đọc")
        h.geometry("750x500")
        listing=tk.Listbox(h,exportselection=False,height=8)
        listing.pack(fill="x",padx=8,pady=5)
        for r in rows:
            listing.insert("end",str(r["id"])+" · "+r["recorded"]+" · "+("REVOKED" if r["revoked"] else r["source"]))
        view=tk.Text(h,wrap="word",state="disabled")
        view.pack(fill="both",expand=True,padx=8,pady=5)
        def historical(_=None):
            selected=listing.curselection()
            if not selected:
                return
            r=rows[selected[0]]
            view.configure(state="normal")
            view.delete("1.0","end")
            view.insert("1.0",("REVOKED" if r["revoked"] else r["body"])+"\n\nSHA-256: "+r["digest"]+"\nBản lịch sử, không tự phục hồi.")
            view.configure(state="disabled")
        listing.bind("<<ListboxSelect>>",historical)

    for label,fn in [("Lưu",save),("Đọc hiện hành",load),("Nhập file",load_file),("Thu hồi",revoke),("Lịch sử",history)]:
        ttk.Button(actions,text=label,command=lambda f=fn:guard(f)).pack(side="left",padx=(0,5))
    searchbar=ttk.Frame(mem)
    searchbar.pack(fill="x",pady=6)
    ttk.Entry(searchbar,textvariable=query).pack(side="left",fill="x",expand=True)
    listing=tk.Listbox(mem,height=7,exportselection=False)
    listing.pack(fill="both",expand=True)

    def search():
        results[:]=library.search(query.get())
        listing.delete(0,"end")
        for row in results:
            listing.insert("end",row["key"]+" — "+row["preview"].replace("\n"," ")[:100])
        status.set(str(len(results))+" kết quả đang hiệu lực; từ khóa literal, không dùng LLM.")

    def select(_=None):
        ix=listing.curselection()
        if ix:
            if body.get("1.0","end-1c").strip() and not messagebox.askokcancel("Đọc kết quả","Thay nội dung ô soạn thảo hiện tại?",parent=window):
                return
            key.set(results[ix[0]]["key"])
            load()

    ttk.Button(searchbar,text="Tìm FTS5",command=lambda:guard(search)).pack(side="left",padx=5)
    listing.bind("<Double-Button-1>",lambda e:guard(select))
    ttk.Label(mem,textvariable=status,wraplength=850).pack(anchor="w",pady=4)

    netquery=tk.StringVar()
    provider=tk.StringVar(value="Wikipedia VI")
    netstatus=tk.StringVar(value="Chỉ gửi từ khóa khi bấm Tra cứu. Không tự tải nội dung, không gửi bộ nhớ local.")
    netbar=ttk.Frame(net)
    netbar.pack(fill="x")
    ttk.Combobox(netbar,textvariable=provider,values=["Wikipedia VI","Wikipedia EN","YouTube API"],state="readonly",width=18).pack(side="left")
    ttk.Entry(netbar,textvariable=netquery).pack(side="left",fill="x",expand=True,padx=5)
    netlist=tk.Listbox(net,height=12,exportselection=False)
    netlist.pack(fill="both",expand=True,pady=6)
    detail=tk.Text(net,height=9,wrap="word",state="disabled")
    detail.pack(fill="both",expand=True)
    found=[]
    pool=ThreadPoolExecutor(max_workers=1)
    future=[None]

    def show(_=None):
        sel=netlist.curselection()
        if not sel:
            return
        row=found[sel[0]]
        detail.configure(state="normal")
        detail.delete("1.0","end")
        detail.insert("1.0",row["title"]+"\n"+row["summary"]+"\n\n"+row["source"]+"\n"+row["url"]+"\n\nNguồn bên ngoài, chưa kiểm chứng.")
        detail.configure(state="disabled")

    def poll():
        f=future[0]
        if not f.done():
            window.after(150,poll)
            return
        go.configure(state="normal")
        try:
            found[:]=f.result()
            netlist.delete(0,"end")
            for row in found:
                netlist.insert("end",row["title"])
            netstatus.set(str(len(found))+" kết quả. Chọn kết quả rồi bấm Mở nguồn.")
        except Exception as exc:
            found.clear()
            netlist.delete(0,"end")
            netstatus.set(str(exc))

    def lookup():
        q=netquery.get().strip()
        if not q:
            return
        p=provider.get()
        if not messagebox.askokcancel("Tra cứu công khai","Gửi từ khóa đến "+p+"?\n"+q,parent=window):
            return
        go.configure(state="disabled")
        found.clear()
        netlist.delete(0,"end")
        detail.configure(state="normal")
        detail.delete("1.0","end")
        detail.configure(state="disabled")
        netstatus.set("Đang tra cứu…")
        future[0]=pool.submit(youtube,q) if p=="YouTube API" else pool.submit(wikipedia,q,"vi" if p=="Wikipedia VI" else "en")
        window.after(150,poll)

    def open_source():
        sel=netlist.curselection()
        if not sel:
            return
        row=found[sel[0]]
        if not webbrowser.open(row["url"],new=2):
            raise ValueError("BROWSER_LAUNCH_FAILED")
        netstatus.set("Đã yêu cầu mở nguồn. Chưa xác nhận tải hoặc phát thành công.")

    go=ttk.Button(netbar,text="Tra cứu",command=lambda:guard(lookup))
    go.pack(side="left")
    netlist.bind("<<ListboxSelect>>",lambda e:guard(show))
    ttk.Button(net,text="Mở nguồn / video đã chọn",command=lambda:guard(open_source)).pack(anchor="w",pady=6)
    ttk.Label(net,textvariable=netstatus,wraplength=850).pack(anchor="w")

    def close():
        pool.shutdown(wait=False,cancel_futures=True)
        library.close()
        window.destroy()
    window.protocol("WM_DELETE_WINDOW",close)
