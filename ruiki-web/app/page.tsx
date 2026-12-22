"use client"
import { useEffect, useRef, useState } from "react"
import { Sparkles, Code2, Activity, Languages, ShieldCheck, Settings, Palette, Layers, MessageSquare, Paperclip } from "lucide-react"
import { DashboardLayout } from "@/components/dashboard/dashboard-layout"
import type { Page,Session } from "@/components/dashboard/sidebar"
import { AppearanceTab } from "@/app/settings/appearance-tab"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { ChatAppearanceTab } from "@/app/settings/chat-appearance-tab"
import { TranslationSettings } from "@/app/settings/translation-settings"
import { OverlaySettingsTab } from "@/app/settings/overlay-settings-tab"
import { surfaceStyle, useWorkspacePreferences } from "@/lib/workspace-preferences"
import { cn } from "@/lib/utils"
import { ChatComposer, type AttachmentPreview, type ChatMode } from "@/components/chat/chat-composer"
import { MindSettings } from "@/app/settings/mind-settings"
import { mindRequest, mindError, type MindState, type MindRole, type MindReply } from "@/lib/mind"
const empty = (id:string):Session=>({id,title:"Phiên mới",mode:"chat",messages:[]})
export default function Workspace(){
 const [page,setPage]=useState<Page>("Chat"),[sessions,setSessions]=useState<Session[]>([empty("initial")]),[sessionId,setSessionId]=useState("initial"),[prompt,setPrompt]=useState(""),[settingsTab,setSettingsTab]=useState("general")
 const {preferences,setPreferences,storageError}=useWorkspacePreferences()
 const current=sessions.find(s=>s.id===sessionId)??sessions[0]
 const [mind,setMind]=useState<MindState|null>(null),[pending,setPending]=useState(false),[role,setRole]=useState<MindRole>("social"),[meters,setMeters]=useState<Record<string,string>>({})
 const active=useRef(false),wireIds=useRef(new Map<string,string>())
 async function refreshMind(){try{setMind(await mindRequest<MindState>("state"))}catch{setMind(null)}}
 useEffect(()=>{void refreshMind()},[])

 function newSession(){const id=crypto.randomUUID();setSessions(prev=>[empty(id),...prev]);setSessionId(id);setPrompt("");setPage("Chat")}
 function changeMode(mode:ChatMode){setSessions(prev=>prev.map(s=>s.id===current.id?{...s,mode}:s))}
 async function send(attachments:AttachmentPreview[]){
  const text=prompt.trim()
  if(active.current||(!text&&!attachments.length))return
  const id=current.id,mode=current.mode,title=(text||attachments[0]?.name||"Phiên mới").slice(0,45)
  const append=(message:Session["messages"][number])=>setSessions(prev=>prev.map(s=>s.id===id?{...s,messages:[...s.messages,message]}:s))
  setSessions(prev=>prev.map(s=>s.id===id?{...s,title:s.messages.length?s.title:title,messages:[...s.messages,{role:"user",text,mode,attachments}]}:s))
  setPrompt("")
  if(mode==="agent"){append({role:"assistant",mode,text:"Agent chưa kết nối với Core trong bản này; không thực thi tác vụ.",error:true});return}
  if(!text){append({role:"assistant",mode,text:"Tệp chỉ được xem tên trên giao diện, chưa gửi nội dung cho model.",error:true});return}
  let wireId=wireIds.current.get(id)
  if(!wireId){wireId=crypto.randomUUID();wireIds.current.set(id,wireId)}
  active.current=true;setPending(true);setMeters(prev=>({...prev,[id]:""}))
  try{
    const start=performance.now()
    const answer=await mindRequest<MindReply>("chat",{text,role,session_id:wireId})
    if(typeof answer.text!=="string"||answer.executed!==false)throw new Error("MIND_RESPONSE")
    append({role:"assistant",mode,text:answer.text})
    setMeters(prev=>({...prev,[id]:answer.source==="host-clock"?"Nguồn: đồng hồ máy":answer.source==="capability"?"Nguồn: cấu hình Ruiki":(answer.model+" · "+((performance.now()-start)/1000).toFixed(2)+" s · "+(answer.usage?.total_tokens??"—")+" token")}))
    await refreshMind()
  }catch(e){append({role:"assistant",mode,text:mindError(e),error:true});await refreshMind()}
  finally{active.current=false;setPending(false)}
 }
 return <DashboardLayout page={page} onNavigate={setPage} onOpenRuntime={()=>{setPage("Settings");setSettingsTab("general");window.scrollTo(0,0)}} onNew={newSession} sessions={sessions} sessionId={sessionId} onSession={id=>{setSessionId(id);setPrompt("");setPage("Chat")}} mindConnected={!!mind}>
  {page==="Chat"?<section className="mx-auto flex min-h-[calc(100dvh-8rem)] max-w-3xl flex-col"><div className="flex flex-1 flex-col justify-center gap-4 py-6">
   {current.messages.length?current.messages.map((m,i)=><article key={i} data-testid={`chat-message-${m.role}`} style={surfaceStyle(m.role,preferences.chat[m.role])} className={cn("ruiki-chat-message whitespace-pre-wrap break-words rounded-xl p-4 text-sm leading-relaxed",m.role==="user"?"ml-auto max-w-[85%]":"border border-border")}><div className="mb-1 text-xs font-medium text-muted-foreground">{m.role==="user"?"Bạn":m.mode==="agent"?"Ruiki · Agent · UI demo":m.error?"Chưa có kết quả":"Ruiki"}</div>{m.text}{m.attachments?.length ? <div className="mt-2 flex flex-wrap gap-2">{m.attachments.map(file=><span key={file.id} className="flex min-w-0 max-w-full items-center gap-1.5 rounded-md border border-border px-2 py-1 text-xs"><Paperclip className="size-3.5 shrink-0"/><span className="max-w-[180px] truncate" title={file.name}>{file.name}</span></span>)}</div>:null}</article>):<div className="py-10 text-center"><div className="mx-auto mb-5 flex size-14 items-center justify-center rounded-2xl bg-primary/10 text-primary"><Sparkles className="size-7"/></div><h1 className="text-3xl font-semibold tracking-tight">{current.mode==="agent"?"Bạn muốn thực hiện tác vụ gì?":"Hôm nay bạn muốn làm gì?"}</h1><div className="mt-7 flex flex-wrap justify-center gap-2">{[[Code2,"Hỗ trợ lập trình"],[Activity,"Kiểm tra hệ thống"],[Languages,"Dịch tài liệu"]].map(([Icon,label])=>{const I=Icon as typeof Code2;return <Button key={String(label)} variant="outline" onClick={()=>setPrompt(String(label))}><I className="size-4"/>{String(label)}</Button>})}</div></div>}
   </div><ChatComposer key={current.id} text={prompt} onTextChange={setPrompt} mode={current.mode} onModeChange={changeMode} onSend={send} surface={preferences.chat.composer} busy={pending} mindRole={role} onMindRoleChange={setRole}/><p aria-live="polite" className="py-3 text-center text-xs text-muted-foreground">{pending?"Ruiki đang trả lời…":meters[current.id]|| (mind?"Mind đã kết nối · Chỉ hội thoại":"Mind offline · Không thực thi tác vụ")}</p></section>:
  <section className={cn("mx-auto space-y-5",page==="Settings"?"w-full min-w-0":"max-w-3xl")}><div><h1 className={cn("text-2xl tracking-tight",page==="Settings"?"font-bold":"font-semibold")}>{page==="Settings"?"Cài đặt":page}</h1>{page==="Settings"&&<p className="mt-1 text-sm text-muted-foreground">Cấu hình tùy chọn và không gian làm việc của Ruiki.</p>}</div>
   {page==="Settings"&&<div className="grid min-w-0 gap-6 lg:grid-cols-[208px_minmax(0,1fr)]">
    <nav aria-label="Cài đặt" data-testid="settings-navigation" className="flex min-w-0 flex-col gap-1 self-start lg:sticky lg:top-24 lg:max-h-[calc(100dvh-7rem)] lg:overflow-y-auto">
      {([{id:"general",label:"Chung",icon:Settings},{id:"appearance",label:"Giao diện & Glass",icon:Palette},{id:"chat",label:"Chat",icon:MessageSquare},{id:"overlay",label:"Overlay",icon:Layers}] as const).map(({id,label,icon:Icon})=><button key={id} type="button" aria-current={settingsTab===id?"page":undefined} className={cn("flex min-h-10 w-full items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-ring",settingsTab===id?"bg-primary/15 text-primary":"text-muted-foreground hover:bg-secondary hover:text-foreground")} onClick={()=>{setSettingsTab(id);window.scrollTo(0,0)}}><Icon className="size-4 shrink-0"/>{label}</button>)}
    </nav>
    <div className="min-w-0 space-y-6" data-testid="settings-content">
    {storageError&&<p role="status" className="text-xs text-muted-foreground">Không lưu được tùy chỉnh giao diện trên trình duyệt. Thay đổi chỉ có hiệu lực trong phiên này.</p>}
    {settingsTab==="general"&&<><MindSettings state={mind} onState={setMind} refresh={refreshMind} busy={pending}/><Card className="ruiki-surface" data-testid="runtime-settings"><CardHeader><div className="flex flex-wrap items-center justify-between gap-2"><CardTitle className="flex items-center gap-2"><Activity className="size-4"/>Runtime</CardTitle><span className="flex items-center gap-2 text-xs text-muted-foreground"><span className="size-2 rounded-full bg-muted-foreground"/> Core offline</span></div><CardDescription>Chưa nhận được dữ liệu trực tiếp từ Ruiki Core.</CardDescription></CardHeader><CardContent className="grid gap-x-6 sm:grid-cols-2">{["CPU","RAM","GPU / VRAM","RAEE","Evidence Gate"].map(x=><div key={x} className="flex items-center justify-between gap-2 border-b border-border py-3 text-sm"><span>{x}</span><span className="text-xs text-muted-foreground">Chưa xác minh</span></div>)}</CardContent></Card></>}
    {settingsTab==="appearance"&&<><div className="flex justify-end"><Button variant="ghost" size="sm" onClick={()=>document.getElementById("translation-settings")?.scrollIntoView({block:"start"})}><Languages className="size-4"/> Đến cài đặt phiên dịch</Button></div><AppearanceTab/><TranslationSettings value={preferences.translation} onChange={translation=>setPreferences(prev=>({...prev,translation}))}/></>}
    {settingsTab==="chat"&&<ChatAppearanceTab chat={preferences.chat} onChange={chat=>setPreferences(prev=>({...prev,chat}))}/>}
    {settingsTab==="overlay"&&<OverlaySettingsTab value={preferences.overlay} onChange={overlay=>setPreferences(prev=>({...prev,overlay}))}/>}
    </div>
   </div>}
   {page==="Project"&&<Card className="ruiki-surface"><CardHeader><CardTitle><ShieldCheck className="mb-3 size-5"/> Ruiki R28 — Integration candidate</CardTitle><CardDescription>Không có kết quả kiểm thử hoặc trạng thái hệ thống trực tiếp.</CardDescription></CardHeader><CardContent>{["Frontend","Desktop overlay","Interpreter","Core"].map(x=><div key={x} className="flex justify-between border-b border-border py-3 text-sm"><span>{x}</span><span className="text-muted-foreground">Chưa xác minh</span></div>)}</CardContent></Card>}
  </section>}
 </DashboardLayout>
}
