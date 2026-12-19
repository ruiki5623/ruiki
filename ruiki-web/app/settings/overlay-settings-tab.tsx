"use client"

import { PanelsTopLeft } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "@/components/ui/card"
import { Slider } from "@/components/ui/slider"
import { cn } from "@/lib/utils"
import type { WorkspacePreferences } from "@/lib/workspace-preferences"

export function OverlaySettingsTab({ value, onChange }: {
  value: WorkspacePreferences["overlay"]; onChange: (value: WorkspacePreferences["overlay"]) => void
}) {
  return <Card className="ruiki-surface">
    <CardHeader className="flex flex-row flex-nowrap items-start justify-between gap-3">
      <div className="min-w-0 flex-1 space-y-1.5">
        <CardTitle>Overlay Preview</CardTitle>
        <CardDescription>Minh họa trong cửa sổ web. Overlay Windows chưa kết nối.</CardDescription>
      </div>
      <Button type="button" role="switch" aria-checked={value.enabled} aria-label="Bật hoặc tắt overlay preview" variant="outline" size="sm" className={cn("min-w-20 shrink-0 tabular-nums", value.enabled && "border-primary/40 bg-primary/10 text-primary")} onClick={() => onChange({ ...value, enabled: !value.enabled })}>
        <span className={cn("size-2 rounded-full", value.enabled ? "bg-primary" : "bg-muted-foreground")} />{value.enabled ? "ON" : "OFF"}
      </Button>
    </CardHeader>
    <CardContent className="space-y-5">
      <div className="ruiki-wallpaper-preview relative isolate h-56 overflow-hidden rounded-xl border border-border p-4 sm:h-64" data-testid="overlay-preview">
        <div className="ruiki-preview-wallpaper" data-testid="overlay-wallpaper" aria-hidden="true" />
        <PanelsTopLeft className="relative size-6 text-muted-foreground" />
        {value.enabled && <div className="ruiki-chat-message absolute bottom-4 right-4 w-52 max-w-[calc(100%-2rem)] rounded-xl border border-border p-4 text-card-foreground" style={{ backgroundColor: `color-mix(in srgb, var(--ruiki-chat-surface) ${value.opacity}%, transparent)` }} data-testid="overlay-bubble">
          <div className="font-medium">Ruiki</div><span className="text-xs text-muted-foreground">Trợ lý nổi · Preview</span>
        </div>}
      </div>
      <div className="w-full space-y-3">
        <div className="flex items-center justify-between gap-2 text-sm"><span>Độ đục overlay</span><span className="tabular-nums text-muted-foreground">{value.opacity}%</span></div>
        <Slider aria-label="Độ đục overlay" className="w-full" min={0} max={100} value={[value.opacity]} onValueChange={([opacity]) => onChange({ ...value, opacity })} />
        <div className="flex justify-between text-xs text-muted-foreground"><span>Trong suốt</span><span>Hoàn toàn đục</span></div>
      </div>
    </CardContent>
  </Card>
}
