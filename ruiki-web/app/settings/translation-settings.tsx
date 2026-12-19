"use client"

import { ScanText, MousePointer2, Keyboard, Languages, ArrowRight, Replace } from "lucide-react"
import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Slider } from "@/components/ui/slider"
import { cn } from "@/lib/utils"
import { languages, translationModes, type TranslationPreferences } from "@/lib/translation-preferences"

const modeIcons = { selection: MousePointer2, region: ScanText, replace: Replace, manual: Keyboard }

export function TranslationSettings({ value, onChange }: {
  value: TranslationPreferences
  onChange: (value: TranslationPreferences) => void
}) {
  const source = languages.find(l => l.id === (value.source === "auto" ? "en" : value.source))!
  const target = languages.find(l => l.id === value.target)!
  const replacing = value.enabled && value.mode === "replace"
  const [text, setText] = useState("")
  const [status, setStatus] = useState("")
  return <Card className="ruiki-surface scroll-mt-24" id="translation-settings">
    <CardHeader className="flex flex-row items-start justify-between gap-3">
      <div className="min-w-0 space-y-1.5">
        <CardTitle className="flex items-center gap-2"><Languages className="size-4"/>Phiên dịch · Preview</CardTitle>
        <CardDescription>Cấu hình giao diện phiên dịch. Core chưa kết nối; không chụp màn hình hoặc dịch thật.</CardDescription>
      </div>
      <Button type="button" role="switch" aria-checked={value.enabled} aria-label="Bật hoặc tắt phiên dịch preview" variant="outline" size="sm" className={cn("min-w-20 shrink-0",value.enabled&&"border-primary/40 bg-primary/10 text-primary")} onClick={()=>{onChange({...value,enabled:!value.enabled});setStatus("")}}>
        <span className={cn("size-2 rounded-full",value.enabled?"bg-primary":"bg-muted-foreground")}/>{value.enabled?"ON":"OFF"}
      </Button>
    </CardHeader>
    <CardContent className="space-y-6">
      <div className="ruiki-wallpaper-preview relative isolate min-h-52 overflow-hidden rounded-xl border border-border p-4 sm:p-6" data-testid="translation-preview">
        <div className="ruiki-preview-wallpaper" data-testid="translation-wallpaper" aria-hidden="true"/>
        <div className="relative mx-auto max-w-xl space-y-3">
          <div className="flex items-center justify-between gap-2 text-xs text-muted-foreground"><span>{translationModes.find(m=>m.id===value.mode)?.label}</span><span>Mô phỏng</span></div>
          <div data-testid="translation-source" className={cn("rounded-lg border border-border bg-card p-4 text-sm",value.enabled&&value.mode==="region"&&"outline-2 outline-dashed outline-primary outline-offset-2",replacing&&"ruiki-chat-message border-primary/40")} style={replacing?{backgroundColor:`color-mix(in srgb, var(--ruiki-chat-surface) ${value.opacity}%, transparent)`}:undefined}>
            <div className="mb-2 text-xs text-muted-foreground">{replacing ? target.label : source.label}</div>
            <span data-testid={replacing?"translation-replacement":"translation-original"} className={cn(value.enabled&&value.mode==="selection"&&"rounded bg-primary/20 px-1")}>{replacing?target.sample:source.sample}</span>
          </div>
          {value.enabled&&!replacing&&<div className="ruiki-chat-message ml-auto max-w-sm rounded-lg border border-border p-4" style={{backgroundColor:`color-mix(in srgb, var(--ruiki-chat-surface) ${value.opacity}%, transparent)`}} data-testid="translation-result">
            <div className="mb-2 flex flex-wrap items-center gap-2 text-xs text-muted-foreground"><Languages className="size-4 text-primary"/>{source.label}<ArrowRight className="size-3"/>{target.label}</div>
            <p className="text-sm font-medium">{target.sample}</p>
            <p className="mt-2 text-xs text-muted-foreground">Bản dịch mẫu cố định</p>
          </div>}
          {replacing&&<p className="text-xs text-muted-foreground">Bản dịch mẫu thay tại chỗ. Không sửa văn bản của ứng dụng gốc.</p>}
          {!value.enabled&&<p className="text-xs text-muted-foreground" data-testid="translation-off">Preview đang tắt.</p>}
        </div>
      </div>
      <div className="space-y-3">
        <h3 className="text-sm font-semibold">Chế độ dịch</h3>
        <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
          {translationModes.map(mode=>{const Icon=modeIcons[mode.id];return <button type="button" key={mode.id} aria-pressed={value.mode===mode.id} onClick={()=>{onChange({...value,mode:mode.id});setStatus("")}} className={cn("flex min-w-0 items-start gap-3 rounded-lg border border-border p-3 text-left hover:bg-secondary",value.mode===mode.id&&"border-primary bg-primary/5")}><Icon className="mt-0.5 size-4 shrink-0 text-primary"/><span className="min-w-0"><span className="block text-sm font-medium">{mode.label}</span><span className="mt-1 block text-xs text-muted-foreground">{mode.description}</span></span></button>})}
        </div>
      </div>
      <div className="grid min-w-0 gap-4 sm:grid-cols-2">
        <label className="flex min-w-0 flex-col gap-2 text-sm">Ngôn ngữ nguồn
          <select aria-label="Ngôn ngữ nguồn" className="min-w-0 rounded-md border border-border bg-card p-2" value={value.source} onChange={e=>onChange({...value,source:e.target.value as TranslationPreferences["source"]})}><option value="auto">Tự nhận diện (dự kiến)</option>{languages.map(l=><option key={l.id} value={l.id}>{l.label}</option>)}</select>
        </label>
        <label className="flex min-w-0 flex-col gap-2 text-sm">Ngôn ngữ đích
          <select aria-label="Ngôn ngữ đích" className="min-w-0 rounded-md border border-border bg-card p-2" value={value.target} onChange={e=>onChange({...value,target:e.target.value as TranslationPreferences["target"]})}>{languages.map(l=><option key={l.id} value={l.id}>{l.label}</option>)}</select>
        </label>
      </div>
      {value.mode==="manual"&&<div className="space-y-2"><label htmlFor="translation-text" className="text-sm">Văn bản cần dịch</label><textarea id="translation-text" value={text} onChange={e=>{setText(e.target.value);setStatus("")}} className="min-h-24 w-full rounded-lg border border-border bg-background p-3 text-sm" placeholder="Nhập nội dung..."/><Button disabled={!value.enabled||!text.trim()} onClick={()=>setStatus("Chưa thể dịch: Ruiki Core chưa kết nối.")}>Dịch</Button>{status&&<p role="status" className="text-xs text-muted-foreground">{status}</p>}</div>}
      <div className="space-y-2"><div className="flex justify-between gap-2 text-sm"><span>Độ đục khung dịch</span><span className="text-muted-foreground tabular-nums">{value.opacity}%</span></div><Slider aria-label="Độ đục khung dịch" min={0} max={100} value={[value.opacity]} onValueChange={([opacity])=>onChange({...value,opacity})}/></div>
      <div className="space-y-3 border-t border-border pt-5">
        <div><h3 className="text-sm font-semibold">Language packs</h3><p className="mt-1 text-xs text-muted-foreground">Chọn gói ưu tiên cho tích hợp sau. Chưa xác minh cài đặt hoặc tải gói từ Core.</p></div>
        <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-3">{languages.map(l=><label key={l.id} className="flex min-w-0 items-center gap-3 rounded-lg border border-border p-3 text-sm"><input type="checkbox" aria-label={`Ưu tiên gói ${l.label}`} className="size-4 shrink-0 accent-primary" checked={value.packs.includes(l.id)} onChange={e=>onChange({...value,packs:e.target.checked?[...value.packs,l.id]:value.packs.filter(id=>id!==l.id)})}/><span className="min-w-0"><span className="block">{l.label}</span><span className="block text-xs text-muted-foreground">Chưa xác minh</span></span></label>)}</div>
      </div>
    </CardContent>
  </Card>
}
