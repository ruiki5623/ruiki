"use client"
// Adapted from original Lab.IoT DashboardLayout: resizable sidebar, mobile drawer, app-bg.
import { useEffect, useRef, useState } from "react"
import { PanelLeft, PanelRight, Menu } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Sidebar, type Page, type Session } from "./sidebar"
export function DashboardLayout({children,page,onNavigate,onNew,sessions,sessionId,onSession}:{children:React.ReactNode;page:Page;onNavigate:(page:Page)=>void;onNew:()=>void;sessions:Session[];sessionId:string;onSession:(id:string)=>void}) {
  const [sidebarWidth,setSidebarWidth]=useState(248),[mobileNavOpen,setMobileNavOpen]=useState(false),[collapsed,setCollapsed]=useState(false),[runtime,setRuntime]=useState(false)
  const resizeRef=useRef<{startX:number;width:number}|null>(null)
  useEffect(()=>{const raw=localStorage.getItem("ruiki-ui-sidebar-width");if(raw&&Number.isFinite(Number(raw)))setSidebarWidth(Math.max(210,Math.min(340,Number(raw))));const sync=()=>setCollapsed(document.documentElement.dataset.sidebarCollapsed==="1");sync();const observer=new MutationObserver(sync);observer.observe(document.documentElement,{attributes:true,attributeFilter:["data-sidebar-collapsed"]});return()=>observer.disconnect()},[])
  useEffect(()=>setMobileNavOpen(false),[page])
  const toggle=()=>{const next=!collapsed;document.documentElement.dataset.sidebarCollapsed=next?"1":"0";localStorage.setItem("ruiki-ui-sidebar-collapsed",String(next));setCollapsed(next)}
  const width=collapsed?84:sidebarWidth
  return <div className="app-bg flex min-h-dvh overflow-x-hidden bg-background">
    {mobileNavOpen&&<button aria-label="Đóng menu" className="fixed inset-0 z-30 bg-black/50 md:hidden" onClick={()=>setMobileNavOpen(false)}/>}
    <Sidebar width={width} mobileOpen={mobileNavOpen} page={page} onNavigate={p=>{onNavigate(p);setMobileNavOpen(false)}} onNew={()=>{onNew();setMobileNavOpen(false)}} sessions={sessions} sessionId={sessionId} onSession={id=>{onSession(id);setMobileNavOpen(false)}}/>
    {!collapsed&&<div className="ruiki-resize fixed top-0 z-50 hidden h-dvh w-1.5 cursor-col-resize hover:bg-primary/30 md:block" style={{left:sidebarWidth-3}} onPointerDown={e=>{resizeRef.current={startX:e.clientX,width:sidebarWidth};e.currentTarget.setPointerCapture(e.pointerId)}} onPointerMove={e=>{if(!resizeRef.current)return;const next=Math.max(210,Math.min(340,resizeRef.current.width+e.clientX-resizeRef.current.startX));setSidebarWidth(next);localStorage.setItem("ruiki-ui-sidebar-width",String(Math.round(next)))}} onPointerUp={()=>resizeRef.current=null} onPointerCancel={()=>resizeRef.current=null} title="Thay đổi độ rộng thanh bên"/>}
    <div className="iot-main flex min-w-0 flex-1 flex-col" style={{marginLeft:width}}>
      <header className="iot-topbar sticky top-0 z-20 flex h-16 shrink-0 items-center gap-3 border-b border-border bg-background/80 px-5 backdrop-blur-xl">
        <Button aria-label="Mở menu" variant="ghost" size="icon" className="md:hidden" onClick={()=>setMobileNavOpen(v=>!v)}><Menu/></Button>
        <Button aria-label="Thu gọn thanh bên" variant="ghost" size="icon" className="hidden md:inline-flex" onClick={toggle}><PanelLeft/></Button>
        <span className="text-sm font-medium">{page==="Chat"?"Workspace":page==="Appearance"?"Appearance Studio":page}</span><span className="flex-1"/><span className="hidden text-xs text-muted-foreground sm:block">R28 · Preview</span><Button variant="ghost" size="icon" aria-label="Runtime panel" onClick={()=>setRuntime(v=>!v)}><PanelRight/></Button>
      </header>
      <div className="flex flex-1 min-w-0"><main className="iot-main-content min-w-0 flex-1 p-4 md:p-6">{children}</main>{runtime&&<aside className="fixed right-0 top-16 z-30 w-60 border-l border-border bg-sidebar p-5 shadow-xl lg:sticky lg:top-16 lg:self-start lg:shadow-none"><h2 className="font-semibold">Runtime</h2><p className="my-3 text-xs text-muted-foreground">Backend chưa kết nối</p>{["CPU","RAM","GPU / VRAM","RAEE","Evidence Gate"].map(x=><div key={x} className="flex justify-between border-b border-border py-3 text-xs">{x}<span className="text-muted-foreground">—</span></div>)}</aside>}</div>
    </div>
  </div>
}
