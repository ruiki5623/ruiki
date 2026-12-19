"use client"
// Compatibility hook; ThemeProvider is now the sole writer of accent tokens.
import { useThemeContext } from "@/components/theme/theme-provider"
export function useAccentColor() { return useThemeContext().accentColor }
