"use client"
// Adapted from Lab.IoT components/dashboard/sidebar.tsx (navigation, brand, active styles).
import { MessageSquare, Bot, Languages, Layers, Activity, FolderKanban, Palette, Settings, Plus, Circle, PanelLeftClose } from "lucide-react"
import { cn } from "@/lib/utils"
import { Button } from "@/components/ui/button"
export type Page = "Chat" | "Agent" | "Translate" | "Overlay" | "Project" | "Runtime" | "Appearance" | "Settings"
export type Session = { id:string; title:string; messages:{role:"user"|"assistant";text:string}[] }
const nav = [
  {id:"Chat",label:"Trò chuyện",icon:MessageSquare},{id:"Agent",label:"Agent",icon:Bot},{id:"Translate",label:"Phiên dịch",icon:Languages},{id:"Overlay",label:"Overlay",icon:Layers},
  {id:"Project",label:"Ruiki R28",icon:FolderKanban},{id:"Runtime",label:"Runtime",icon:Activity},
  {id:"Appearance",label:"Giao diện",icon:Palette},{id:"Settings",label:"Cài đặt",icon:Settings},
] as const
export function Sidebar({width,mobileOpen,page,onNavigate,onNew,sessions,sessionId,onSession}:{width:number;mobileOpen:boolean;page:Page;onNavigate:(page:Page)=>void;onNew:()=>void;sessions:Session[];sessionId:string;onSession:(id:string)=>void}) {
  function item(n:typeof nav[number]){
    const active=page===n.id
    return <li key={n.id}><button type="button" title={n.label} aria-current={active?"page":undefined} onClick={()=>onNavigate(n.id)} className={cn("iot-nav-item flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-medium transition-all duration-200",active?"bg-primary/15 text-primary":"text-muted-foreground hover:bg-sidebar-accent hover:text-sidebar-foreground")}><n.icon className="size-[18px] shrink-0"/><span className="iot-sidebar-label truncate">{n.label}</span>{active&&<span className="iot-nav-indicator ml-auto size-1.5 shrink-0 rounded-full bg-primary"/>}</button></li>
  }
  return <aside className={cn("iot-sidebar ruiki-nav fixed left-0 top-0 z-40 flex h-dvh flex-col overflow-hidden border-r border-sidebar-border bg-sidebar transition-transform duration-200 md:translate-x-0",mobileOpen?"translate-x-0":"-translate-x-full")} style={{width}}>
    <div className="iot-brand-row flex items-center gap-3 px-5 py-6"><div className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-primary/15 font-bold text-xl text-primary">R</div><div className="iot-brand-copy min-w-0"><h1 className="text-lg font-semibold tracking-tight">Ruiki</h1><p className="text-xs text-muted-foreground">Local workspace</p></div></div>
    <div className="px-3"><Button className="iot-nav-item w-full justify-start" variant="outline" onClick={onNew} title="Phiên mới"><Plus className="size-4 shrink-0"/><span className="iot-sidebar-label">Phiên mới</span></Button></div>
    <nav className="flex-1 overflow-y-auto px-3 py-4"><ul className="flex flex-col gap-1">{nav.slice(0,4).map(item)}<li className="iot-nav-separator my-3 border-t border-border/60"/>{nav.slice(4,6).map(item)}</ul>
      <div className="iot-brand-copy mt-7 px-3 text-[11px] font-medium uppercase tracking-wider text-muted-foreground">Phiên gần đây</div>
      <ul className="iot-brand-copy mt-2 flex flex-col gap-1">{sessions.filter(s=>s.messages.length).map(s=><li key={s.id}><button title={s.title} className={cn("flex w-full items-center gap-2 rounded-lg px-3 py-2 text-left text-xs text-muted-foreground hover:bg-secondary",sessionId===s.id&&page==="Chat"&&"bg-secondary text-foreground")} onClick={()=>onSession(s.id)}><MessageSquare className="size-3.5 shrink-0"/><span className="truncate">{s.title}</span></button></li>)}</ul>
    </nav>
    <nav className="px-3 pb-4"><ul className="flex flex-col gap-1">{nav.slice(6).map(item)}</ul><div className="iot-brand-copy mt-3 flex items-center gap-2 border-t border-border px-3 pt-4 text-xs text-muted-foreground"><Circle className="size-3"/> Core chưa kết nối</div></nav>
  </aside>
}
