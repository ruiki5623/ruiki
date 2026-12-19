import type { Metadata } from "next"
import { ThemeProvider as ModeProvider } from "next-themes"
import { ThemeProvider } from "@/components/theme/theme-provider"
import { AccentProvider } from "@/components/accent-provider"
import { BackgroundHydrator } from "@/components/background-hydrator"
import "./globals.css"
export const metadata: Metadata = { title: "Ruiki Workspace", description: "Local-first R28 frontend preview" }
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return <html lang="vi" suppressHydrationWarning><body className="font-sans antialiased"><ModeProvider attribute="class" storageKey="ruiki-ui-mode" defaultTheme="dark" enableSystem><ThemeProvider><AccentProvider><BackgroundHydrator />{children}</AccentProvider></ThemeProvider></ModeProvider></body></html>
}
