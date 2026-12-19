"use client"
import { useState } from "react"
import { Sparkles, Code2, Activity, Languages, ShieldCheck, Settings, Palette, Layers, MessageSquare, Paperclip } from "lucide-react"
import { DashboardLayout } from "@/components/dashboard/dashboard-layout"
import type { Page,Session } from "@/components/dashboard/sidebar"
import { AppearanceTab } from "@/app/settings/appearance-tab"
import SettingsThemeTab from "@/app/settings/settings-theme-tab"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { ChatAppearanceTab } from "@/app/settings/chat-appearance-tab"
import { OverlaySettingsTab } from "@/app/settings/overlay-settings-tab"
import { surfaceStyle, useWorkspacePreferences } from "@/lib/workspace-preferences"
import { cn } from "@/lib/utils"
import { ChatComposer, type AttachmentPreview, type ChatMode } from "@/components/chat/chat-composer"
const empty = (id:string):Session=>({id,title:"Phiên mới",mode:"chat",messages:[]})
export default function Workspace(){
 const [page,setPage]=useState<Page>("Chat"),[sessions,setSessions]=useState<Session[]>([empty("initial")]),[sessionId,setSessionId]=useState("initial"),[prompt,setPrompt]=useState(""),[settingsTab,setSettingsTab]=useState("general"),[appearanceTab,setAppearanceTab]=useState("appearance"),[translation,setTranslation]=useState(""),[target,setTarget]=useState("Tiếng Việt"),[translateStatus,setTranslateStatus]=useState(""),[emotion,setEmotion]=useState("Tắt")
 const {preferences,setPreferences,storageError}=useWorkspacePreferences()
 const current=sessions.find(s=>s.id===sessionId)??sessions[0]
 function newSession(){const id=crypto.randomUUID();setSessions(prev=>[empty(id),...prev]);setSessionId(id);setPrompt("");setPage("Chat")}
 function changeMode(mode:ChatMode){setSessions(prev=>prev.map(s=>s.id===current.id?{...s,mode}:s))}
 function send(attachments:AttachmentPreview[]){const text=prompt.trim();if(!text&&!attachments.length)return;const title=(text||attachments[0]?.name||"Phiên mới").slice(0,45);setSessions(prev=>prev.map(s=>s.id===current.id?{...s,title:s.messages.length?s.title:title,messages:[...s.messages,{role:"user",text,mode:s.mode,attachments},{role:"assistant",mode:s.mode,text:s.mode==="agent"?"Yêu cầu được ghi nhận trong chế độ Agent thử nghiệm. Ruiki Core chưa kết nối, chưa thực thi tác vụ.":"Yêu cầu được ghi nhận trong giao diện thử nghiệm. Ruiki Core chưa kết nối, chưa thực thi tác vụ."}]}:s));setPrompt("")}
 return <DashboardLayout page={page} onNavigate={setPage} onNew={newSession} sessions={sessions} sessionId={sessionId} onSession={id=>{setSessionId(id);setPrompt("");setPage("Chat")}}>
  {page==="Chat"?<section className="mx-auto flex min-h-[calc(100dvh-8rem)] max-w-3xl flex-col"><div className="flex flex-1 flex-col justify-center gap-4 py-6">
   {current.messages.length?current.messages.map((m,i)=><article key={i} data-testid={`chat-message-${m.role}`} style={surfaceStyle(m.role,preferences.chat[m.role])} className={cn("ruiki-chat-message whitespace-pre-wrap break-words rounded-xl p-4 text-sm leading-relaxed",m.role==="user"?"ml-auto max-w-[85%]":"border border-border")}><div className="mb-1 text-xs font-medium text-muted-foreground">{m.role==="user"?"Bạn":m.mode==="agent"?"Ruiki · Agent · UI demo":"Ruiki · UI demo"}</div>{m.text}{m.attachments?.length ? <div className="mt-2 flex flex-wrap gap-2">{m.attachments.map(file=><span key={file.id} className="flex min-w-0 max-w-full items-center gap-1.5 rounded-md border border-border px-2 py-1 text-xs"><Paperclip className="size-3.5 shrink-0"/><span className="max-w-[180px] truncate" title={file.name}>{file.name}</span></span>)}</div>:null}</article>):<div className="py-10 text-center"><div className="mx-auto mb-5 flex size-14 items-center justify-center rounded-2xl bg-primary/10 text-primary"><Sparkles className="size-7"/></div><h1 className="text-3xl font-semibold tracking-tight">{current.mode==="agent"?"Bạn muốn thực hiện tác vụ gì?":"Hôm nay bạn muốn làm gì?"}</h1><div className="mt-7 flex flex-wrap justify-center gap-2">{[[Code2,"Hỗ trợ lập trình"],[Activity,"Kiểm tra hệ thống"],[Languages,"Dịch tài liệu"]].map(([Icon,label])=>{const I=Icon as typeof Code2;return <Button key={String(label)} variant="outline" onClick={()=>setPrompt(String(label))}><I className="size-4"/>{String(label)}</Button>})}</div></div>}
   </div><ChatComposer key={current.id} text={prompt} onTextChange={setPrompt} mode={current.mode} onModeChange={changeMode} onSend={send} surface={preferences.chat.composer}/><p className="py-3 text-center text-xs text-muted-foreground">UI preview · Core offline · Không thực thi tác vụ</p></section>:
  <section className={cn("mx-auto space-y-5",page==="Settings"?"max-w-4xl":"max-w-3xl")}><h1 className="text-2xl font-semibold tracking-tight">{page==="Translate"?"Phiên dịch":page==="Settings"?"Cài đặt":page}</h1>
   {page==="Translate"&&<Card className="ruiki-surface"><CardHeader><CardTitle>Văn bản</CardTitle><CardDescription>Chưa kết nối model hoặc phân vùng màn hình.</CardDescription></CardHeader><CardContent className="space-y-3"><textarea aria-label="Văn bản cần dịch" value={translation} onChange={e=>setTranslation(e.target.value)} className="min-h-32 w-full rounded-lg border border-border bg-background p-3 text-sm"/><div className="flex flex-wrap gap-2"><select aria-label="Ngôn ngữ đích" className="rounded-md border bg-card p-2" value={target} onChange={e=>setTarget(e.target.value)}>{["Tiếng Việt","English","日本語","中文"].map(x=><option key={x}>{x}</option>)}</select><Button disabled={!translation.trim()} onClick={()=>setTranslateStatus("Chưa thể dịch: backend chưa kết nối.")}>Dịch</Button></div><p role="status" className="text-sm text-muted-foreground">{translateStatus}</p></CardContent></Card>}
   {page==="Settings"&&<>
    <nav aria-label="Cài đặt" className="flex flex-wrap gap-2 border-b border-border pb-3">
      {([{id:"general",label:"Chung",icon:Settings},{id:"appearance",label:"Giao diện",icon:Palette},{id:"overlay",label:"Overlay",icon:Layers}] as const).map(({id,label,icon:Icon})=><Button key={id} aria-current={settingsTab===id?"page":undefined} variant={settingsTab===id?"secondary":"ghost"} onClick={()=>setSettingsTab(id)}><Icon className="size-4"/>{label}</Button>)}
    </nav>
    {storageError&&<p role="status" className="text-xs text-muted-foreground">Không lưu được tùy chỉnh chat/overlay trên trình duyệt. Thay đổi chỉ có hiệu lực trong phiên này.</p>}
    {settingsTab==="general"&&<Card className="ruiki-surface"><CardHeader><CardTitle>Ruiki cá nhân</CardTitle><CardDescription>Thông số preview, chưa lưu vào Core.</CardDescription></CardHeader><CardContent className="space-y-4"><label className="flex items-center justify-between text-sm">Chế độ cảm xúc <select className="rounded-md border bg-card p-2" value={emotion} onChange={e=>setEmotion(e.target.value)}>{["Tắt","Bán phần","Bật"].map(x=><option key={x}>{x}</option>)}</select></label></CardContent></Card>}
    {settingsTab==="appearance"&&<div className="space-y-5">
      <div><h2 className="text-xl font-semibold tracking-tight">Appearance Studio</h2><p className="mt-1 text-sm text-muted-foreground">Cá nhân hóa giao diện Ruiki.</p></div>
      <nav aria-label="Giao diện" className="flex flex-wrap gap-2">{[{id:"appearance",label:"Giao diện & Glass"},{id:"theme",label:"Bảng màu & độ đục"},{id:"chat",label:"Chat"}].map(({id,label})=><Button key={id} aria-current={appearanceTab===id?"page":undefined} variant={appearanceTab===id?"secondary":"ghost"} onClick={()=>setAppearanceTab(id)}>{id==="chat"&&<MessageSquare className="size-4"/>}{label}</Button>)}</nav>
      {appearanceTab==="appearance"?<AppearanceTab/>:appearanceTab==="theme"?<Card className="ruiki-surface"><CardContent><SettingsThemeTab/></CardContent></Card>:<ChatAppearanceTab chat={preferences.chat} onChange={chat=>setPreferences(prev=>({...prev,chat}))}/>}
    </div>}
    {settingsTab==="overlay"&&<OverlaySettingsTab value={preferences.overlay} onChange={overlay=>setPreferences(prev=>({...prev,overlay}))}/>}
   </>}
   {(page==="Runtime"||page==="Project")&&<Card className="ruiki-surface"><CardHeader><CardTitle><ShieldCheck className="mb-3 size-5"/> {page==="Runtime"?"Runtime chưa kết nối":"Ruiki R28 — Integration candidate"}</CardTitle><CardDescription>Không có kết quả kiểm thử hoặc trạng thái hệ thống trực tiếp.</CardDescription></CardHeader><CardContent>{(page==="Runtime"?["CPU","RAM","GPU","RAEE","Evidence Gate"]:["Frontend","Desktop overlay","Interpreter","Core"]).map(x=><div key={x} className="flex justify-between border-b border-border py-3 text-sm"><span>{x}</span><span className="text-muted-foreground">Chưa xác minh</span></div>)}</CardContent></Card>}
  </section>}
 </DashboardLayout>
}
