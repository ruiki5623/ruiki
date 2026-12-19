// One accent source; the pre-0.4.3 storage values (palette, preset ID, hex) remain valid.
import { getPresetById } from "./color-palette"

export const accentMap = {
  red: { label: "Đỏ", dark: "#EF4444", light: "#DC2626" },
  blue: { label: "Xanh dương", dark: "#3B82F6", light: "#2563EB" },
  purple: { label: "Tím", dark: "#7C3AED", light: "#6D28D9" },
  green: { label: "Xanh lá", dark: "#10B981", light: "#059669" },
  amber: { label: "Hổ phách", dark: "#F59E0B", light: "#D97706" },
  cyan: { label: "Cyan", dark: "#06B6D4", light: "#0891B2" },
} as const
export type AccentPreset = keyof typeof accentMap
export const isAccentPreset = (x: string): x is AccentPreset => Object.hasOwn(accentMap, x)
export const isAccentHex = (x: string) => /^#[0-9a-f]{6}$/i.test(x)
export const normalizeAccent = (x: string | null) => x && (isAccentPreset(x) || isAccentHex(x)) ? x : "palette"
export function resolveAccent(id: string, palette: string, mode: "light" | "dark"): string {
  if (isAccentHex(id)) return id.toUpperCase()
  if (isAccentPreset(id)) return accentMap[id][mode]
  // Preserve the old palette-only primary shade, converting HSL to HEX for all pickers.
  const hsl = getPresetById(palette).colors.primary[mode === "dark" ? 400 : 500]
  const [h,s,l] = (hsl.match(/[\d.]+/g) ?? []).map(Number)
  const a = s / 100 * Math.min(l / 100, 1 - l / 100)
  const channel = (n: number) => {
    const k = (n + h / 30) % 12
    return Math.round(255 * (l / 100 - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, "0")
  }
  return ("#" + channel(0) + channel(8) + channel(4)).toUpperCase()
}
export function accentForeground(hex: string): string {
  const [r,g,b] = hex.slice(1).match(/../g)!.map(x => {
    const v = parseInt(x,16)/255
    return v <= .04045 ? v/12.92 : ((v+.055)/1.055)**2.4
  })
  return .2126*r + .7152*g + .0722*b > .179 ? "#000000" : "#FFFFFF"
}
