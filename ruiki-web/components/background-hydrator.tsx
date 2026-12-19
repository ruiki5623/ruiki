"use client"

import { useEffect } from "react"

const BG_VARS = ["--bg-dim", "--bg-blur", "--bg-zoom", "--surface-opacity-light", "--surface-opacity-dark", "--surface-blur-light", "--surface-blur-dark"] as const
const UI_FLAGS = [
  { key: "ruiki-ui-compact", attr: "compact" },
  { key: "ruiki-ui-motion", attr: "motion" },
  { key: "ruiki-ui-sidebar-collapsed", attr: "sidebarCollapsed" },
] as const

function setWallpaperFlag(root: HTMLElement) {
  const img = getComputedStyle(root).getPropertyValue("--bg-image")?.trim()
  root.dataset.wallpaper = img && img !== "none" ? "1" : "0"
}

export function BackgroundHydrator() {
  useEffect(() => {
    try {
      const root = document.documentElement
      for (const v of BG_VARS) {
        const stored = localStorage.getItem(v)
        if (stored) root.style.setProperty(v, stored)
      }
      const storedSource = localStorage.getItem("ruiki-ui-bg-source")
      const storedEnabled = localStorage.getItem("ruiki-ui-bg-enabled")
      const legacyBgImage = localStorage.getItem("--bg-image")
      if (legacyBgImage) localStorage.removeItem("--bg-image")
      if (storedSource && /^data:image\/(png|jpeg|webp);base64,[A-Za-z0-9+/=]+$/.test(storedSource) && storedEnabled === "true") root.style.setProperty("--bg-image", storedSource === "none" ? "none" : `url("${storedSource}")`)
      if (storedEnabled === "false") root.style.setProperty("--bg-image", "none")

      for (const item of UI_FLAGS) {
        const stored = localStorage.getItem(item.key)
        if (stored === null) continue
        root.dataset[item.attr] = stored === "true" ? "1" : "0"
      }

      setWallpaperFlag(root)
    } catch {}

    const id = window.requestAnimationFrame(() => setWallpaperFlag(document.documentElement))
    return () => window.cancelAnimationFrame(id)
  }, [])

  return null
}
