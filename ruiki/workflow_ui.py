"""User-reviewed task plans, source previews and bounded file lookup."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import webbrowser
from .workflow import PlanRun, find_files, read_library, deterministic_proposal
from .planner_budget import bounded_proposal
from .conductor_r27 import route, readiness
from .desktop import open_browser, CHATGPT
from .personal import wikipedia,youtube
from .skills_r27 import SkillBook
from .result_check import check_result
from .recovery import exception_code
from .evolution_r27 import EvolutionBook
from .snapshot_r27 import snapshot_notes, eligible
from .knowledge_links_r27 import read_link_snapshot
from .context_r27 import prepare as prepare_context, ask as ask_context


def open_panel(parent, data_path, initial=""):
    import tkinter as tk
    from tkinter import ttk,filedialog,messagebox,simpledialog
    w=tk.Toplevel(parent)
    w.title("Ruiki — Trợ lý / Tác vụ")
    w.geometry("860x680")
    frame=ttk.Frame(w,padding=10)
    frame.pack(fill="both",expand=True)
    ttk.Label(frame,text="Mỗi dòng là một bước; hoặc nhập yêu cầu tự nhiên rồi bấm Tự chọn cách lập kế hoạch.").pack(anchor="w")
    editor=tk.Text(frame,height=5,wrap="word")
    editor.pack(fill="x",pady=5)
    editor.insert("1.0",initial)
    ttk.Label(frame,text="Ví dụ: tìm file ESP32 | tra wikipedia PWM | đọc ghi chú thiết bị | tìm video bài hát",wraplength=820).pack(anchor="w")
    ttk.Label(frame,text="Chuyên môn tùy chọn: @research · @local · @media · @handoff · @general. Dùng một model chung.",wraplength=820).pack(anchor="w")
    buttons=ttk.Frame(frame)
    buttons.pack(fill="x",pady=5)
    summary=tk.StringVar(value="Chưa lập kế hoạch.")
    ttk.Label(frame,textvariable=summary,wraplength=820).pack(anchor="w")
    planlist=tk.Listbox(frame,height=7,exportselection=False)
    planlist.pack(fill="x")
    ttk.Label(frame,text="Kết quả / nguồn (chưa xác minh nội dung bên ngoài)").pack(anchor="w",pady=(8,0))
    result=tk.Text(frame,height=10,wrap="word",state="disabled")
    result.pack(fill="both",expand=True)
    links=tk.Listbox(frame,height=5,exportselection=False)
    links.pack(fill="x",pady=5)
    rows=[]
    plan=[None]
    pool=ThreadPoolExecutor(max_workers=1)
    pending=[None]
    closed=[False]
    awaiting=[None]

    def output(text):
        result.configure(state="normal")
        result.delete("1.0","end")
        result.insert("1.0",str(text)[:65536])
        result.configure(state="disabled")

    def clear():
        rows.clear()
        links.delete(0,"end")
        output("")

    def render():
        p=plan[0]
        planlist.delete(0,"end")
        if p is None:
            summary.set("Chưa lập kế hoạch.")
            nextbtn.configure(state="disabled")
            pausebtn.configure(state="disabled")
            save_skill_btn.configure(state="disabled")
            observe_btn.configure(state="disabled")
            recover_btn.configure(state="disabled")
            review_btn.configure(state="disabled")
            candidate_btn.configure(state="disabled")
            snapshot_btn.configure(state="disabled")
            context_btn.configure(state="disabled")
            return
        for i,s in enumerate(p.steps):
            tag="OK" if i<p.cursor else "NEXT" if i==p.cursor and p.state=="READY" else "—"
            planlist.insert("end",f"{i+1}. [{tag}] {s.kind}: {s.value}")
        summary.set(f"{p.profile} · {p.proposal_route} · {p.state} · {p.cursor}/{len(p.steps)} bước đã báo hoàn tất · {p.elapsed_seconds:.2f}s xử lý")
        nextbtn.configure(state="normal" if p.state=="READY" and pending[0] is None else "disabled")
        pausebtn.configure(text="Tiếp tục" if p.state=="PAUSED" else "Tạm dừng",
                           state="normal" if p.state in ("READY","PAUSED") and pending[0] is None else "disabled")
        save_skill_btn.configure(state="normal" if p.state=="DONE" and p.profile=="general" and not p.pins and not p.recovered and pending[0] is None else "disabled")
        recover_btn.configure(state="normal" if pending[0] is None and p.recovery_advice() is not None else "disabled")
        observe_btn.configure(state="normal" if awaiting[0] is not None and p.state=="RUNNING" else "disabled")
        review_btn.configure(state="normal" if len(p.pins)==1 and p.state in ("DONE","STOPPED") and pending[0] is None else "disabled")
        candidate_btn.configure(state="normal" if len(p.pins)==1 and p.state=="DONE" and p.variant=="baseline" and pending[0] is None else "disabled")
        snapshot_btn.configure(state="normal" if pending[0] is None and eligible(p) else "disabled")
        context_btn.configure(state="normal" if pending[0] is None and eligible(p) else "disabled")

    def guard(fn):
        try:
            fn()
        except Exception as exc:
            messagebox.showerror("Ruiki",str(exc),parent=w)

    def busy(value):
        for b in (preview,ai,stopbtn,load_skill_btn,revoke_skill_btn,compose_btn,recover_btn):
            b.configure(state="disabled" if value else "normal")
        nextbtn.configure(state="disabled")
        pausebtn.configure(state="disabled")
        save_skill_btn.configure(state="disabled")
        review_btn.configure(state="disabled")
        candidate_btn.configure(state="disabled")
        snapshot_btn.configure(state="disabled")
        context_btn.configure(state="disabled")
        if not value:
            render()

    def async_run(fn, success, failure):
        if pending[0] is not None:
            raise ValueError("BUSY")
        busy(True)
        f=pool.submit(fn)
        pending[0]=f
        def poll():
            if closed[0]:
                return
            if not f.done():
                w.after(100,poll)
                return
            pending[0]=None
            try:
                success(f.result())
            except Exception as exc:
                failure(exc)
            finally:
                if not closed[0]:
                    busy(False)
        w.after(100,poll)

    def prepare():
        if awaiting[0] is not None:
            raise ValueError("OBSERVATION_PENDING")
        plan[0]=None
        clear()
        render()
        plan[0]=PlanRun.from_task(editor.get("1.0","end-1c"))
        render()

    def proposal():
        if awaiting[0] is not None:
            raise ValueError("OBSERVATION_PENDING")
        task=editor.get("1.0","end-1c")
        # Invalidate any old plan before attempting a new routing decision.
        plan[0]=None
        clear()
        render()
        profile,_=route(task)
        def done(proposal):
            prepared=PlanRun.from_proposal(proposal,profile)
            editor.delete("1.0","end")
            editor.insert("1.0",("@" + profile + " " if profile != "general" else "") + proposal.text)
            plan[0]=prepared
            clear()
            render()
            usage=proposal.usage or {}
            tokens=" / ".join(str(usage.get(k,"UNKNOWN")) for k in ("prompt_tokens","completion_tokens","total_tokens"))
            summary.set(f"{profile} · {proposal.route} · {proposal.model_requests} lượt model · {proposal.elapsed_seconds:.3f}s · token in/out/total: {tokens}. Kiểm tra trước khi thực hiện.")
        direct=deterministic_proposal(task)
        if direct is not None:
            done(direct)
            return
        allowed="\n".join(r["command"]+" — "+r["status"] for r in readiness(profile) if r["status"]!="MISSING_CONFIGURATION")
        if not messagebox.askokcancel("Local model","Chuyên môn: "+profile+"\nGửi yêu cầu tới model local 127.0.0.1:8080 để đề xuất kế hoạch? Không thực thi.\n\nCông cụ có thể đề xuất (chưa xác minh hoạt động):\n"+allowed,parent=w):
            return
        plan[0]=None
        clear()
        render()
        def proposal_failed(exc):
            code=str(exc) if type(exc) is ValueError and str(exc) in ("PLANNER_BUSY","PLANNER_DEADLINE","PLANNER_WORKER_FAILED") else type(exc).__name__
            output("Không lập được kế hoạch: "+code+". Không tự thử lại.")
        async_run(lambda:bounded_proposal(task),done,proposal_failed)

    def finish(text,success=True,code=None):
        awaiting[0]=None
        p=plan[0]
        p.finish(success,text,failure_code=code)
        recommendation=p.recovery_advice()
        output(text+("\n\nKhắc phục: "+recommendation.instruction if recommendation else ""))
        render()

    def failed(exc):
        # Do not put provider exception messages or API keys in diagnostic output.
        code=exception_code(exc)
        finish("Lỗi: "+code,False,code)

    def show_rows(items):
        rows.extend(items)
        for row in items:
            links.insert("end",row["title"][:200])
        return "\n\n".join(row["title"]+"\n"+row.get("summary","")+"\n"+row.get("url","") for row in items) or "Không có kết quả."

    def run_next():
        p=plan[0]
        if p is None or p.state!="READY" or pending[0] is not None:
            return
        p.check_binding()
        cursor=p.cursor
        s=p.steps[cursor]
        directory=None
        if s.kind=="files":
            directory=filedialog.askdirectory(parent=w,title="Chọn thư mục tìm tên file (không đọc nội dung)")
            if not directory:
                return
        if not messagebox.askokcancel("Xác nhận bước",s.kind+": "+s.value+("\nThư mục: "+directory if directory else ""),parent=w):
            return
        if plan[0] is not p or p.state!="READY" or p.cursor!=cursor or pending[0] is not None:
            raise ValueError("PLAN_CHANGED")
        p.check_binding()
        if p.pins:
            try:
                with SkillBook(skillpath) as book:
                    book.check_pins(p)
            except Exception:
                p.stop()
                render()
                raise
        if p.begin()!=s:
            raise ValueError("PLAN_CHANGED")
        clear()
        render()
        try:
            if s.kind=="open":
                awaiting[0]=open_browser(s.value)
                output(awaiting[0]+"\nQuan sát trang đã mở, rồi bấm Xác nhận kết quả.")
                render()
            elif s.kind=="ask":
                w.clipboard_clear()
                w.clipboard_append(s.value)
                w.update_idletasks()
                awaiting[0]=open_browser(CHATGPT)+" Câu hỏi đã copy; tự dán và gửi."
                output(awaiting[0]+"\nKiểm tra câu hỏi đã chuẩn bị và trang đích, rồi bấm Xác nhận kết quả.")
                render()
            elif s.kind in ("note","notes"):
                def memory_done(value):
                    check=check_result(s,value)
                    if not check.ok:
                        finish(check.label+": "+check.detail,False,check.label)
                        return
                    if s.kind=="note":
                        if value is None:
                            finish("UNKNOWN: không có ghi chú hiện hành.")
                        else:
                            finish(value["body"]+"\n\nNguồn: "+value["source"]+"\nSHA-256: "+value["digest"]+"\nGhi nhận: "+value["recorded"])
                    else:
                        finish("\n\n".join(r["key"]+" — "+r["preview"]+"\nNguồn: "+r["source"] for r in value) or "Không có kết quả.")
                async_run(lambda:read_library(data_path,s),memory_done,failed)
            elif s.kind=="files":
                def files_done(value):
                    check=check_result(s,value,root=directory)
                    if not check.ok and check.label!="PARTIAL":
                        finish(check.label+": "+check.detail,False,check.label)
                        return
                    # PARTIAL has validated paths, but is not step completion.
                    text=show_rows([{"title":x,"summary":"Đường dẫn file","path":x} for x in value["paths"]])
                    finish(f"{check.label}: {check.detail}\nĐã xem {value['scanned']} mục; entry.stat={value['entry_metadata_checks']}; lỗi={value['errors']}; complete={value['complete']}\n\n"+text,
                           check.ok, None if check.ok else check.label)
                async_run(lambda:find_files(directory,s.value),files_done,failed)
            elif s.kind in ("wiki","videos"):
                def web_done(items):
                    check=check_result(s,items)
                    if not check.ok:
                        finish(check.label+": "+check.detail,False,check.label)
                        return
                    finish(check.label+": "+check.detail+"\n\n"+show_rows(items))
                async_run(lambda:wikipedia(s.value) if s.kind=="wiki" else youtube(s.value),web_done,failed)
            else:
                raise ValueError("UNKNOWN_STEP")
        except Exception as exc:
            if p.state=="RUNNING":
                failed(exc)
            else:
                raise

    def selected():
        idx=links.curselection()
        if not idx:
            return None
        return rows[idx[0]]

    def open_selected():
        row=selected()
        if not row:
            return
        if "path" in row:
            w.clipboard_clear()
            w.clipboard_append(row["path"])
            w.update_idletasks()
            summary.set("Đã copy đường dẫn. Không tự mở/chạy file.")
        elif not webbrowser.open(row["url"],new=2):
            raise ValueError("BROWSER_LAUNCH_FAILED")
        else:
            summary.set("Đã yêu cầu mở nguồn; chưa xác nhận phát/tải.")

    preview=ttk.Button(buttons,text="Lập kế hoạch",command=lambda:guard(prepare))
    preview.pack(side="left",padx=3)
    def capability_status():
        profile="general"
        text=editor.get("1.0","end-1c").strip()
        if text:
            profile,_=route(text)
        labels={"CONFIGURED_UNVERIFIED":"Có cấu hình, chưa kiểm chứng",
                "MISSING_CONFIGURATION":"Thiếu cấu hình",
                "REQUIRES_INPUT":"Cần người dùng chọn đầu vào",
                "LOCAL_UNVERIFIED":"Local, chưa kiểm tra dữ liệu",
                "EXTERNAL_UNVERIFIED":"Bên ngoài, chưa kiểm tra kết nối"}
        lines=[f"{r['command']}\n  {labels[r['status']]} — {r['detail']}" for r in readiness(profile)]
        messagebox.showinfo("Năng lực — "+profile,"Trạng thái cấu hình, không phải kết quả chạy thực tế.\n\n"+"\n\n".join(lines),parent=w)
    ttk.Button(buttons,text="Năng lực",command=lambda:guard(capability_status)).pack(side="left",padx=3)
    ai=ttk.Button(buttons,text="Tự chọn cách lập kế hoạch",command=lambda:guard(proposal))
    ai.pack(side="left",padx=3)
    nextbtn=ttk.Button(buttons,text="Thực hiện bước tiếp",command=lambda:guard(run_next),state="disabled")
    nextbtn.pack(side="left",padx=3)
    def toggle_pause():
        p=plan[0]
        if p is None or pending[0] is not None:
            return
        if p.state=="READY":
            p.pause()
        elif p.state=="PAUSED":
            if not messagebox.askyesno("Tiếp tục","Tiếp tục kế hoạch hiện tại? Mỗi bước vẫn cần xác nhận riêng.",parent=w):
                return
            if plan[0] is not p or pending[0] is not None:
                raise ValueError("PLAN_CHANGED")
            if p.pins:
                with SkillBook(skillpath) as book:
                    book.check_pins(p)
            p.resume(approved=True)
        render()
    pausebtn=ttk.Button(buttons,text="Tạm dừng",command=lambda:guard(toggle_pause),state="disabled")
    pausebtn.pack(side="left",padx=3)
    def stop():
        if awaiting[0] is not None:
            finish("Đã dừng khi chưa xác nhận kết quả.",False)
            return
        if plan[0] is not None:
            plan[0].stop()
            render()
    stopbtn=ttk.Button(buttons,text="Dừng",command=lambda:guard(stop))
    stopbtn.pack(side="left",padx=3)
    def observe():
        if awaiting[0] is None or plan[0] is None or plan[0].state!="RUNNING":
            return
        p=plan[0]
        cursor=p.cursor
        observation=awaiting[0]
        answer=messagebox.askyesnocancel("Kết quả thực tế","Bước vừa rồi đạt mục tiêu đã hiển thị? Với hỏi ChatGPT chỉ xác nhận trang mở và câu hỏi chuẩn bị đúng, không xác nhận đã gửi hay có phản hồi.",parent=w)
        if answer is not None:
            if plan[0] is not p or p.state!="RUNNING" or p.cursor!=cursor or awaiting[0]!=observation:
                raise ValueError("PLAN_CHANGED")
            finish(("OWNER_OBSERVED: " if answer else "OWNER_FAILED: ")+observation,answer)

    observe_btn=ttk.Button(buttons,text="Xác nhận kết quả",command=lambda:guard(observe),state="disabled")
    observe_btn.pack(side="left",padx=3)
    skillbar=ttk.Frame(frame)
    skillbar.pack(fill="x",pady=4)
    skillpath=Path(data_path).with_name("r27-skills.db")
    def save_skill():
        p=plan[0]
        if p is None or p.state!="DONE" or pending[0] is not None:
            raise ValueError("PLAN_NOT_COMPLETE")
        if p.profile!="general":
            raise ValueError("SKILL_PROFILE_NOT_PERSISTED")
        if not messagebox.askyesno("Xác nhận kết quả","Ông đã quan sát kết quả thực tế của TẤT CẢ bước, gồm trang/video hoặc dữ liệu cần tìm? Chỉ lưu khi đạt mục tiêu. Quy trình và tham số mẫu lưu plaintext; không lưu bí mật. Đây là xác nhận người dùng, không phải chứng minh độc lập.",parent=w):
            return
        name=simpledialog.askstring("Tên kỹ năng","Tên mới (không ghi đè)",parent=w)
        if name is None:
            return
        sample=simpledialog.askstring("Tham số","Nhập toàn bộ đối số mẫu của bước tìm file/ghi chú/Wikipedia/video cần thay thế. Để trống nếu quy trình cố định.",parent=w)
        if sample is None:
            return
        if plan[0] is not p or pending[0] is not None:
            raise ValueError("PLAN_CHANGED")
        with SkillBook(skillpath) as book:
            digest=book.save(name,p,sample=sample,observed=True)
        summary.set("Đã lưu kỹ năng xác nhận bởi người dùng · "+digest[:12])

    def select_skill(title):
        query=simpledialog.askstring(title,"Tìm tên kỹ năng (để trống để xem 20 tên đầu):",parent=w)
        if query is None:
            return None
        with SkillBook(skillpath) as book:
            names=[r["name"] for r in book.find(query)]
        if not names:
            messagebox.showinfo("Kỹ năng","Không có kỹ năng hoạt động khớp tên. Thử từ khóa khác.",parent=w)
            return None
        name=simpledialog.askstring(title,"Chọn tên chính xác (khớp tối đa 20):\n"+"\n".join(names),initialvalue=names[0] if len(names)==1 else "",parent=w)
        if name is not None and name not in names:
            raise ValueError("SKILL_NOT_IN_RESULTS")
        return name

    def load_skill():
        if awaiting[0] is not None:
            raise ValueError("OBSERVATION_PENDING")
        name=select_skill("Chọn kỹ năng")
        if name is None:
            return
        with SkillBook(skillpath) as book:
            row=book.get(name)
            manifest=book.manifest(name)
            details="Kỹ năng: "+manifest["name"]+" · "+str(manifest["steps"])+" bước\nSHA-256: "+manifest["digest"]+"\n"
            details+="\n".join(r["capability"]+" · "+r["status"]+" · bước "+", ".join(map(str,r["step_numbers"])) for r in manifest["relations"])
            details+="\n\nChỉ kiểm tra khai báo và cấu hình local, chưa xác nhận công cụ hoạt động. Không tự thực thi."
            if not messagebox.askokcancel("Điều kiện kỹ năng",details,parent=w):
                return
            value=""
            if row["sample"]:
                value=simpledialog.askstring("Tham số mới","Mẫu trước: "+row["sample"],parent=w)
                if value is None:
                    return
            replay=book.replay(name,value)
        editor.delete("1.0","end")
        editor.insert("1.0",replay.text)
        plan[0]=replay
        clear()
        render()
        summary.set("Kỹ năng đã nạp; kiểm tra và xác nhận từng bước như nhiệm vụ mới.")

    def revoke_skill():
        if awaiting[0] is not None:
            raise ValueError("OBSERVATION_PENDING")
        name=select_skill("Thu hồi kỹ năng")
        if name is not None and messagebox.askyesno("Thu hồi","Ngừng nạp lại kỹ năng "+name+"? Lịch sử vẫn còn.",parent=w):
            with SkillBook(skillpath) as book:
                book.revoke(name)
            # Invalidate any loaded plan rather than preserving a possibly revoked replay.
            plan[0]=None
            clear()
            render()

    save_skill_btn=ttk.Button(skillbar,text="Lưu kỹ năng đã đạt",command=lambda:guard(save_skill),state="disabled")
    save_skill_btn.pack(side="left",padx=3)
    load_skill_btn=ttk.Button(skillbar,text="Dùng kỹ năng",command=lambda:guard(load_skill))
    load_skill_btn.pack(side="left",padx=3)
    revoke_skill_btn=ttk.Button(skillbar,text="Thu hồi kỹ năng",command=lambda:guard(revoke_skill))
    revoke_skill_btn.pack(side="left",padx=3)
    def compose_skills():
        if awaiting[0] is not None:
            raise ValueError("OBSERVATION_PENDING")
        bindings=[]
        for index in range(3):
            name=select_skill("Kỹ năng "+str(index+1)+" (Hủy sau 2 mục để ghép)")
            if name is None:
                if len(bindings)>=2:
                    break
                return
            with SkillBook(skillpath) as book:
                row=book.get(name)
            value=""
            if row["sample"]:
                value=simpledialog.askstring("Tham số",name+" — mẫu: "+row["sample"],parent=w)
                if value is None:
                    return
            bindings.append((name,value))
        with SkillBook(skillpath) as book:
            combined=book.compose(bindings)
        editor.delete("1.0","end")
        editor.insert("1.0",combined.text)
        plan[0]=combined
        clear()
        render()
        summary.set("Đã ghép kỹ năng; kiểm tra hiệu lực trước mỗi bước. Không tự lưu thành kỹ năng độc lập.")
    compose_btn=ttk.Button(skillbar,text="Ghép kỹ năng",command=lambda:guard(compose_skills))
    compose_btn.pack(side="left",padx=3)
    def recover():
        p=plan[0]
        if p is None or pending[0] is not None:
            return
        recommendation=p.recovery_advice()
        if recommendation is None:
            raise ValueError("RECOVERY_DENIED")
        if not messagebox.askyesno("Khắc phục",recommendation.instruction+"\n\nCho phép chuẩn bị lại đúng bước lỗi? Bước vẫn cần xác nhận riêng; các bước thành công không chạy lại.",parent=w):
            return
        if p.pins:
            with SkillBook(skillpath) as book:
                book.check_pins(p)
        p.recover(approved=True)
        render()
        output("Đã chuẩn bị thử lại bước lỗi. Bấm Thực hiện bước tiếp. Lịch sử lần thử trước được giữ trong phiên.")
    recover_btn=ttk.Button(skillbar,text="Khắc phục lỗi",command=lambda:guard(recover),state="disabled")
    recover_btn.pack(side="left",padx=3)
    def show_attempts():
        p=plan[0]
        if p is None:
            return
        details=["Bước / loại / kết quả / mã lỗi / thời gian xử lý"]
        for index,kind,ok,code,elapsed in p.attempt_log:
            details.append(f"{index+1} · {kind} · {'OK' if ok else 'FAIL'} · {code or '—'} · {elapsed:.2f}s")
        details.append(f"Đã dùng {len(p.recovered)}/2 lần phục hồi; thời gian xử lý gồm cả thời gian chờ quan sát.")
        messagebox.showinfo("Lịch sử lần thử", "\n".join(details),parent=w)
    ttk.Button(skillbar,text="Lịch sử thử",command=lambda:guard(show_attempts)).pack(side="left",padx=3)
    evolutionbar=ttk.Frame(frame)
    evolutionbar.pack(fill="x",pady=3)
    def review_skill():
        p=plan[0]
        if p is None or len(p.pins)!=1 or p.state not in ("DONE","STOPPED") or pending[0] is not None:
            raise ValueError("REVIEW_FINISHED_SINGLE_SKILL")
        answer=messagebox.askyesnocancel("Đánh giá kỹ năng","Kết quả thực tế có đạt toàn bộ mục tiêu? Yes=PASS, No=FAIL, Cancel=không lưu. Chỉ lưu metadata, thời gian và hash kế hoạch; không lưu nội dung kết quả.",parent=w)
        if answer is None:
            return
        with EvolutionBook(skillpath) as book:
            book.record(p,"PASS" if answer else "FAIL")
        summary.set("Đã ghi đánh giá người dùng cho phiên bản "+p.variant)

    def skill_stats():
        name=select_skill("Thống kê kỹ năng")
        if name is None:
            return
        with EvolutionBook(skillpath) as book:
            stats=book.stats(name)
        lines=["Thống kê mô tả; không phải đối chứng ghép cặp."]
        for variant,r in stats.items():
            latency="—" if r["median_pass_seconds"] is None else f"{r['median_pass_seconds']:.2f}s"
            lines.append(f"{variant}: {r['count']} lượt · PASS {r['pass']} · FAIL {r['fail']} · UNKNOWN {r['unknown']} · {r['failed_attempts']} bước lỗi · {r['recoveries']} phục hồi · trung vị PASS {latency}")
        messagebox.showinfo("Thống kê", "\n\n".join(lines),parent=w)

    def try_candidate():
        p=plan[0]
        if p is None or pending[0] is not None or awaiting[0] is not None:
            return
        with EvolutionBook(skillpath) as book:
            candidate=book.review_candidate(p)
        if candidate is None:
            messagebox.showinfo("Cải tiến","Không phát hiện truy xuất ghi chú local lặp liền kề. Không tự sửa.",parent=w)
            return
        if not messagebox.askyesno("Thử ứng viên",f"Bỏ {len(p.steps)-len(candidate.steps)} lượt đọc ghi chú lặp liền kề? Đây chỉ là giả thuyết; có thể sai nếu dữ liệu thay đổi hoặc cần hai lần quan sát. Giữ kỹ năng gốc.\n\n{candidate.text}",parent=w):
            return
        editor.delete("1.0","end")
        editor.insert("1.0",candidate.text)
        plan[0]=candidate
        clear()
        render()
        summary.set("Ứng viên thử nghiệm; từng bước vẫn cần xác nhận. Không thay thế kỹ năng gốc.")

    review_btn=ttk.Button(evolutionbar,text="Đánh giá lượt dùng",command=lambda:guard(review_skill),state="disabled")
    review_btn.pack(side="left",padx=3)
    ttk.Button(evolutionbar,text="Thống kê kỹ năng",command=lambda:guard(skill_stats)).pack(side="left",padx=3)
    candidate_btn=ttk.Button(evolutionbar,text="Thử cải tiến",command=lambda:guard(try_candidate),state="disabled")
    candidate_btn.pack(side="left",padx=3)
    def read_snapshot():
        p=plan[0]
        if p is None or not eligible(p) or pending[0] is not None:
            raise ValueError("SNAPSHOT_EXACT_NOTES_ONLY")
        keys=list(dict.fromkeys(s.value for s in p.steps))
        if not messagebox.askyesno("Đọc snapshot local","Đọc tất cả khóa sau một lần trong cùng snapshot SQLite? Không dùng chế độ này nếu cần theo dõi thay đổi giữa các lần đọc. Không gửi nội dung ra ngoài hoặc đánh dấu kỹ năng đã hoàn thành.\n\n"+"\n".join(keys),parent=w):
            return
        if p.pins:
            with SkillBook(skillpath) as book:
                book.check_pins(p)
        def done(bundle):
            data,graph=bundle
            if p.pins:
                with SkillBook(skillpath) as book:
                    book.check_pins(p)
            # Separate result window: don't silently truncate the multi-note result.
            snap=tk.Toplevel(w)
            snap.title("Snapshot ghi chú — "+data["status"])
            snap.geometry("800x550")
            ttk.Label(snap,text=f"Đọc {data['actual_reads']}/{data['requested_reads']} lượt SQL; {data['elapsed_seconds']:.3f}s. Không xác nhận tính đúng của nội dung.").pack(anchor="w",padx=8,pady=5)
            box=tk.Text(snap,wrap="word")
            scroll=ttk.Scrollbar(snap,command=box.yview)
            box.configure(yscrollcommand=scroll.set)
            scroll.pack(side="right",fill="y")
            box.pack(side="left",fill="both",expand=True,padx=8,pady=5)
            for key,row in data["rows"].items():
                box.insert("end",key+"\n"+("UNKNOWN" if row is None else row["body"]+"\nNguồn: "+row["source"]+"\nSHA-256: "+row["digest"])+"\n\n")
            box.insert("end","\n=== Liên kết ghi chú tại thời điểm snapshot ===\n")
            box.insert("end",f"{len(graph['nodes'])} bản ghi · {len(graph['edges'])} liên kết · {graph['unresolved_occurrences']} lượt tham chiếu chưa giải quyết trong phạm vi.\n")
            box.insert("end","Chỉ là ký hiệu [[khóa]] trong văn bản, không chứng minh sự thật hay phụ thuộc. Không đọc ngoài các khóa đã chọn.\n")
            for edge in graph["edges"]:
                box.insert("end",f"{edge['from']} (r{edge['from_revision']}) → {edge['to']} (r{edge['to_revision']}) · {edge['evidence']} · span={edge['span']}\nSHA-256 nội dung nguồn: {edge['source_body_sha256']}\n")
            box.configure(state="disabled")
        async_run(lambda:read_link_snapshot(data_path,p),done,lambda e:output("Snapshot không hoàn tất: "+type(e).__name__))
    snapshot_btn=ttk.Button(evolutionbar,text="Đọc snapshot local",command=lambda:guard(read_snapshot),state="disabled")
    snapshot_btn.pack(side="left",padx=3)

    def context_question():
        p=plan[0]
        if p is None or pending[0] is not None or not eligible(p):
            raise ValueError("CONTEXT_EXACT_NOTES_ONLY")
        query=simpledialog.askstring("Hỏi model local","Nhập câu hỏi về các khóa ghi chú trong kế hoạch. Không dùng lịch sử hội thoại.",parent=w)
        if query is None:
            return
        keys=list(dict.fromkeys(s.value for s in p.steps))
        if not messagebox.askyesno("Đọc ghi chú","Đọc các khóa này để tạo bản xem trước? Chưa gửi tới model.\n\n"+"\n".join(keys),parent=w):
            return
        # Small bounded read. Approval covers the exact full JSON envelope.
        pack=prepare_context(data_path,skillpath,p,query)
        import json
        preview=json.dumps(json.loads(pack.memory),ensure_ascii=False,indent=2)
        dialog=tk.Toplevel(w)
        dialog.title("Xem trước context local")
        dialog.geometry("760x560")
        dialog.transient(w)
        dialog.grab_set()
        accepted=[False]
        ttk.Label(dialog,text=f"{len(pack.memory)}/2048 byte context · bỏ {pack.duplicate_bytes} byte trùng · {len(pack.keys)} khóa · {pack.sql_selects} SELECT đọc ghi chú.\nGửi toàn bộ dữ liệu dưới đây đến model loopback 127.0.0.1:8080. Không dùng internet.").pack(anchor="w",padx=8,pady=6)
        previewbox=tk.Text(dialog,wrap="word")
        scrollbar=ttk.Scrollbar(dialog,command=previewbox.yview)
        previewbox.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right",fill="y")
        previewbox.pack(fill="both",expand=True,padx=8,pady=5)
        previewbox.insert("1.0","Câu hỏi:\n"+query+"\n\nContext (dữ liệu chưa kiểm chứng):\n"+preview)
        previewbox.configure(state="disabled")
        def approve():
            accepted[0]=True
            dialog.destroy()
        ttk.Button(dialog,text="Xác nhận gửi tới local model",command=approve).pack(side="left",padx=8,pady=5)
        ttk.Button(dialog,text="Hủy",command=dialog.destroy).pack(side="left",padx=8,pady=5)
        w.wait_window(dialog)
        if not accepted[0]:
            return
        if plan[0] is not p or pending[0] is not None:
            raise ValueError("CONTEXT_PLAN_CHANGED")
        def done(data):
            reply=data["reply"]
            answer=reply["text"] if reply["kind"]=="answer" else "Model từ chối trả lời."
            usage=data["usage"] or {}
            output("Phản hồi local — chưa kiểm chứng nội dung. Không thực thi công cụ.\n\n"+answer+
                   "\n\nContext SHA-256: "+data["context_sha256"]+
                   "\nToken server (in/out/total): "+ " / ".join(str(usage.get(k,"UNKNOWN")) for k in ("prompt_tokens","completion_tokens","total_tokens")))
        def failure(exc):
            code=str(exc) if type(exc) is ValueError and str(exc) in ("CONTEXT_STALE","CONTEXT_STALE_AFTER_INFERENCE","CONTEXT_MISSING_OR_REVOKED","CONTEXT_BUDGET_EXCEEDED","CONTEXT_ACTION_DENIED","PLANNER_BUSY","MODEL_DEADLINE") else type(exc).__name__
            output("Không trả lời: "+code+". Không tự gửi lại.")
        async_run(lambda:ask_context(data_path,skillpath,p,pack,approved=True),done,failure)
    context_btn=ttk.Button(evolutionbar,text="Hỏi local từ ghi chú",command=lambda:guard(context_question),state="disabled")
    context_btn.pack(side="left",padx=3)
    ttk.Button(frame,text="Mở nguồn / copy đường dẫn file đã chọn",command=lambda:guard(open_selected)).pack(anchor="w")
    def close():
        closed[0]=True
        pool.shutdown(wait=False,cancel_futures=True)
        w.destroy()
    w.protocol("WM_DELETE_WINDOW",close)
    render()
