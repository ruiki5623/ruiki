"use client"
import {useEffect,useState} from "react"
import {Card,CardContent,CardHeader,CardTitle,CardDescription} from "@/components/ui/card"
import {Button} from "@/components/ui/button"
import {mindError,mindRequest,type MindProfile,type MindState} from "@/lib/mind"

const choices = [
  {key:"tone",label:"Cá tính",options:[["adaptive","Thích nghi"],["colleague","Đồng nghiệp kỹ thuật"],["casual","Thoải mái"]]},
  {key:"register",label:"Xưng hô",options:[["adaptive","Theo ngữ cảnh"],["toi-ong","Tôi – ông"],["toi-ban","Tôi – bạn"],["minh-ban","Mình – bạn"]]},
  {key:"detail",label:"Độ chi tiết",options:[["brief","Ngắn"],["balanced","Cân bằng"],["detailed","Chi tiết"]]},
  {key:"humor",label:"Hài hước",options:[["off","Tắt"],["low","Nhẹ"],["high","Cao (khi phù hợp)"]]},
  {key:"initiative",label:"Chủ động trong hội thoại",options:[["quiet","Thấp"],["adaptive","Thích nghi"],["high","Cao"]]},
] as const
const mood:Record<string,string>={calm:"Bình tĩnh",focused:"Tập trung",cheerful:"Phấn chấn",concerned:"Quan tâm"}
export function MindSettings({state,onState,refresh,busy}:{state:MindState|null;onState:(s:MindState)=>void;refresh:()=>Promise<void>;busy:boolean}){
  const [draft,setDraft]=useState<MindProfile|null>(state?.profile??null)
  const [emotion,setEmotion]=useState<MindState["emotion"]>(state?.emotion??"on")
  const [event,setEvent]=useState("neutral")
  const [pending,setPending]=useState(false)
  const [message,setMessage]=useState("")
  useEffect(()=>{setDraft(state?.profile??null);if(state)setEmotion(state.emotion)},[state])
  async function apply(){
    if(!draft||pending||busy)return
    setPending(true);setMessage("")
    try{onState(await mindRequest<MindState>("settings",{profile:draft,emotion}));setMessage("Đã áp dụng.")}
    catch(e){setMessage(mindError(e))}
    finally{setPending(false)}
  }
  async function expression(){
    if(pending||busy)return
    setPending(true)
    try{onState(await mindRequest<MindState>("event",{event}));setMessage("Đã đặt trạng thái biểu đạt.")}
    catch(e){setMessage(mindError(e))}
    finally{setPending(false)}
  }
  return <Card className="ruiki-surface" data-testid="mind-settings"><CardHeader>
    <div className="flex flex-wrap items-center justify-between gap-2"><CardTitle>Ruiki cá nhân</CardTitle><span className="text-xs text-muted-foreground">{state?"Mind đã kết nối":"Mind offline"}</span></div>
    <CardDescription>Điều chỉnh cách Ruiki trò chuyện. Cảm xúc là mô phỏng; cấu hình chưa cấp quyền thực thi.</CardDescription>
  </CardHeader><CardContent className="space-y-4">
    {!state||!draft?<><p className="text-sm text-muted-foreground">Khởi động Ruiki Mind R29 tại cổng 3091 để điều chỉnh cấu hình thật.</p><Button variant="outline" disabled={busy||pending} onClick={async()=>{setPending(true);try{await refresh()}finally{setPending(false)}}}>Kết nối lại</Button></>:<>
      <fieldset disabled={busy||pending} className="grid min-w-0 gap-x-6 gap-y-3 sm:grid-cols-2 disabled:opacity-60">
      {choices.map(({key,label,options})=><label key={key} className="flex min-w-0 flex-col gap-2 text-sm">{label}<select aria-label={label} className="w-full rounded-md border border-border bg-card p-2" value={draft[key]} onChange={e=>setDraft({...draft,[key]:e.target.value})}>{options.map(([value,name])=><option key={value} value={value}>{name}</option>)}</select></label>)}
      <label className="flex min-w-0 flex-col gap-2 text-sm">Chế độ cảm xúc<select aria-label="Chế độ cảm xúc" className="rounded-md border border-border bg-card p-2" value={emotion} onChange={e=>setEmotion(e.target.value as MindState["emotion"])}><option value="off">Tắt</option><option value="semi">Bán phần</option><option value="on">Mở</option></select></label>
      <label className="flex flex-col gap-2 text-sm sm:col-span-2"><span className="flex justify-between">Độ biến thiên <span className="font-mono">{draft.temperature.toFixed(2)}</span></span><input className="w-full accent-primary" type="range" min="0" max="0.9" step="0.05" value={draft.temperature} onChange={e=>setDraft({...draft,temperature:Number(e.target.value)})}/></label>
      <div className="sm:col-span-2"><Button onClick={apply}>Áp dụng cấu hình</Button></div>
      </fieldset>
      <div className="flex flex-wrap items-center gap-2 border-t border-border pt-4 text-sm"><span>Trạng thái: {mood[state.mood]??state.mood}</span><select aria-label="Sự kiện biểu đạt" className="ml-auto min-w-0 rounded-md border border-border bg-card p-2" value={event} onChange={e=>setEvent(e.target.value)}><option value="neutral">Bình thường</option><option value="milestone">Có tiến triển</option><option value="work">Tập trung</option><option value="setback">Gặp trở ngại</option></select><Button variant="outline" size="sm" disabled={busy||pending} onClick={expression}>Đặt</Button></div>
      <div className="space-y-2 border-t border-border pt-3 text-sm"><p className="font-medium">Model đã cấu hình</p>{(["social","technical"] as const).map(role=><p key={role} className="break-all text-muted-foreground">{role==="social"?"Giao tiếp":"Kỹ thuật"}: {state.endpoints[role].model} · 127.0.0.1:{state.endpoints[role].port}</p>)}<p className="text-xs text-muted-foreground">Endpoint được chọn khi khởi động Mind; chưa xác nhận model sẵn sàng. Cấu hình và ngữ cảnh lưu trong RAM.</p></div>
    </>}
    {message&&<p role="status" className="text-sm text-muted-foreground">{message}</p>}
  </CardContent></Card>
}
