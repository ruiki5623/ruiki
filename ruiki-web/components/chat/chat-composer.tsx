"use client"

import { useEffect, useRef, useState } from "react"
import { ArrowUp, Bot, ChevronDown, File, MessageSquare, Mic, Plus, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import type { MindRole } from "@/lib/mind"
import { surfaceStyle, type SurfaceStyle } from "@/lib/workspace-preferences"

export type ChatMode = "chat" | "agent"
export type AttachmentPreview = { id: string; name: string; size: number }
const MAX_ATTACHMENTS = 8

export function ChatComposer({ text, onTextChange, mode, onModeChange, onSend, surface, busy=false, mindRole="social", onMindRoleChange }:  {
  text: string
  onTextChange: (value: string) => void
  mode: ChatMode
  onModeChange: (value: ChatMode) => void
  onSend: (attachments: AttachmentPreview[]) => void
  surface: SurfaceStyle
  busy?: boolean
  mindRole?: MindRole
  onMindRoleChange?: (value: MindRole)=>void
}) {
  const [attachments, setAttachments] = useState<AttachmentPreview[]>([])
  const [attachmentStatus, setAttachmentStatus] = useState("")
  const filePicker = useRef<HTMLInputElement>(null)
  const textarea = useRef<HTMLTextAreaElement>(null)
  const ModeIcon = mode === "agent" ? Bot : MessageSquare

  useEffect(() => {
    const field = textarea.current
    if (!field) return
    field.style.height = "auto"
    field.style.height = Math.max(54, Math.min(field.scrollHeight, 180)) + "px"
  }, [text])

  function submit() {
    if (busy || (!text.trim() && !attachments.length)) return
    onSend(attachments)
    setAttachments([])
    setAttachmentStatus("")
  }

  function addAttachments(files: FileList | null) {
    if (!files?.length) return
    const slots = MAX_ATTACHMENTS - attachments.length
    const added = Array.from(files).slice(0, Math.max(0, slots)).map(file => ({
      id: crypto.randomUUID(), name: file.name, size: file.size,
    }))
    setAttachments(prev => [...prev, ...added].slice(0, MAX_ATTACHMENTS))
    setAttachmentStatus(files.length > slots
      ? "Tối đa 8 tệp cho mỗi tin nhắn preview."
      : "Chỉ xem tên tệp; nội dung chưa được tải hoặc đọc.")
  }

  return <div data-testid="chat-composer" className="ruiki-chat-message rounded-2xl border border-border p-3 shadow-sm" style={surfaceStyle("composer", surface)}>
    {attachments.length > 0 && <div className="mb-2 flex flex-wrap gap-2 px-1" aria-label="Tệp đính kèm preview">
      {attachments.map(file => <div key={file.id} className="flex min-w-0 max-w-full items-center gap-2 rounded-lg border border-border bg-background/20 px-2 py-1 text-xs">
        <File className="size-4 shrink-0 text-muted-foreground" />
        <span className="max-w-[160px] truncate" title={file.name}>{file.name}</span>
        <Button type="button" variant="ghost" size="icon-sm" className="size-6" aria-label={`Bỏ tệp ${file.name}`} onClick={() => setAttachments(prev => prev.filter(item => item.id !== file.id))}><X className="size-3" /></Button>
      </div>)}
    </div>}
    {attachments.length > 0 && <p role="status" className="px-2 pb-1 text-xs text-muted-foreground">{attachmentStatus || "Tên tệp preview; nội dung không được gửi."}</p>}
    <textarea ref={textarea} aria-label="Nhập yêu cầu" placeholder={mode === "agent" ? "Giao tác vụ cho Ruiki..." : "Nhắn tin cho Ruiki..."} className="block min-h-[54px] w-full resize-none overflow-y-auto bg-transparent px-2 py-2 text-sm outline-none" rows={2} value={text} onChange={e => onTextChange(e.target.value)} onKeyDown={e => {
      if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); submit() }
    }} />
    <div className="flex min-w-0 flex-wrap items-center gap-1.5 border-t border-border/50 pt-2">
      <input ref={filePicker} type="file" multiple hidden aria-label="Chọn tệp preview" onChange={e => {
        addAttachments(e.currentTarget.files)
        e.currentTarget.value = ""
      }} />
      <Button type="button" aria-label="Đính kèm tệp preview" title="Chọn tệp (chỉ lưu tên trong phiên demo)" variant="ghost" size="icon" className="rounded-xl" onClick={() => filePicker.current?.click()} disabled={attachments.length >= MAX_ATTACHMENTS}><Plus className="size-5" /></Button>
      <span className="min-w-0 flex-1" />
      {mode==="chat"&&onMindRoleChange?<select aria-label="Vai trò model" title="Chọn model giao tiếp hoặc hỏi đáp kỹ thuật" disabled={busy} className="max-w-[110px] rounded-lg border border-border bg-card px-2 py-1.5 text-xs" value={mindRole} onChange={e=>onMindRoleChange(e.target.value as MindRole)}><option value="social">Giao tiếp</option><option value="technical">Kỹ thuật</option></select>:<span className="hidden text-xs text-muted-foreground sm:inline">Local</span>}
      <div className={cn("relative flex h-9 shrink-0 items-center gap-1.5 rounded-lg border border-border px-2.5 text-sm focus-within:ring-2 focus-within:ring-ring", mode === "agent" && "border-primary/40 bg-primary/10 text-primary")}>
        <ModeIcon aria-hidden="true" className="size-4 shrink-0 pointer-events-none" />
        <span aria-hidden="true" className="pointer-events-none font-medium">{mode === "agent" ? "Agent" : "Chat"}</span>
        <ChevronDown aria-hidden="true" className="size-3.5 pointer-events-none text-muted-foreground" />
        <select aria-label="Chế độ trò chuyện" className="absolute inset-0 h-full w-full cursor-pointer opacity-0" value={mode} onChange={e => onModeChange(e.target.value === "agent" ? "agent" : "chat")}>
          <option value="chat">Chat</option>
          <option value="agent">Agent</option>
        </select>
      </div>
      <span title="Giọng nói chưa kết nối trong bản preview" className="shrink-0">
        <Button type="button" aria-label="Micro — chưa kết nối" variant="ghost" size="icon" className="rounded-xl" disabled><Mic className="size-4" /></Button>
      </span>
      <Button type="button" aria-label="Gửi" title="Gửi yêu cầu" disabled={busy || (!text.trim() && !attachments.length)} onClick={submit} size="icon" className="rounded-xl"><ArrowUp className="size-5" /></Button>
    </div>
  </div>
}
