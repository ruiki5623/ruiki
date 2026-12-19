"use client"

import { useEffect, useState } from "react"
import { useTheme } from "next-themes"
import { ArrowUp, RotateCcw, Plus, Mic, MessageSquare, ChevronDown } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Slider } from "@/components/ui/slider"
import { useAccentColor } from "@/components/accent-provider"
import { defaultWorkspacePreferences, isHexColor, surfaceStyle, type ChatSurface, type SurfaceStyle, type WorkspacePreferences } from "@/lib/workspace-preferences"

const fields: { key: ChatSurface; label: string; auto: string }[] = [
  { key: "assistant", label: "Tin nhắn Ruiki", auto: "Theo màu bề mặt" },
  { key: "user", label: "Tin nhắn của bạn", auto: "Theo màu nhấn" },
  { key: "composer", label: "Khung nhập chat", auto: "Theo màu bề mặt" },
]

function SurfaceControls({ kind, label, auto, value, onChange }: {
  kind: ChatSurface; label: string; auto: string; value: SurfaceStyle; onChange: (value: SurfaceStyle) => void
}) {
  const { resolvedTheme } = useTheme()
  const accent = useAccentColor()
  const automatic = kind === "user" ? (isHexColor(accent) ? accent : "#3B82F6") : resolvedTheme === "light" ? "#FFFFFF" : "#1E293B"
  const current = value.color ?? automatic
  const [draft, setDraft] = useState(current)
  useEffect(() => setDraft(current), [current])
  return <div className="min-w-0 space-y-4 rounded-xl border border-border p-4">
    <div className="flex items-center justify-between gap-2">
      <h3 className="text-sm font-medium">{label}</h3>
      <Button size="sm" variant="ghost" aria-label={`Khôi phục ${label}`} onClick={() => onChange(defaultWorkspacePreferences.chat[kind])}><RotateCcw className="size-3.5" /></Button>
    </div>
    <div className="space-y-2">
      <label className="text-xs text-muted-foreground" htmlFor={`chat-color-${kind}`}>Màu nền</label>
      <div className="flex min-w-0 items-center gap-2">
        <input id={`chat-color-${kind}`} aria-label={`Màu nền ${label}`} type="color" value={current} onChange={e => onChange({ ...value, color: e.target.value.toUpperCase() })} className="h-9 w-11 shrink-0 cursor-pointer rounded-md border border-border bg-transparent p-0.5" />
        <Input aria-label={`HEX ${label}`} value={draft} maxLength={7} aria-invalid={!isHexColor(draft)} onChange={e => { setDraft(e.target.value); if (isHexColor(e.target.value)) onChange({ ...value, color: e.target.value.toUpperCase() }) }} onBlur={() => setDraft(current)} className="font-mono" />
      </div>
      <Button size="sm" variant={value.color === null ? "secondary" : "outline"} className="w-full justify-start" onClick={() => onChange({ ...value, color: null })}>{auto}</Button>
    </div>
    <div className="space-y-3">
      <div className="flex justify-between gap-2 text-xs"><span className="text-muted-foreground">Độ đục</span><span className="tabular-nums">{value.opacity}%</span></div>
      <Slider aria-label={`Độ đục ${label}`} min={0} max={100} value={[value.opacity]} onValueChange={([opacity]) => onChange({ ...value, opacity })} />
    </div>
  </div>
}

export function ChatAppearanceTab({ chat, onChange }: {
  chat: WorkspacePreferences["chat"]; onChange: (value: WorkspacePreferences["chat"]) => void
}) {
  return <Card className="ruiki-surface">
    <CardHeader><CardTitle>Tùy chỉnh chat</CardTitle><CardDescription>Chọn màu và độ đục độc lập cho từng loại. 0% trong suốt, 100% đục; chữ và nút không bị mờ.</CardDescription></CardHeader>
    <CardContent className="space-y-5">
      <div className="ruiki-wallpaper-preview relative isolate overflow-hidden rounded-xl border border-border p-4 sm:p-6" data-testid="chat-style-preview">
        <div className="ruiki-preview-wallpaper" aria-hidden="true" />
        <div className="relative mx-auto max-w-xl space-y-4">
          <article className="ruiki-chat-message ml-auto max-w-[85%] rounded-xl p-3 text-sm" style={surfaceStyle("user", chat.user)} data-testid="preview-user">
            <div className="mb-1 text-xs font-medium text-muted-foreground">Bạn</div>Chào Ruiki!
          </article>
          <article className="ruiki-chat-message rounded-xl border border-border p-3 text-sm" style={surfaceStyle("assistant", chat.assistant)} data-testid="preview-assistant">
            <div className="mb-1 text-xs font-medium text-muted-foreground">Ruiki</div>Chào bạn, hôm nay mình có thể giúp gì?
          </article>
          <div className="ruiki-chat-message space-y-3 rounded-xl border border-border p-3 text-sm" style={surfaceStyle("composer", chat.composer)} data-testid="preview-composer">
            <div className="text-muted-foreground">Nhắn tin cho Ruiki...</div>
            <div className="flex items-center gap-2 border-t border-border/50 pt-2" aria-hidden="true">
              <Plus className="size-5 text-muted-foreground" /><span className="flex-1"/>
              <span className="flex items-center gap-1.5 rounded-lg border border-border px-2 py-1.5 text-xs"><MessageSquare className="size-4"/> Chat <ChevronDown className="size-3"/></span>
              <Mic className="size-4 text-muted-foreground" />
              <span className="flex size-8 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground"><ArrowUp className="size-4" /></span>
            </div>
          </div>
        </div>
      </div>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {fields.map(field => <SurfaceControls key={field.key} kind={field.key} label={field.label} auto={field.auto} value={chat[field.key]} onChange={value => onChange({ ...chat, [field.key]: value })} />)}
      </div>
      <Button variant="outline" onClick={() => onChange(defaultWorkspacePreferences.chat)}><RotateCcw className="size-4" /> Khôi phục màu chat mặc định</Button>
    </CardContent>
  </Card>
}
