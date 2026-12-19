"use client"

// Former standalone palette tab: retain only the independent component opacity controls.
import { useThemeContext } from "@/components/theme/theme-provider"
import { defaultOpacity, type ThemeOpacitySettings } from "@/lib/theme/theme-config"
import { Slider } from "@/components/ui/slider"
import { Button } from "@/components/ui/button"
import { RotateCcw } from "lucide-react"

export default function SettingsThemeTab() {
  const { config, setOpacity, resetToDefaults } = useThemeContext()
  const fields: { key: keyof ThemeOpacitySettings; label: string }[] = [
    { key: "sidebar", label: "Độ đục thanh bên" },
    { key: "header", label: "Độ đục thanh tiêu đề" },
    { key: "card", label: "Độ đục thẻ" },
    { key: "modal", label: "Độ đục modal (dành cho tích hợp sau)" },
  ]
  return <div className="mt-5 space-y-4 border-t border-border pt-5">
    <h4 className="text-sm font-medium">Độ đục từng thành phần</h4>
    <p className="text-xs text-muted-foreground">0% trong suốt, 100% đục. Khi bật ảnh nền, mức này kết hợp với độ đục Glass phía trên.</p>
    {fields.map(({key,label}) => <div key={key} className="space-y-2">
      <div className="flex justify-between gap-2 text-sm"><span>{label}</span><span className="tabular-nums text-muted-foreground">{Math.round(config.opacity[key]*100)}%</span></div>
      <Slider aria-label={label} min={0} max={100} step={1} value={[Math.round(config.opacity[key]*100)]} onValueChange={([v]) => setOpacity(key,v/100)}/>
    </div>)}
    <div className="flex flex-wrap gap-2">
      <Button size="sm" variant="outline" onClick={()=>fields.forEach(({key})=>setOpacity(key,defaultOpacity[key]))}><RotateCcw/> Khôi phục độ đục</Button>
      <Button size="sm" variant="ghost" onClick={resetToDefaults}>Khôi phục chủ đề & độ đục</Button>
    </div>
  </div>
}
