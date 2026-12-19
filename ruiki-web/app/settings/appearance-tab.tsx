"use client"
import { useEffect, useState } from "react"
import { useTheme } from "next-themes"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Slider } from "@/components/ui/slider"
import { cn } from "@/lib/utils"
import { ColorStudio } from "@/components/color-studio"
const accentColors = [
  {
    id: "blue",
    label: "Blue",
    color: "#3b82f6",
    vars: {
      "--primary": "#3b82f6",
      "--ring": "#3b82f6",
      "--chart-1": "#3b82f6",
      "--sidebar-primary": "#3b82f6",
      "--sidebar-ring": "#3b82f6",
      "--glow-blue": "#3b82f6",
    },
    varsLight: {
      "--primary": "#2563eb",
      "--ring": "#2563eb",
      "--chart-1": "#2563eb",
      "--sidebar-primary": "#2563eb",
      "--sidebar-ring": "#2563eb",
      "--glow-blue": "#2563eb",
    },
  },
  {
    id: "purple",
    label: "Purple",
    color: "#7c3aed",
    vars: {
      "--primary": "#7c3aed",
      "--ring": "#7c3aed",
      "--chart-1": "#7c3aed",
      "--sidebar-primary": "#7c3aed",
      "--sidebar-ring": "#7c3aed",
      "--glow-blue": "#7c3aed",
    },
    varsLight: {
      "--primary": "#6d28d9",
      "--ring": "#6d28d9",
      "--chart-1": "#6d28d9",
      "--sidebar-primary": "#6d28d9",
      "--sidebar-ring": "#6d28d9",
      "--glow-blue": "#6d28d9",
    },
  },
  {
    id: "green",
    label: "Green",
    color: "#10b981",
    vars: {
      "--primary": "#10b981",
      "--ring": "#10b981",
      "--chart-1": "#10b981",
      "--sidebar-primary": "#10b981",
      "--sidebar-ring": "#10b981",
      "--glow-blue": "#10b981",
    },
    varsLight: {
      "--primary": "#059669",
      "--ring": "#059669",
      "--chart-1": "#059669",
      "--sidebar-primary": "#059669",
      "--sidebar-ring": "#059669",
      "--glow-blue": "#059669",
    },
  },
  {
    id: "amber",
    label: "Amber",
    color: "#f59e0b",
    vars: {
      "--primary": "#f59e0b",
      "--ring": "#f59e0b",
      "--chart-1": "#f59e0b",
      "--sidebar-primary": "#f59e0b",
      "--sidebar-ring": "#f59e0b",
      "--glow-blue": "#f59e0b",
    },
    varsLight: {
      "--primary": "#d97706",
      "--ring": "#d97706",
      "--chart-1": "#d97706",
      "--sidebar-primary": "#d97706",
      "--sidebar-ring": "#d97706",
      "--glow-blue": "#d97706",
    },
  },
  {
    id: "cyan",
    label: "Cyan",
    color: "#06b6d4",
    vars: {
      "--primary": "#06b6d4",
      "--ring": "#06b6d4",
      "--chart-1": "#06b6d4",
      "--sidebar-primary": "#06b6d4",
      "--sidebar-ring": "#06b6d4",
      "--glow-blue": "#06b6d4",
    },
    varsLight: {
      "--primary": "#0891b2",
      "--ring": "#0891b2",
      "--chart-1": "#0891b2",
      "--sidebar-primary": "#0891b2",
      "--sidebar-ring": "#0891b2",
      "--glow-blue": "#0891b2",
    },
  },
] as const

const BG_SOURCE_MAX_LENGTH = 1_600_000

function buildCssBgImage(source: string) {
  return /^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$/.test(source) ? `url("${source}")` : "none"
}

function persistBackgroundState(
  next: { enabled: boolean; image: string; fileName: string; dim: number; blur: number; zoom: number },
  imageChanged: boolean,
) {
  window.localStorage.setItem("ruiki-ui-bg-enabled", String(next.enabled))
  window.localStorage.setItem("ruiki-ui-bg-file-name", next.fileName)
  window.localStorage.setItem("--bg-dim", String(next.dim))
  window.localStorage.setItem("--bg-blur", `${next.blur}px`)
  window.localStorage.setItem("--bg-zoom", String(next.zoom))

  if (!imageChanged) return

  if (next.image === "none") {
    window.localStorage.removeItem("ruiki-ui-bg-source")
    return
  }

  window.localStorage.setItem("ruiki-ui-bg-source", next.image)
}

async function fileToDataUrl(file: File) {
  return await new Promise<string>((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(new Error("Failed to read image file"))
    reader.onload = () => resolve(String(reader.result || ""))
    reader.readAsDataURL(file)
  })
}

async function loadHtmlImage(src: string) {
  return await new Promise<HTMLImageElement>((resolve, reject) => {
    const img = new Image()
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error("Failed to load image"))
    img.src = src
  })
}

async function optimizeImageForStorage(file: File) {
  const source = await fileToDataUrl(file)
  const img = await loadHtmlImage(source)

  const canvas = document.createElement("canvas")
  const ctx = canvas.getContext("2d")
  if (!ctx) return source

  let width = img.width
  let height = img.height
  const maxEdge = 1600
  const scale = Math.min(1, maxEdge / Math.max(width, height))
  width = Math.max(1, Math.round(width * scale))
  height = Math.max(1, Math.round(height * scale))

  let quality = 0.86
  let result = source

  while (true) {
    canvas.width = width
    canvas.height = height
    ctx.clearRect(0, 0, width, height)
    ctx.drawImage(img, 0, 0, width, height)

    const encoded = canvas.toDataURL("image/webp", quality)
    result = encoded.startsWith("data:image/webp") ? encoded : source

    if (result.length <= BG_SOURCE_MAX_LENGTH) break

    if (quality > 0.52) {
      quality = Number((quality - 0.08).toFixed(2))
      continue
    }

    if (Math.max(width, height) <= 900) break

    width = Math.max(1, Math.round(width * 0.85))
    height = Math.max(1, Math.round(height * 0.85))
  }

  return result
}

export function AppearanceTab() {
  const { theme, setTheme, resolvedTheme } = useTheme()
  const lang = "vi" as string
  const [mounted, setMounted] = useState(false)
  const [uploadError, setUploadError] = useState("")
  const [activeAccent, setActiveAccent] = useState("blue")
  const [customAccent, setCustomAccent] = useState("#3b82f6")
  const [bg, setBg] = useState({ enabled: false, image: "none", fileName: "", dim: 0.35, blur: 0, zoom: 1 })
  const [compact, setCompact] = useState(false)
  const [motion, setMotion] = useState(true)
  const [collapsedSidebar, setCollapsedSidebar] = useState(false)
  const [surfaceOpacity, setSurfaceOpacity] = useState({ light: 0.82, dark: 0.66 })
  const [surfaceBlur, setSurfaceBlur] = useState({ light: 12, dark: 18 })

  const copy = lang === "vi"
    ? {
        theme: "Giao diện", active: "Đang dùng", accent: "Màu nhấn",
        background: "Nền", bgDesc: "Tải ảnh lên làm wallpaper và tinh chỉnh dim/blur. Ở giao diện tối/sáng, bề mặt sẽ hơi trong để thấy ảnh nền.",
        clear: "Clear", wallpaper: "Wallpaper", wallpaperDesc: "Bật ảnh nền tùy chỉnh",
        upload: "Tải ảnh lên", recommended: "Khuyên dùng PNG / JPG", noWallpaper: "Chưa có wallpaper",
        dim: "Dim", blur: "Blur (px)", zoom: "Zoom",
        layout: "Bố cục không gian làm việc", compact: "Chế độ thu gọn", compactDesc: "Giảm khoảng cách giữa các thành phần",
        motion: "Hiển thị hiệu ứng chuyển động", motionDesc: "Bật hiệu ứng hover và chuyển động",
        collapseSidebar: "Thu gọn thanh bên", collapseSidebarDesc: "Khởi động với thanh bên thu gọn",
        surfaceOpacity: "Độ trong suốt giao diện", surfaceOpacityDesc: "Chỉnh độ đục của card, sidebar và topbar khi bật wallpaper.",
        surfaceBlur: "Độ mờ kính giao diện", surfaceBlurDesc: "Chỉnh độ mờ nền phía sau card, sidebar và topbar để dễ nhìn hơn.",
        dark: "Tối", light: "Sáng", system: "Hệ thống",
      }
    : {
        theme: "Theme", active: "Active", accent: "Accent Color",
        background: "Background", bgDesc: "Upload a wallpaper and tune dim/blur. In light and dark themes, surfaces become slightly translucent so the wallpaper remains visible.",
        clear: "Clear", wallpaper: "Wallpaper", wallpaperDesc: "Enable a custom background image",
        upload: "Upload image", recommended: "PNG / JPG recommended", noWallpaper: "No wallpaper",
        dim: "Dim", blur: "Blur (px)", zoom: "Zoom",
        layout: "Dashboard layout", compact: "Compact mode", compactDesc: "Reduce spacing between interface elements",
        motion: "Show motion effects", motionDesc: "Enable hover and transition effects",
        collapseSidebar: "Collapse sidebar", collapseSidebarDesc: "Start with the sidebar collapsed",
        surfaceOpacity: "Surface opacity", surfaceOpacityDesc: "Adjust how translucent cards, sidebar, and the topbar become when wallpaper is enabled.",
        surfaceBlur: "Surface blur", surfaceBlurDesc: "Adjust how much the wallpaper is softened behind cards, the sidebar, and the topbar.",
        dark: "Dark", light: "Light", system: "System",
      }

  useEffect(() => {
    setMounted(true)
    const savedAccent = window.localStorage.getItem("ruiki-ui-accent") || "palette"
    setActiveAccent(savedAccent)
    if (/^#[0-9a-f]{6}$/i.test(savedAccent)) setCustomAccent(savedAccent)

    window.localStorage.removeItem("--bg-image")
    const storedSource = window.localStorage.getItem("ruiki-ui-bg-source") || "none"
    const storedEnabled = window.localStorage.getItem("ruiki-ui-bg-enabled")
    const storedDim = Number.parseFloat(window.localStorage.getItem("--bg-dim") || "0.35")
    const storedBlur = Number.parseInt((window.localStorage.getItem("--bg-blur") || "0").replace("px", ""), 10)
    const storedZoom = Number.parseFloat(window.localStorage.getItem("--bg-zoom") || "1")
    const storedName = window.localStorage.getItem("ruiki-ui-bg-file-name") || ""
    setBg({
      enabled: storedEnabled ? storedEnabled === "true" : storedSource !== "none",
      image: storedSource,
      fileName: storedName,
      dim: Number.isFinite(storedDim) ? storedDim : 0.35,
      blur: Number.isFinite(storedBlur) ? storedBlur : 0,
      zoom: Number.isFinite(storedZoom) ? storedZoom : 1,
    })

    setCompact(window.localStorage.getItem("ruiki-ui-compact") === "true")
    const savedMotion = window.localStorage.getItem("ruiki-ui-motion")
    setMotion(savedMotion === null ? true : savedMotion === "true")
    setCollapsedSidebar(window.localStorage.getItem("ruiki-ui-sidebar-collapsed") === "true")

    const storedSurfaceLight = Number.parseFloat(window.localStorage.getItem("--surface-opacity-light") || "0.82")
    const storedSurfaceDark = Number.parseFloat(window.localStorage.getItem("--surface-opacity-dark") || "0.66")
    setSurfaceOpacity({
      light: Number.isFinite(storedSurfaceLight) ? storedSurfaceLight : 0.82,
      dark: Number.isFinite(storedSurfaceDark) ? storedSurfaceDark : 0.66,
    })

    const storedSurfaceBlurLight = Number.parseFloat((window.localStorage.getItem("--surface-blur-light") || "12").replace("px", ""))
    const storedSurfaceBlurDark = Number.parseFloat((window.localStorage.getItem("--surface-blur-dark") || "18").replace("px", ""))
    setSurfaceBlur({
      light: Number.isFinite(storedSurfaceBlurLight) ? storedSurfaceBlurLight : 12,
      dark: Number.isFinite(storedSurfaceBlurDark) ? storedSurfaceBlurDark : 18,
    })
  }, [])

  const handleAccent = (id: string) => {
    setActiveAccent(id)
    const preset = accentColors.find(c => c.id === id)
    if (preset) setCustomAccent(preset.color)
    window.localStorage.setItem("ruiki-ui-accent", id)
    window.dispatchEvent(new CustomEvent("accent-set", { detail: { id } }))
  }

  const applyBackground = (next: typeof bg) => {
    setBg(next)
    setUploadError("")
    const root = document.documentElement
    const appliedImage = buildCssBgImage(next.enabled ? next.image : "none")
    root.style.setProperty("--bg-image", appliedImage)
    root.style.setProperty("--bg-dim", String(next.dim))
    root.style.setProperty("--bg-blur", `${next.blur}px`)
    root.style.setProperty("--bg-zoom", String(next.zoom))
    root.dataset.wallpaper = appliedImage !== "none" ? "1" : "0"

    try {
      const imageChanged = next.image !== bg.image || next.fileName !== bg.fileName
      persistBackgroundState(next, imageChanged)
    } catch (error) {
      if (error instanceof DOMException && error.name === "QuotaExceededError") {
        try {
          window.localStorage.removeItem("ruiki-ui-bg-source")
        } catch {}
        setUploadError(lang === "vi" ? "Ảnh nền quá lớn để lưu lâu dài. Tui đã giữ nền tạm thời cho phiên này, nhưng bạn nên dùng ảnh nhỏ hơn hoặc JPG/WebP." : "The wallpaper is too large to save permanently. It stays applied for now, but use a smaller JPG/WebP image for persistence.")
      } else {
        throw error
      }
    }
  }

  const setUiFlag = (key: string, attr: string, value: boolean, setter: (value: boolean) => void) => {
    setter(value)
    window.localStorage.setItem(key, String(value))
    document.documentElement.dataset[attr] = value ? "1" : "0"
    window.dispatchEvent(new Event("ruiki-ui-flags"))
  }

  const activeSurfaceMode = mounted && resolvedTheme === "dark" ? "dark" : "light"
  const activeSurfaceLabel = activeSurfaceMode === "dark" ? copy.dark : copy.light
  const activeSurfaceValue = activeSurfaceMode === "dark" ? surfaceOpacity.dark : surfaceOpacity.light
  const activeSurfaceBlurValue = activeSurfaceMode === "dark" ? surfaceBlur.dark : surfaceBlur.light

  const applySurfaceOpacity = (value: number) => {
    const rounded = Number(value.toFixed(2))
    const key = activeSurfaceMode === "dark" ? "--surface-opacity-dark" : "--surface-opacity-light"
    document.documentElement.style.setProperty(key, String(rounded))
    window.localStorage.setItem(key, String(rounded))
    setSurfaceOpacity((prev) => ({ ...prev, [activeSurfaceMode]: rounded }))
  }

  const applySurfaceBlur = (value: number) => {
    const rounded = Math.round(value)
    const key = activeSurfaceMode === "dark" ? "--surface-blur-dark" : "--surface-blur-light"
    document.documentElement.style.setProperty(key, `${rounded}px`)
    window.localStorage.setItem(key, `${rounded}px`)
    setSurfaceBlur((prev) => ({ ...prev, [activeSurfaceMode]: rounded }))
  }

  const themeOptions = [
    { id: "dark", label: copy.dark, bg: "#0f172a" },
    { id: "light", label: copy.light, bg: "#ffffff" },
    { id: "system", label: copy.system, bg: "linear-gradient(135deg, #0f172a 50%, #ffffff 50%)" },
  ]

  return (
    <div className="flex flex-col gap-5">
      <div className="rounded-xl border border-border bg-card p-6">
        <h3 className="mb-4 text-sm font-semibold text-foreground">{copy.theme}</h3>
        <div className="grid grid-cols-3 gap-3">
          {themeOptions.map((item) => {
            const isActive = mounted && theme === item.id
            return (
              <button
                key={item.id}
                onClick={() => setTheme(item.id)}
                className={cn(
                  "flex flex-col items-center gap-2 rounded-xl border p-4 transition-all",
                  isActive
                    ? "border-primary bg-primary/5 shadow-[0_0_15px_rgba(59,130,246,0.1)]"
                    : "border-border hover:border-primary/30"
                )}
              >
                <div className="h-16 w-full rounded-lg border border-border" style={{ background: item.bg }} />
                <span className="text-xs font-medium text-foreground">{item.label}</span>
                {isActive && <span className="text-[10px] text-primary">{copy.active}</span>}
              </button>
            )
          })}
        </div>
        <div className="mt-5 flex flex-wrap items-center gap-3 border-t border-border pt-4">
          <label className="text-sm text-muted-foreground" htmlFor="custom-accent">Màu tự chọn</label>
          <input id="custom-accent" type="color" value={/^#[0-9a-f]{6}$/i.test(customAccent) ? customAccent : "#A7B7E4"} onChange={(event) => setCustomAccent(event.target.value)} className="h-9 w-12 cursor-pointer rounded border border-border bg-transparent p-1" />
          <Input value={customAccent} maxLength={7} onChange={(event) => setCustomAccent(event.target.value)} className="h-9 w-28 font-mono text-xs" aria-label="Custom accent hex" />
          <Button type="button" variant="outline" disabled={!/^#[0-9a-f]{6}$/i.test(customAccent)} onClick={() => handleAccent(customAccent)}>Áp dụng màu này</Button>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h3 className="mb-4 text-sm font-semibold text-foreground">{copy.accent}</h3>
        <div className="flex flex-wrap gap-3">
          {accentColors.map((c) => {
            const isActive = activeAccent === c.id
            return (
              <button
                key={c.id}
                onClick={() => handleAccent(c.id)}
                className={cn(
                  "flex flex-col items-center gap-1.5 rounded-lg p-2 transition-all",
                  isActive ? "bg-secondary" : "hover:bg-secondary/50"
                )}
              >
                <div
                  className={cn(
                    "h-8 w-8 rounded-full transition-all",
                    isActive ? "ring-2 ring-foreground ring-offset-2 ring-offset-card scale-110" : ""
                  )}
                  style={{ backgroundColor: c.color, boxShadow: isActive ? `0 0 12px ${c.color}50` : "" }}
                />
                <span className="text-[10px] text-muted-foreground">{c.label}</span>
              </button>
            )
          })}
        </div>
        <ColorStudio color={customAccent} onChange={(color) => { setCustomAccent(color); handleAccent(color) }} />
      </div>

      <div className="rounded-xl border border-border bg-card/80 p-6 backdrop-blur-xl">
        <div className="mb-5 flex items-start justify-between gap-4">
          <div>
            <h3 className="text-sm font-semibold text-foreground">{copy.background}</h3>
            <p className="mt-1 text-xs text-muted-foreground">{copy.bgDesc}</p>
          </div>
          <Button type="button" variant="outline" className="border-border" onClick={() => applyBackground({ enabled: false, image: "none", fileName: "", dim: 0.35, blur: 0, zoom: 1 })}>
            {copy.clear}
          </Button>
        </div>

        <div className="grid gap-6 md:grid-cols-3">
          <div className="space-y-3">
            <div className="overflow-hidden rounded-xl border border-border bg-secondary/40">
              <div
                className="h-28 w-full"
                style={{
                  backgroundImage: bg.image === "none" ? "linear-gradient(135deg, rgba(148,163,184,.15), rgba(148,163,184,.05))" : buildCssBgImage(bg.image),
                  backgroundSize: "cover",
                  backgroundPosition: "center",
                  transform: `scale(${bg.zoom})`,
                  filter: `blur(${bg.blur}px)`,
                }}
              />
              <div className="flex items-center justify-between gap-2 px-3 py-2 text-xs text-muted-foreground">
                <span className="truncate">{bg.fileName || copy.noWallpaper}</span>
                <span className={cn("h-2 w-2 rounded-full", bg.enabled && bg.image !== "none" ? "bg-success" : "bg-muted")} />
              </div>
            </div>
          </div>

          <div className="space-y-4 md:col-span-2">
            <div className="flex items-center justify-between rounded-lg border border-border bg-secondary/40 px-4 py-3">
              <div>
                <p className="text-sm text-foreground">{copy.wallpaper}</p>
                <p className="text-xs text-muted-foreground">{copy.wallpaperDesc}</p>
              </div>
              <Switch aria-label={copy.wallpaper} checked={bg.enabled} onCheckedChange={(value) => applyBackground({ ...bg, enabled: value })} />
            </div>

            <div className="flex items-center gap-3">
              <input
                id="bg-upload"
                type="file"
                accept="image/png,image/jpeg,image/webp"
                className="hidden"
                onChange={async (event) => {
                  const input = event.currentTarget
                  const file = input.files?.[0]
                  if (!file) return
                  if (!["image/png", "image/jpeg", "image/webp"].includes(file.type) || file.size > 15 * 1024 * 1024) { setUploadError("Chọn PNG, JPG hoặc WebP không quá 15 MB."); input.value = ""; return }
                  try {
                    const optimizedSource = await optimizeImageForStorage(file)
                    applyBackground({ ...bg, enabled: true, image: optimizedSource, fileName: file.name })
                  } catch {
                    setUploadError(lang === "vi" ? "Không thể xử lý ảnh nền này. Hãy thử ảnh khác." : "This wallpaper could not be processed. Try another image.")
                  } finally {
                    input.value = ""
                  }
                }}
              />
              <Button type="button" variant="outline" className="border-border" onClick={() => document.getElementById("bg-upload")?.click()}>
                {copy.upload}
              </Button>
              <p className="truncate text-xs text-muted-foreground">{bg.fileName || copy.recommended}</p>
            </div>
            {uploadError ? <p className="text-xs text-amber-400">{uploadError}</p> : null}

            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <GlassSlider label={copy.dim} value={bg.dim} min={0} max={0.8} step={0.01} format={(v) => v.toFixed(2)} onChange={(value) => applyBackground({ ...bg, dim: value })} />
              <GlassSlider label={copy.blur} value={bg.blur} min={0} max={20} step={1} format={(v) => `${Math.round(v)}`} onChange={(value) => applyBackground({ ...bg, blur: Math.round(value) })} />
              <div className="md:col-span-2">
                <GlassSlider label={copy.zoom} value={bg.zoom} min={1} max={1.6} step={0.01} format={(v) => v.toFixed(2)} onChange={(value) => applyBackground({ ...bg, zoom: value })} />
              </div>
              <div className="md:col-span-2 rounded-lg border border-border/60 bg-secondary/25 px-4 py-4">
                <div className="mb-3">
                  <p className="text-sm text-foreground">{copy.surfaceOpacity} · {activeSurfaceLabel}</p>
                  <p className="text-xs text-muted-foreground">{copy.surfaceOpacityDesc}</p>
                </div>
                <GlassSlider label={copy.surfaceOpacity} value={activeSurfaceValue} min={0.45} max={0.98} step={0.01} format={(v) => v.toFixed(2)} onChange={applySurfaceOpacity} />
                <div className="mt-4">
                  <div className="mb-3">
                    <p className="text-sm text-foreground">{copy.surfaceBlur} · {activeSurfaceLabel}</p>
                    <p className="text-xs text-muted-foreground">{copy.surfaceBlurDesc}</p>
                  </div>
                  <GlassSlider label={copy.surfaceBlur} value={activeSurfaceBlurValue} min={0} max={32} step={1} format={(v) => `${Math.round(v)}px`} onChange={applySurfaceBlur} />
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="rounded-xl border border-border bg-card p-6">
        <h3 className="mb-4 text-sm font-semibold text-foreground">{copy.layout}</h3>
        <div className="flex flex-col gap-4">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-foreground">{copy.compact}</p>
              <p className="text-xs text-muted-foreground">{copy.compactDesc}</p>
            </div>
            <Switch aria-label={copy.compact} checked={compact} onCheckedChange={(value) => setUiFlag("ruiki-ui-compact", "compact", value, setCompact)} />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-foreground">{copy.motion}</p>
              <p className="text-xs text-muted-foreground">{copy.motionDesc}</p>
            </div>
            <Switch aria-label={copy.motion} checked={motion} onCheckedChange={(value) => setUiFlag("ruiki-ui-motion", "motion", value, setMotion)} />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <p className="text-sm text-foreground">{copy.collapseSidebar}</p>
              <p className="text-xs text-muted-foreground">{copy.collapseSidebarDesc}</p>
            </div>
            <Switch aria-label={copy.collapseSidebar} checked={collapsedSidebar} onCheckedChange={(value) => setUiFlag("ruiki-ui-sidebar-collapsed", "sidebarCollapsed", value, setCollapsedSidebar)} />
          </div>
        </div>
      </div>
    </div>
  )
}

function GlassSlider({
  label,
  value,
  min,
  max,
  step,
  format,
  onChange,
}: {
  label: string
  value: number
  min: number
  max: number
  step: number
  format: (value: number) => string
  onChange: (value: number) => void
}) {
  return (
    <div className="space-y-2 max-w-lg">
      <div className="flex items-center justify-between">
        <p className="text-sm text-foreground">{label}</p>
        <p className="tabular-nums text-xs text-muted-foreground">{format(value)}</p>
      </div>
      <Slider aria-label={label} value={[value]} min={min} max={max} step={step} onValueChange={(values) => onChange(values[0] ?? value)} />
    </div>
  )
}

