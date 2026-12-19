"use client"

import { useEffect, useState } from "react"
import { defaultTranslation, normalizeTranslation, type TranslationPreferences } from "./translation-preferences"

export type ChatSurface = "assistant" | "user" | "composer"
export type SurfaceStyle = { color: string | null; opacity: number }
export type WorkspacePreferences = {
  chat: Record<ChatSurface, SurfaceStyle>
  overlay: { enabled: boolean; opacity: number }
  translation: TranslationPreferences
}

const KEY = "ruiki-ui-workspace-preferences-v1"
export const defaultWorkspacePreferences: WorkspacePreferences = {
  chat: {
    assistant: { color: null, opacity: 66 },
    user: { color: null, opacity: 10 },
    composer: { color: null, opacity: 66 },
  },
  overlay: { enabled: true, opacity: 95 },
  translation: defaultTranslation,
}

export const isHexColor = (value: unknown): value is string =>
  typeof value === "string" && /^#[0-9a-f]{6}$/i.test(value)

function percent(value: unknown, fallback: number) {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.max(0, Math.min(100, Math.round(value)))
    : fallback
}

export function normalizeWorkspacePreferences(value: unknown): WorkspacePreferences {
  const input = value && typeof value === "object" ? value as Partial<WorkspacePreferences> : {}
  const surface = (key: ChatSurface): SurfaceStyle => {
    const stored = input.chat?.[key]
    const fallback = defaultWorkspacePreferences.chat[key]
    return {
      color: isHexColor(stored?.color) ? stored.color.toUpperCase() : null,
      opacity: percent(stored?.opacity, fallback.opacity),
    }
  }
  return {
    chat: { assistant: surface("assistant"), user: surface("user"), composer: surface("composer") },
    translation: normalizeTranslation(input.translation),
    overlay: {
      enabled: typeof input.overlay?.enabled === "boolean" ? input.overlay.enabled : true,
      opacity: percent(input.overlay?.opacity, 95),
    },
  }
}

// Never overwrite saved values during hydration. Storage failure leaves the live UI usable.
export function useWorkspacePreferences() {
  const [preferences, setPreferences] = useState(defaultWorkspacePreferences)
  const [ready, setReady] = useState(false)
  const [storageError, setStorageError] = useState(false)
  useEffect(() => {
    try {
      const raw = localStorage.getItem(KEY)
      if (raw) setPreferences(normalizeWorkspacePreferences(JSON.parse(raw)))
    } catch { setStorageError(true) }
    finally { setReady(true) }
  }, [])
  useEffect(() => {
    if (!ready) return
    try {
      localStorage.setItem(KEY, JSON.stringify(preferences))
      setStorageError(false)
    } catch { setStorageError(true) }
  }, [preferences, ready])
  return { preferences, setPreferences, storageError }
}

export function surfaceStyle(kind: ChatSurface, value: SurfaceStyle): React.CSSProperties {
  const color = value.color ?? (kind === "user" ? "var(--primary)" : "var(--ruiki-chat-surface)")
  // Only the background changes opacity. Glyphs, controls and text remain opaque.
  return { backgroundColor: `color-mix(in srgb, ${color} ${value.opacity}%, transparent)` }
}
