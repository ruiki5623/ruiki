"use client"

import { useEffect, useState } from "react"
import { useTheme } from "next-themes"

export const accentMap: Record<string, { dark: string; light: string }> = {
  blue: { dark: "#3b82f6", light: "#2563eb" },
  purple: { dark: "#7c3aed", light: "#6d28d9" },
  green: { dark: "#10b981", light: "#059669" },
  amber: { dark: "#f59e0b", light: "#d97706" },
  cyan: { dark: "#06b6d4", light: "#0891b2" },
}

const cssVarKeys = ["--primary", "--ring", "--chart-1", "--sidebar-primary", "--sidebar-ring", "--glow-blue"]

function applyAccent(accentId: string, isDark: boolean) {
  if (typeof document === "undefined") return
  // Besides presets, accept a validated CSS hex value saved by Appearance.
  if (accentId === "palette") { cssVarKeys.forEach(key => document.documentElement.style.removeProperty(key)); return }
  const customColor = /^#[0-9a-f]{6}$/i.test(accentId) ? accentId : null
  const accent = accentMap[accentId]
  if (!accent && !customColor) return
  const color = customColor || (isDark ? accent!.dark : accent!.light)
  const root = document.documentElement
  cssVarKeys.forEach((key) => root.style.setProperty(key, color))
  window.dispatchEvent(new CustomEvent("accent-change", { detail: { color } }))
}

function readAccent() {
  if (typeof window === "undefined") return "blue"
  return window.localStorage.getItem("ruiki-ui-accent") || "palette"
}

export function AccentProvider({ children }: { children: React.ReactNode }) {
  const { resolvedTheme } = useTheme()

  useEffect(() => {
    applyAccent(readAccent(), resolvedTheme === "dark")
  }, [resolvedTheme])

  useEffect(() => {
    const handler = (event: Event) => {
      const id = (event as CustomEvent).detail?.id
      if (id) applyAccent(id, resolvedTheme === "dark")
    }
    window.addEventListener("accent-set", handler)
    return () => window.removeEventListener("accent-set", handler)
  }, [resolvedTheme])

  return <>{children}</>
}

export function useAccentColor() {
  const { resolvedTheme } = useTheme()
  const [color, setColor] = useState("#3b82f6")

  useEffect(() => {
    const saved = readAccent()
    const isDark = resolvedTheme === "dark"
    setColor(/^#[0-9a-f]{6}$/i.test(saved) ? saved : (accentMap[saved]?.[isDark ? "dark" : "light"] ?? "#3b82f6"))
  }, [resolvedTheme])

  useEffect(() => {
    const handler = (event: Event) => {
      const nextColor = (event as CustomEvent).detail?.color
      if (nextColor) setColor(nextColor)
    }
    window.addEventListener("accent-change", handler)
    return () => window.removeEventListener("accent-change", handler)
  }, [])

  return color
}
