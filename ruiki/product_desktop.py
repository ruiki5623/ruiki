"""Vietnamese desktop workspace over the existing ProductRuntime.

Host snapshots drive inspectors; model text is display-only. Tk calls stay
on the main thread, SQLite and session state stay on the worker.
"""
import json
from queue import Empty
from threading import Thread
from .product_bridge import InputBridge
from .interpreter_r28 import Interpreter
from .overlay_r28 import Companion
from .emotion import needs_restraint
from .desktop import open_browser
from .music_intent_r28 import music_search

BG='#101722'
PANEL='#182333'
FIELD='#101c2b'
TEXT='#edf3fa'
MUTED='#a9b9ce'
ACCENT='#73d8c4'
WARN='#f3be71'


def display_line(line):
    """Presentation only; never use parsed text to grant authority."""
    try:
        doc=json.loads(line)
        if type(doc) is dict:
            if doc.get('mode')=='local_chat' and type(doc.get('answer')) is str:
                usage=doc.get('server_reported_usage')
                tokens=usage.get('total_tokens') if type(usage) is dict else None
                suffix=f' · {tokens} token (server báo)' if type(tokens) is int else ''
                return 'Ruiki · Chưa kiểm chứng'+suffix+'\n'+doc['answer'],'assistant'
            return json.dumps(doc,ensure_ascii=False,indent=2),'system'
    except (ValueError,RecursionError):
        pass
    if line=='Rejected: MODEL_DISABLED':
        return 'Phiên này không dùng AI. Dùng lệnh cục bộ, hoặc mở lại với model.', 'warning'
    return line,'system'


def run_desktop(runtime, *, smoke=False):
    # Collect Tk callback cycles on their owner thread before a worker can
    # trigger collection, and again after the UI frame releases its locals.
    import gc
    gc.collect()
    try:
        return _desktop_loop(runtime, smoke=smoke)
    finally:
        gc.collect()


def _desktop_loop(runtime, *, smoke=False):
    import tkinter as tk
    from tkinter import ttk, messagebox, simpledialog, filedialog
    root=tk.Tk()
    root.title('Ruiki — Không gian làm việc Local')
    width = min(1240, max(880, root.winfo_screenwidth()-32))
    height = min(790, max(500, root.winfo_screenheight()-90))
    root.geometry(f'{width}x{height}')
    root.minsize(880,500)
    root.configure(bg=BG)
    style=ttk.Style(root)
    style.theme_use('clam')
    style.configure('.',font=('Segoe UI',10),background=BG,foreground=TEXT)
    style.configure('TFrame',background=BG)
    style.configure('Panel.TFrame',background=PANEL)
    style.configure('TLabel',background=BG,foreground=TEXT)
    style.configure('Muted.TLabel',foreground=MUTED)
    style.configure('Title.TLabel',font=('Segoe UI',21,'bold'),foreground=ACCENT)
    style.configure('TButton',background=PANEL,foreground=TEXT,padding=(9,6),borderwidth=0)
    style.map('TButton',background=[('active','#29415a'),('disabled',BG)],
              foreground=[('disabled','#718198')])
    style.configure('Accent.TButton',background=ACCENT,foreground=BG,font=('Segoe UI',10,'bold'))
    style.map('Accent.TButton',background=[('active','#9be7d8'),('disabled',PANEL)],
              foreground=[('disabled',MUTED)])
    style.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',TEXT)],
              selectbackground=[('readonly',PANEL)],selectforeground=[('readonly',TEXT)])
    style.map('TCheckbutton',background=[('active',PANEL)],foreground=[('active',TEXT)])
    style.configure('TNotebook',background=BG,borderwidth=0)
    style.configure('TNotebook.Tab',background=PANEL,foreground=MUTED,padding=(10,7))
    style.map('TNotebook.Tab',background=[('selected',FIELD)],foreground=[('selected',ACCENT)])
    style.configure('Treeview',background=FIELD,fieldbackground=FIELD,foreground=TEXT,rowheight=29,borderwidth=0)
    style.configure('Treeview.Heading',background=PANEL,foreground=ACCENT,relief='flat')
    style.map('Treeview',background=[('selected','#29415a')],foreground=[('selected',TEXT)])

    bridge=InputBridge()
    pending=None
    review_preview=None
    closing=False
    last_view={}
    linebuf=''
    failed=False
    smoke_stage=0
    smoke_error=None
    handlers={}
    timers={}
    controls_list=[]

    def schedule(name, delay):
        def dispatch():
            timers.pop(name,None)
            handlers[name]()
        timers[name]=root.after(delay,dispatch)

    def cancel_timer(name):
        token=timers.pop(name,None)
        if token is not None:
            root.after_cancel(token)
    status=tk.StringVar(value='Đang khởi tạo phiên…')
    endpoint=tk.StringVar(value='Local · chưa có snapshot')
    focus=tk.StringVar(value='Phạm vi: tất cả')
    header=ttk.Frame(root,padding=(18,12))
    header.pack(fill='x')
    ttk.Label(header,text='RUIKI',style='Title.TLabel').pack(side='left')
    ttk.Label(header,text='  R28  /  LOCAL',style='Muted.TLabel').pack(side='left')
    quiet_turn=False

    paused = False
    restore_overlay = False
    previous_state = None

    def open_chat():
        if closing or paused:
            return
        if root.state() in ('withdrawn','iconic'):
            root.deiconify()
        root.lift()
        if pending is not None and pending[1]=='command':
            entry.focus_set()

    companion=Companion(root,open_chat)
    overlay_button=ttk.Button(header,textvariable=companion.button,command=companion.settings)
    overlay_button.pack(side='left',padx=14)

    def decline_paused_review():
        nonlocal pending, review_preview
        if paused and pending is not None and pending[1] == 'confirm':
            bridge.submit(pending, 'no')
            pending = review_preview = None
            set_review(None)

    def session_allowed():
        nonlocal paused, restore_overlay, previous_state
        if closing:
            return False
        if companion.windows and companion.block_reason() is not None:
            if not paused:
                paused = True
                previous_state = root.state()
                restore_overlay = companion.enabled
                if not runtime.model_disabled:
                    runtime.router.gate.pause()
                root.withdraw()
                companion.stop()
                if companion.editor is not None:
                    companion.editor.withdraw()
                interpreter.close()
                decline_paused_review()
            return False
        return not paused

    interpreter=Interpreter(root,None if runtime.model_disabled else runtime.router.translate,
                            companion,lambda: session_allowed() and pending is not None and pending[1]=='command',
                            respond=None if runtime.model_disabled else runtime.voice_reply,
                            request_scope=runtime.request_scope)
    interpreter_button=ttk.Button(header,textvariable=interpreter.title,command=interpreter.show)
    interpreter_button.pack(side='left')
    ttk.Label(header,textvariable=endpoint,style='Muted.TLabel').pack(side='right')
    ttk.Separator(root).pack(fill='x',padx=18)

    body=ttk.Panedwindow(root,orient='horizontal')
    body.pack(fill='both',expand=True,padx=16,pady=12)
    left=ttk.Frame(body,padding=(0,0,8,0))
    right=ttk.Frame(body,padding=(8,0,0,0))
    body.add(left,weight=3)
    body.add(right,weight=2)
    ttk.Label(left,text='HỘI THOẠI',font=('Segoe UI',12,'bold')).pack(anchor='w')
    ttk.Label(left,textvariable=focus,style='Muted.TLabel').pack(anchor='w',pady=(0,8))
    chatbox=ttk.Frame(left)
    chatbox.pack(fill='both',expand=True)
    transcript=tk.Text(chatbox,wrap='word',state='disabled',bg=FIELD,fg=TEXT,
                       insertbackground=TEXT,relief='flat',padx=14,pady=12,font=('Segoe UI',11),
                       height=2,width=35)
    scroll=ttk.Scrollbar(chatbox,orient='vertical',command=transcript.yview)
    transcript.configure(yscrollcommand=scroll.set)
    scroll.pack(side='right',fill='y')
    transcript.pack(side='left',fill='both',expand=True)
    transcript.tag_configure('user',foreground='#b5d1ff',spacing1=10,spacing3=8)
    transcript.tag_configure('assistant',foreground=TEXT,spacing1=10,spacing3=8)
    transcript.tag_configure('system',foreground=MUTED,font=('Consolas',10),spacing3=4)
    transcript.tag_configure('warning',foreground=WARN,spacing3=6)

    def append(text,tag='system'):
        if not text:
            return
        transcript.configure(state='normal')
        transcript.insert('end',text,tag)
        count=int((transcript.count('1.0','end-1c','chars') or (0,))[0])
        if count>40000:
            transcript.delete('1.0',f'1.0+{count-40000}c')
        transcript.see('end')
        transcript.configure(state='disabled')

    def welcome():
        # Replace only the host's initial CLI banner before the first input.
        transcript.configure(state='normal')
        transcript.delete('1.0','end')
        transcript.configure(state='disabled')
        append('Ruiki  ·  Phiên cục bộ\n','user')
        if runtime.model_disabled:
            append('AI đang tắt. Thử nhập rpm 10 2 để xem cách Ruiki tính tốc độ quạt.\n','assistant')
        else:
            append('Nhập câu hỏi để trò chuyện. Câu trả lời của AI chưa được kiểm chứng.\n','assistant')
        append('Bật linh vật trong Overlay. Chỉ dùng dữ liệu thử nghiệm. Lịch sử tạm thời sẽ mất khi đóng phiên.\n')

    def output(chunk):
        nonlocal linebuf
        linebuf+=chunk
        while '\n' in linebuf:
            line,linebuf=linebuf.split('\n',1)
            if line.strip() and line != 'ruiki>':
                text,tag=display_line(line)
                append(text+'\n',tag)

    approval=ttk.Frame(left,padding=(8,7),style='Panel.TFrame')
    approval.pack(fill='x',pady=(8,0))
    approval_text=tk.StringVar(value='Không có yêu cầu xác nhận.')
    tk.Label(approval,textvariable=approval_text,bg=PANEL,fg=WARN,anchor='w',
             wraplength=390,justify='left').pack(fill='x')
    # The actual decision controls live beside the host preview in the inspector.

    compose=ttk.Frame(left)
    compose.pack(fill='x',pady=(8,0))
    entry=tk.Text(compose,height=3,wrap='word',bg=PANEL,fg=TEXT,insertbackground=TEXT,
                  relief='flat',padx=10,pady=8,font=('Segoe UI',11),width=25)
    entry.pack(side='left',fill='x',expand=True)

    def controls():
        command=not closing and pending is not None and pending[1]=='command'
        confirm=not closing and pending is not None and pending[1]=='confirm'
        if not closing:
            mode='review' if confirm else 'busy' if not command else 'ready'
            if command and last_view.get('emotion')!='off':
                if quiet_turn or last_view.get('mood')=='concerned':
                    mode='quiet'
                elif last_view.get('emotion')=='on' and last_view.get('mood')=='cheerful':
                    mode='happy'
            companion.state(mode)
        for widget in controls_list:
            widget.configure(state='normal' if command else 'disabled')
        entry.configure(state='normal' if command else 'disabled')
        yes.configure(state='normal' if confirm and review_preview is not None else 'disabled')
        no.configure(state='normal' if confirm else 'disabled')
        approval_text.set('Đang chờ quyết định — xem nội dung đầy đủ ở bảng duyệt bên phải.' if confirm
                          else 'Không có yêu cầu xác nhận.')
        if confirm:
            tabs.pack_forget()
            review_panel.pack(fill='both',expand=True)
        else:
            review_panel.pack_forget()
            tabs.pack(fill='both',expand=True)
        if command and root.state() not in ('withdrawn','iconic'):
            entry.focus_set()

    def submit(text,kind='command'):
        nonlocal pending,review_preview,quiet_turn
        if not session_allowed() or pending is None or pending[1]!=kind:
            return False
        if kind=='confirm' and text=='yes' and review_preview is None:
            return False
        if interpreter.working and kind=='command':
            interpreter.show()
            return False
        if kind == 'command':
            target = music_search(text)
            if target is not None:
                ticket = pending
                if (messagebox.askyesno('Tìm bài hát',
                        'Mở kết quả tìm bài hát trên YouTube?\n' + target, parent=root)
                        and session_allowed() and pending == ticket):
                    try:
                        open_browser(target)
                    except (OSError, RuntimeError, ValueError):
                        status.set('Không mở được trình duyệt.')
                    else:
                        status.set('Đã gửi yêu cầu mở kết quả YouTube.')
                return True
        try:
            bridge.submit(pending,text)
        except ValueError as exc:
            messagebox.showwarning('Ruiki',str(exc),parent=root)
            return False
        if kind=='command':
            quiet_turn=not text.lstrip().startswith('/') and needs_restraint(text)
        if kind=='command' and text.strip()=='/reset':
            transcript.configure(state='normal')
            transcript.delete('1.0','end')
            transcript.configure(state='disabled')
        append(('Bạn: ' if kind=='command' else 'Quyết định: ')+text+'\n','user')
        pending=None
        review_preview=None
        set_review(None)
        entry.configure(state='normal')
        entry.delete('1.0','end')
        status.set('Đang xử lý…')
        controls()
        return True

    def send_text():
        # One logical input only. Do not silently rewrite multiline code.
        text=entry.get('1.0','end-1c').strip()
        if text:
            submit(text)
        return 'break'

    send=ttk.Button(compose,text='Gửi',style='Accent.TButton',command=send_text)
    send.pack(side='left',padx=(8,0),fill='y')
    controls_list.append(send)
    entry.bind('<Return>',lambda _:send_text())
    entry.bind('<Shift-Return>',lambda _:'break')
    ttk.Label(left,text='Enter để gửi · Một dòng/lượt · Không nhập thông tin bí mật',style='Muted.TLabel').pack(anchor='w',pady=(4,0))
    ttk.Label(right,text='TRUNG TÂM ĐIỀU HÀNH',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(0,8))
    pulse=ttk.Frame(right)
    pulse.pack(fill='x',pady=(0,10))
    pulse_vars={}
    for index,(key,label) in enumerate((('facts','Dữ kiện'),('goals','Tiêu chí đạt'),('plan','Bước hoàn tất'))):
        cell=ttk.Frame(pulse,padding=(9,8),style='Panel.TFrame')
        cell.grid(row=0,column=index,sticky='nsew',padx=(0,4))
        pulse.columnconfigure(index,weight=1)
        v=tk.StringVar(value='—')
        pulse_vars[key]=v
        tk.Label(cell,textvariable=v,bg=PANEL,fg=ACCENT,font=('Segoe UI',18,'bold')).pack(anchor='w')
        tk.Label(cell,text=label,bg=PANEL,fg=MUTED,font=('Segoe UI',9)).pack(anchor='w')

    tabs=ttk.Notebook(right)
    tabs.pack(fill='both',expand=True)
    review_panel=ttk.Frame(right,padding=10,style='Panel.TFrame')
    tk.Label(review_panel,text='CẦN BẠN QUYẾT ĐỊNH',bg=PANEL,fg=WARN,font=('Segoe UI',12,'bold')).pack(anchor='w')
    tk.Label(review_panel,text='Đề xuất từ host · chưa cấp quyền thực thi',bg=PANEL,fg=MUTED,
             wraplength=330,justify='left').pack(anchor='w',pady=(3,8))
    review_box=ttk.Frame(review_panel,style='Panel.TFrame')
    review_box.pack(fill='both',expand=True)
    review_text=tk.Text(review_box,wrap='word',state='disabled',bg=FIELD,fg=TEXT,
                        padx=10,pady=10,relief='flat',width=28,height=2,font=('Segoe UI',10))
    review_scroll=ttk.Scrollbar(review_box,orient='vertical',command=review_text.yview)
    review_text.configure(yscrollcommand=review_scroll.set)
    review_scroll.pack(side='right',fill='y')
    review_text.pack(side='left',fill='both',expand=True)
    approval_buttons=ttk.Frame(review_panel,style='Panel.TFrame')
    approval_buttons.pack(fill='x',pady=(8,0))
    no=ttk.Button(approval_buttons,text='Từ chối',command=lambda:submit('no','confirm'))
    no.pack(side='left')
    yes=ttk.Button(approval_buttons,text='Xác nhận',style='Accent.TButton',command=lambda:submit('yes','confirm'))
    yes.pack(side='right')

    def set_review(preview):
        review_text.configure(state='normal')
        review_text.delete('1.0','end')
        if preview is not None:
            # Entire bounded host payload, not a summary invented by the model.
            review_text.insert('1.0',json.dumps(preview,ensure_ascii=False,indent=2))
        review_text.configure(state='disabled')

    def tab(name):
        p=ttk.Frame(tabs,padding=8)
        tabs.add(p,text=name)
        return p

    def table(parent,columns):
        frame=ttk.Frame(parent)
        frame.pack(fill='both',expand=True,pady=(6,8))
        keys=[x[0] for x in columns]
        tree=ttk.Treeview(frame,columns=keys,show='headings',selectmode='browse',height=1)
        for key,label,width in columns:
            tree.heading(key,text=label)
            tree.column(key,width=width,minwidth=45,stretch=True)
        sy=ttk.Scrollbar(frame,orient='vertical',command=tree.yview)
        sx=ttk.Scrollbar(frame,orient='horizontal',command=tree.xview)
        tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        sy.pack(side='right',fill='y')
        sx.pack(side='bottom',fill='x')
        tree.pack(fill='both',expand=True)
        return tree

    def rows(tree,values):
        children=tree.get_children()
        if children:
            tree.delete(*children)
        for value in values:
            tree.insert('','end',values=value)

    def action(parent,title,fn):
        b=ttk.Button(parent,text=title,command=fn)
        b.pack(side='left',padx=(0,4),pady=2)
        controls_list.append(b)
        return b

    def bar(parent):
        f=ttk.Frame(parent)
        f.pack(fill='x')
        return f

    def ask(prompt,caption='Ruiki',initial=''):
        if pending is None or pending[1]!='command' or closing:
            return None
        v=simpledialog.askstring(caption,prompt,initialvalue=initial,parent=root)
        return v.strip() if v is not None and v.strip() else None

    def prompt_command(prefix,prompt,initial=''):
        value=ask(prompt,initial=initial)
        if value is not None:
            submit(prefix+' '+value)

    def selected(tree,index=0):
        items=tree.selection()
        return str(tree.item(items[0],'values')[index]) if items else ''

    def reset():
        if messagebox.askyesno('Làm mới phiên','Xóa hội thoại, dữ kiện, mục tiêu, kế hoạch và kỹ năng trong RAM?',parent=root):
            submit('/reset')

    facts_tab=tab('Dữ kiện')
    facts_title=tk.StringVar(value='0 slot')
    ttk.Label(facts_tab,textvariable=facts_title).pack(anchor='w')
    ttk.Label(facts_tab,text='Dữ kiện khai báo, chưa xác minh độc lập.',style='Muted.TLabel',wraplength=340).pack(anchor='w')
    facts=table(facts_tab,[('key','Khóa',140),('value','Giá trị',170),('rev','Rev',50)])
    fbar=bar(facts_tab)
    action(fbar,'Thêm / sửa',lambda:prompt_command('/fact','Nhập khóa = giá trị',selected(facts)+' = ' if selected(facts) else 'project.name = '))
    if not runtime.model_disabled:
        action(fbar,'Chắt lọc',lambda:prompt_command('/learn','Phát biểu cần chắt lọc dữ kiện'))
    action(fbar,'Thu hồi',lambda:prompt_command('/forget','Khóa cần thu hồi',selected(facts)))
    fbar=bar(facts_tab)
    action(fbar,'Phạm vi',lambda:prompt_command('/focus','Tiền tố khóa (off = tất cả)','off'))
    action(fbar,'Chi tiết',lambda:prompt_command('/get','Khóa cần xem',selected(facts)))

    goals_tab=tab('Mục tiêu')
    ttk.Label(goals_tab,text='Số liệu khai báo · Không phải đo cảm biến',style='Muted.TLabel',wraplength=340).pack(anchor='w')
    goals=table(goals_tab,[('metric','Tiêu chí',110),('limit','Giới hạn',85),('obs','Quan sát',85),('state','Trạng thái',110)])
    gbar=bar(goals_tab)
    action(gbar,'Đặt tiêu chí',lambda:prompt_command('/goal','SUBJECT.METRIC OP VALUE UNIT','fan.temp < 35 °C'))
    action(gbar,'Quan sát',lambda:prompt_command('/observe','SUBJECT.METRIC VALUE UNIT',(selected(goals) or 'fan.temp')+' '))
    action(gbar,'Báo cáo',lambda:submit('/goals'))

    plan_tab=tab('Kế hoạch')
    plan_title=tk.StringVar(value='Chưa lập kế hoạch')
    scope_title=tk.StringVar(value='Chưa chọn thư mục')
    ttk.Label(plan_tab,textvariable=plan_title).pack(anchor='w')
    ttk.Label(plan_tab,textvariable=scope_title,style='Muted.TLabel',wraplength=340).pack(anchor='w')
    progress=ttk.Progressbar(plan_tab,maximum=1,value=0)
    progress.pack(fill='x',pady=(6,0))
    steps=table(plan_tab,[('n','Bước',48),('task','Tên cần tìm',210),('state','Trạng thái',85)])
    pbar=bar(plan_tab)
    action(pbar,'Tạo',lambda:prompt_command('/plan','Mỗi bước cách nhau bằng |','tìm file '))
    if not runtime.model_disabled:
        action(pbar,'Đề xuất AI',lambda:prompt_command('/plan-ai','Yêu cầu lập kế hoạch tìm tên tệp'))
    def choose_scope():
        if pending is not None and pending[1]=='command' and not closing:
            path=filedialog.askdirectory(parent=root,title='Chọn thư mục thử nghiệm cục bộ')
            if path:
                submit('/plan-scope '+path)
    action(pbar,'Thư mục',choose_scope)
    action(pbar,'Gắn mục tiêu',lambda:prompt_command('/plan-goal','Tên nhóm tiêu chí','fan'))
    pbar=bar(plan_tab)
    for title,cmd in [('Bước tiếp','/plan-next'),('Tạm dừng','/plan-pause'),('Tiếp tục','/plan-resume'),('Dừng','/plan-stop')]:
        action(pbar,title,lambda cmd=cmd:submit(cmd))
    pbar=bar(plan_tab)
    action(pbar,'Phục hồi',lambda:submit('/plan-recover'))
    action(pbar,'Phản tỉnh',lambda:submit('/plan-reflect'))
    action(pbar,'Đánh giá',lambda:prompt_command('/plan-review','PASS / FAIL / UNKNOWN','UNKNOWN'))

    skills_tab=tab('Kỹ năng')
    ttk.Label(skills_tab,text='Ứng viên thử nghiệm · Không tự nâng cấp',style='Muted.TLabel',wraplength=340).pack(anchor='w')
    skills=table(skills_tab,[('name','Tên kỹ năng',130),('active','Trạng thái',100),('hash','Digest',110)])
    sbar=bar(skills_tab)
    action(sbar,'Lưu mẫu',lambda:prompt_command('/skill-save','NAME | SAMPLE (sample tùy chọn)'))
    action(sbar,'Thử lại',lambda:prompt_command('/skill-replay','NAME | VALUE',selected(skills)))
    sbar=bar(skills_tab)
    action(sbar,'Thống kê',lambda:prompt_command('/skill-stats','Tên kỹ năng',selected(skills)))
    action(sbar,'Thu hồi',lambda:prompt_command('/skill-revoke','Tên kỹ năng',selected(skills)))

    settings=tab('Phiên')
    session_info=tk.StringVar(value='Chưa có thông tin phiên.')
    ttk.Label(settings,textvariable=session_info,justify='left',wraplength=340).pack(anchor='w',fill='x',pady=8)
    modes=bar(settings)
    for name,mode in [('Tắt','off'),('Bán','semi'),('Mở','on')]:
        action(modes,name,lambda mode=mode:submit('/emotion '+mode))
    action(bar(settings),'Làm mới phiên',reset)
    ttk.Label(settings,text='Checkpoint mã hóa: hiện chỉ hỗ trợ CLI.\nKhông có lưu tự động, quyền quản trị hoặc kết nối cloud.',style='Muted.TLabel',wraplength=340,justify='left').pack(anchor='w',pady=12)

    foot=ttk.Frame(root,padding=(18,4,18,10))
    foot.pack(fill='x',side='bottom',before=body)
    ttk.Label(foot,textvariable=status).pack(side='left')
    ttk.Label(foot,text='SYNTHETIC ONLY  ·  RAM  ·  CHƯA NGHIỆM THU',style='Muted.TLabel').pack(side='right')

    def render(view):
        nonlocal last_view
        last_view=view
        facts_title.set(f"{len(view['facts'])} dữ kiện · {view['slot_count']}/{view['slot_limit']} slot (gồm thu hồi)")
        rows(facts,[(r['key'],r['value'],r['revision']) for r in view['facts']])
        rows(goals,[(r['metric'],r['criterion'],r['observation'] or '—',
                     {'MET_REPORTED':'Đạt (khai báo)','VIOLATED_REPORTED':'Vi phạm','UNKNOWN':'Chưa rõ'}[r['state']])
                    for g in view['goals']['groups'] for r in g['criteria']])
        p=view['plan']
        done=p.get('completed',0)
        total=p.get('steps',0)
        pulse_vars['facts'].set(f"{view['slot_count']}/{view['slot_limit']}")
        groups=view['goals']['groups']
        pulse_vars['goals'].set(f"{sum(g['matched'] for g in groups)}/{sum(g['total'] for g in groups)}")
        pulse_vars['plan'].set(f'{done}/{total}')
        progress.configure(maximum=max(1,total),value=done)
        plan_title.set(f"{p['state']} · {done}/{total} bước · {p.get('attempts',0)} lượt thử")
        scope_title.set(p.get('scope') or 'Chưa chọn thư mục')
        rows(steps,[(i+1,s['value'],'Đã báo đạt' if i<done else 'Chờ')
                    for i,s in enumerate(p.get('steps_detail',[]))])
        rows(skills,[(s['name'],'Ứng viên' if s['active'] else 'Thu hồi',s['digest'][:12]) for s in view['skills']])
        focus.set('Phạm vi: '+(view['focus'] or 'tất cả'))
        endpoint.set('Không dùng AI · Lệnh cục bộ' if view['model_disabled'] else
                     f"127.0.0.1:{view['port']}  ·  {view['model_alias']} (chưa xác thực)")
        session_info.set('Lưu trữ: RAM-only\nCảm xúc: '+view['emotion']+'\nMood mô phỏng: '+view['mood']+
                         '\nPhạm vi: '+(view['focus'] or 'tất cả')+'\nKhông xác minh chân lý hoặc quyền từ dữ kiện.')

    def boundary(kind):
        # Called by worker only, before exposing host input ticket.
        bridge.events.put(('snapshot',runtime.view()))
        bridge.on_input(kind)

    def worker():
        try:
            runtime.run(bridge,bridge,on_input=boundary,
                        on_approval=lambda data:bridge.events.put(('approval',data)))
        except Exception:
            bridge.events.put(('error','Phiên bị lỗi. Kiểm tra model hoặc cấu hình. Không tự lưu nội dung lỗi.'))
        finally:
            bridge.close()
            bridge.events.put(('done',None))

    def poll():
        nonlocal pending,review_preview,failed,smoke_stage,smoke_error
        try:
            while True:
                kind,value=bridge.events.get_nowait()
                if kind=='output':
                    output(value)
                elif kind=='snapshot' and not closing:
                    if not last_view:
                        welcome()
                    render(value)
                elif kind=='approval' and not closing:
                    review_preview=value
                    set_review(value)
                elif kind=='input' and not closing:
                    pending=value
                    if paused and value[1] == 'confirm':
                        decline_paused_review()
                        continue
                    if value[1]=='command':
                        review_preview=None
                        set_review(None)
                    status.set('Sẵn sàng' if value[1]=='command' else 'Chờ quyết định của người dùng')
                    controls()
                    if smoke and value[1]=='confirm':
                        if smoke_stage!=2 or not review_preview or review_preview.get('kind')!='calculation':
                            smoke_error='missing host approval preview'
                            close()
                        elif smoke=='close-on-review':
                            root.update_idletasks()
                            if yes.instate(('disabled',)) or not review_panel.winfo_ismapped():
                                smoke_error='confirmation panel not available before close'
                                close()
                            else:
                                smoke_stage=5
                                # Invoke the actual registered window-close handler.
                                root.tk.call(root.protocol('WM_DELETE_WINDOW'))
                        else:
                            smoke_stage=3
                            submit('no','confirm')
                    elif smoke and value[1]=='command':
                        if smoke_stage==0:
                            if runtime.model_disabled and endpoint.get()!='Không dùng AI · Lệnh cục bộ':
                                smoke_error='no-model status not visible'
                                close()
                            else:
                                smoke_stage=1
                                submit('/fact ui.fixture = NOVA-7')
                        elif smoke_stage==1:
                            if not any(r['key']=='ui.fixture' for r in last_view['facts']):
                                smoke_error='snapshot missing fixture'
                                close()
                            else:
                                smoke_stage=2
                                submit('rpm 10 2')
                        elif smoke_stage==3:
                            smoke_stage=4
                            submit('/reset')
                        elif smoke_stage==4:
                            if last_view['facts']:
                                smoke_error='reset did not clear snapshot'
                            smoke_stage=5
                            close()
                elif kind=='error':
                    failed=True
                    append(value+'\n','warning')
                elif kind=='done':
                    interpreter.close()
                    companion.stop()
                    overlay_button.configure(state='disabled')
                    interpreter_button.configure(state='disabled')
                    pending=None
                    controls()
                    status.set('Phiên đã đóng')
                    cancel_timer('policy')
                    if paused:
                        close()
                    if smoke and not closing:
                        smoke_error='worker ended early'
                        close()
        except Empty:
            pass
        if not closing:
            schedule('poll',50)

    def policy_tick():
        nonlocal paused
        if closing:
            return
        if paused:
            if (companion.block_reason() is None and not interpreter.draining
                    and pending is not None and pending[1] == 'command'
                    and (runtime.model_disabled or runtime.router.gate.resume())):
                paused = False
                if previous_state != 'withdrawn':
                    root.state(previous_state)
                if restore_overlay:
                    companion.start(companion.source)
                if companion.editor is not None:
                    companion.editor.deiconify()
                controls()
        else:
            session_allowed()
        if not closing:
            schedule('policy',500)

    def finish():
        if thread.is_alive() or interpreter.draining:
            schedule('finish',100)
        else:
            root.quit()

    def close():
        nonlocal pending,closing
        if closing:
            return
        closing=True
        runtime.cancel()
        interpreter.close()
        companion.stop()
        cancel_timer('poll')
        cancel_timer('watchdog')
        cancel_timer('policy')
        bridge.close()
        pending=None
        controls()
        status.set('Đang kết thúc phiên…')
        finish()

    def watchdog():
        nonlocal smoke_error
        if not closing:
            smoke_error='desktop smoke timeout'
            close()

    controls()
    thread=Thread(target=worker,name='ruiki-product-session',daemon=False)
    thread.start()
    handlers.update(poll=poll,finish=finish,watchdog=watchdog,policy=policy_tick)
    root.protocol('WM_DELETE_WINDOW',close)
    schedule('poll',50)
    schedule('policy',500)
    if smoke:
        schedule('watchdog',15000)
    try:
        root.mainloop()
    finally:
        runtime.cancel()
        bridge.close()
        interpreter.close()
        thread.join()
        # Cancel Tcl callbacks and break Python callback cycles on the Tk
        # thread; the next session's worker must never collect this UI.
        try:
            for name in tuple(timers):
                cancel_timer(name)
        finally:
            handlers.clear()
            interpreter.close()
            interpreter.join_workers()
            companion.close()
            root.destroy()
    if smoke and (smoke_error or failed or smoke_stage!=5):
        raise RuntimeError(smoke_error or 'DESKTOP_SMOKE_FAILED')
