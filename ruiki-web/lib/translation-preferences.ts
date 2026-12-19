// Frontend preferences only. Availability of actual language packs must come from Core.
export const languages = [
  { id: "vi", label: "Tiếng Việt", sample: "Chào mừng đến với Ruiki." },
  { id: "en", label: "English", sample: "Welcome to Ruiki." },
  { id: "ja", label: "日本語", sample: "Ruikiへようこそ。" },
  { id: "zh", label: "中文", sample: "欢迎使用 Ruiki。" },
  { id: "ko", label: "한국어", sample: "Ruiki에 오신 것을 환영합니다." },
  { id: "fr", label: "Français", sample: "Bienvenue dans Ruiki." },
] as const

export const translationModes = [
  { id: "selection", label: "Văn bản bôi đen", description: "Dịch đoạn chữ đang được chọn." },
  { id: "region", label: "Vùng màn hình", description: "Dịch chữ trong vùng màn hình được khoanh." },
  { id: "replace", label: "Thay thế văn bản", description: "Hiển thị bản dịch ngay vị trí chữ gốc." },
  { id: "manual", label: "Nhập văn bản", description: "Nhập nội dung cần dịch trực tiếp." },
] as const

type Language = typeof languages[number]["id"]
type Mode = typeof translationModes[number]["id"]
export type TranslationPreferences = {
  enabled: boolean
  mode: Mode
  source: Language | "auto"
  target: Language
  packs: Language[]
  opacity: number
}
export const defaultTranslation: TranslationPreferences = {
  enabled: false, mode: "selection", source: "auto", target: "vi", packs: ["vi", "en"], opacity: 95,
}
const isLanguage = (value: unknown): value is Language => languages.some(l => l.id === value)
export function normalizeTranslation(value: unknown): TranslationPreferences {
  const input = value && typeof value === "object" ? value as Partial<TranslationPreferences> : {}
  return {
    enabled: typeof input.enabled === "boolean" ? input.enabled : defaultTranslation.enabled,
    mode: translationModes.some(m => m.id === input.mode) ? input.mode! : defaultTranslation.mode,
    source: input.source === "auto" || isLanguage(input.source) ? input.source : defaultTranslation.source,
    target: isLanguage(input.target) ? input.target : defaultTranslation.target,
    packs: Array.isArray(input.packs) ? [...new Set(input.packs.filter(isLanguage))] : [...defaultTranslation.packs],
    opacity: typeof input.opacity === "number" && Number.isFinite(input.opacity) ? Math.max(0, Math.min(100, Math.round(input.opacity))) : defaultTranslation.opacity,
  }
}
