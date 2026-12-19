"use client"
import { useEffect, useRef, useState } from "react"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { Slider } from "@/components/ui/slider"

type HSV = [number, number, number]
const harmonies: Record<string, number[]> = { "Tương đồng": [-30,0,30], "Bổ túc":[0,180], "Bộ ba":[0,120,240], "Bổ túc xen kẽ":[0,150,210], "Bộ bốn":[0,60,180,240], "Đơn sắc":[0,0,0,0], "Gradient":[0,15,30,45,60,75] }
export function hsvToRgb(h:number,s:number,v:number):number[] {
  h=((h%360)+360)%360; s/=100; v/=100
  const c=v*s,x=c*(1-Math.abs((h/60)%2-1)),m=v-c
  return (h<60?[c,x,0]:h<120?[x,c,0]:h<180?[0,c,x]:h<240?[0,x,c]:h<300?[x,0,c]:[c,0,x]).map(n=>Math.round((n+m)*255))
}
const toHex=(rgb:number[])=>"#"+rgb.map(x=>x.toString(16).padStart(2,"0")).join("").toUpperCase()
function toHSV(hex:string):HSV {
  if (!/^#[0-9a-f]{6}$/i.test(hex)) return [220,55,85]
  const [r,g,b]=hex.slice(1).match(/../g)!.map(x=>parseInt(x,16)/255),mx=Math.max(r,g,b),mn=Math.min(r,g,b),d=mx-mn
  return [d?((mx===r?(g-b)/d:mx===g?(b-r)/d+2:(r-g)/d+4)*60+360)%360:0,mx?d/mx*100:0,mx*100]
}
export function ColorStudio({color,onChange}:{color:string,onChange:(value:string)=>void}) {
  const [hsv,setHSV]=useState<HSV>(()=>toHSV(color)), [harmony,setHarmony]=useState("Tương đồng")
  const wheel=useRef<HTMLCanvasElement>(null), image=useRef<ImageData|null>(null), last=useRef(color)
  const [h,s,v]=hsv, rgb=hsvToRgb(h,s,v), hex=toHex(rgb)
  useEffect(()=>{if(color!==last.current){last.current=color;setHSV(toHSV(color))}},[color])
  useEffect(()=>{
    const ctx=wheel.current?.getContext("2d"); if(!ctx)return
    if(!image.current){const img=ctx.createImageData(224,224);for(let y=0;y<224;y++)for(let x=0;x<224;x++){const dx=x-112,dy=y-112,d=Math.hypot(dx,dy);if(d<=107)img.data.set([...hsvToRgb(Math.atan2(dy,dx)*180/Math.PI,d/107*100,100),255],(y*224+x)*4)}image.current=img}
    ctx.putImageData(image.current,0,0);ctx.beginPath();ctx.arc(112+Math.cos(h*Math.PI/180)*s*1.07,112+Math.sin(h*Math.PI/180)*s*1.07,6,0,Math.PI*2);ctx.strokeStyle="#111";ctx.lineWidth=4;ctx.stroke();ctx.strokeStyle="#fff";ctx.lineWidth=2;ctx.stroke()
  },[h,s])
  const change=(next:HSV,exact?:string)=>{setHSV(next);const value=exact||toHex(hsvToRgb(...next));last.current=value;onChange(value)}
  const pick=(e:React.PointerEvent<HTMLCanvasElement>)=>{const r=e.currentTarget.getBoundingClientRect(),x=(e.clientX-r.left)*224/r.width-112,y=(e.clientY-r.top)*224/r.height-112;change([(Math.atan2(y,x)*180/Math.PI+360)%360,Math.min(100,Math.hypot(x,y)/107*100),v])}
  return <div className="mt-5 border-t border-border pt-5">
    <div className="grid min-w-0 gap-6 sm:grid-cols-[minmax(170px,224px)_minmax(0,1fr)]">
      <div className="flex flex-col items-center gap-3"><canvas aria-label="Vòng màu HSV; dùng thanh Hue và Saturation nếu sử dụng bàn phím" ref={wheel} width={224} height={224} className="w-full max-w-[224px] touch-none cursor-crosshair" onPointerDown={e=>{e.currentTarget.setPointerCapture(e.pointerId);pick(e)}} onPointerMove={e=>{if(e.currentTarget.hasPointerCapture(e.pointerId))pick(e)}}/><div className="flex w-full items-center gap-2"><span className="size-8 rounded-md border border-border" style={{background:hex}}/><code className="text-xs">{hex}</code></div></div>
      <div className="min-w-0 space-y-4">
      {["Hue","Saturation","Value"].map((name,i)=><div className="space-y-2" key={name}><div className="flex justify-between text-xs"><span>{name}</span><span className="tabular-nums text-muted-foreground">{Math.round(hsv[i])}{i===0?"°":"%"}</span></div><Slider aria-label={name} min={0} max={i===0?359:100} value={[Math.min(i===0?359:100,Math.round(hsv[i]))]} onValueChange={([n])=>{const next=[...hsv] as HSV;next[i]=n;change(next)}}/></div>)}
      <div className="grid grid-cols-3 gap-2">{["R","G","B"].map((name,i)=><label key={name} className="space-y-1 text-xs"><span>{name}</span><Input aria-label={name} type="number" value={rgb[i]} min={0} max={255} onChange={e=>{const n=Number(e.target.value);if(!Number.isFinite(n))return;const a=[...rgb];a[i]=Math.max(0,Math.min(255,Math.round(n)));const value=toHex(a);change(toHSV(value),value)}}/></label>)}</div>
      <Button variant="outline" size="sm" onClick={()=>change([Math.random()*360,65,90])}>Màu ngẫu nhiên</Button>
      </div>
    </div>
    <div className="mt-5 space-y-3"><label className="flex flex-wrap items-center justify-between gap-2 text-sm">Phối màu<select aria-label="Phối màu" className="rounded-md border bg-card p-2 text-sm" value={harmony} onChange={e=>setHarmony(e.target.value)}>{Object.keys(harmonies).map(n=><option key={n}>{n}</option>)}</select></label>
    <div className="flex gap-2">{harmonies[harmony].map((offset,i)=>{const value=toHex(hsvToRgb(h+offset,s,harmony==="Đơn sắc"?v*(.4+i*.2):v));return <button key={i} title={value} aria-label={"Áp màu "+value} className="h-10 min-w-0 flex-1 rounded-md border border-border transition hover:scale-105" style={{background:value}} onClick={()=>change(toHSV(value),value)}/>})}</div></div>
  </div>
}
