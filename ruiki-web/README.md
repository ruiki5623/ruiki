# Ruiki Workspace 0.4.7 — Lab.IoT native frontend port

**R29 integration:** this original Glass workspace now connects to the
loopback Mind service (3091) through a bounded Next.js bridge. The standalone
Mind lab is retained for diagnostics, not the default workspace. See
[the R29 integration and Windows launch guide](../docs/research/r29-glass-integration.md).
The historical preview notes below describe earlier versions.

Independent local-first frontend preview based on Ruiki R28 integration candidate
`90075e14bb2cfd594714d54a21b82cb68b41fe3f`. It does not change the Python Core,
the baseline, model launcher, native desktop UI, or evidence gates.

## Run on Windows (Node 24 recommended)

From the repository root:

```powershell
Set-Location .\ruiki-web
npm ci
npm run build
npm run start
```

Open http://127.0.0.1:3090. Stop with Ctrl+C. For development use `npm run dev`.
The host is loopback-only. Port 3090 is intentionally separate from model port 8080.
No admin, no global PATH changes. Node.js/npm must already be installed.

## Source provenance and changes

Owner-provided archive `labiot_v0.14.1_alpha_auth_fixed(2).zip`.
SHA-256: 337f9f64ad13874c219d618360e08b39a25cfcb52f9a0240a6d7bfee4702ea29.

- Original `app/globals.css`, `components/ui/{button,card,input,label,slider,switch}.tsx`,
  `lib/utils.ts`, `lib/theme/{theme-config,color-palette}.ts`.
- Actual AppearanceTab extracted from `app/settings/page.tsx` including local
  wallpaper compression, preview, CSS variables, storage, dim/blur/zoom,
  opacity, layout density, motion and sidebar preferences.
- Original theme settings and theme/accent/background providers adapted
  to use a consistent next-themes mode and isolated Ruiki browser storage keys.
- Dashboard sidebar/layout adapted from original Lab.IoT components.
  IoT and authentication provider dependencies removed; session navigation substituted.
- RGB/HSV wheel and seven harmonies added as a React component based on the
  owner's LED Studio implementation; no ESP32 commands are sent.
- No IoT backend, credentials, .env, remote relay, telemetry SDK, device
  control, user data or IoT authentication code was copied.
- Wallpaper input is restricted to local PNG/JPEG/WebP up to 15 MB; original
  storage optimization shrinks images for browser persistence.

## Verification

Linux sandbox, Node 24.24.0, npm 11.21.3:
- npm install (lockfile generated) — PASS
- npm run typecheck — PASS
- npm run build — PASS
- loopback HTTP — 200
- Chromium headless smoke test — PASS: chat preview, navigation, dark/light,
  custom accent, wallpaper upload and reload persistence, glass blur,
  sidebar collapse and reload persistence, 390px horizontal overflow,
  no page errors.
- Visual screenshots reviewed at 1366 x 768. No Windows/native tests yet.

Test reproduction (with Python Playwright and a compatible Chromium installed):
```powershell
# Keep npm run start active in a separate terminal
python tests/smoke.py
```
Optional environment variable CHROMIUM_PATH selects the browser executable.
The script uses a synthetic four-quadrant image and does not access your files.

## 0.4.1 — chat and overlay settings

- The sidebar has one Settings entry. Settings → Appearance contains the
  original Lab.IoT appearance and palette controls plus a Chat tab.
- Chat: independent HEX/color-picker background and 0–100% opacity for
  Ruiki messages, user messages, and the composer. Changes are live in the
  preview and the existing workspace; text/controls stay opaque.
- Settings → Overlay: explicit ON/OFF preview switch, full-width 0–100%
  opacity slider, and a bottom-right crop of the active wallpaper using the
  existing CSS variables (dim, blur, zoom). A theme gradient is shown when
  wallpaper is disabled; no duplicate wallpaper is stored.
- Chat appearance and overlay preview settings persist in browser localStorage,
  separately from existing Lab.IoT appearance preferences. Chat content
  still remains in memory only.
- Chromium regression passes independent colors and opacity, saved settings,
  overlay ON/OFF, cropped background, full-width slider, mobile overflow,
  and no page errors. Native Windows overlay is still not connected.

## 0.4.2 — compact chat composer

- Agent is now a mode in the composer, not a sidebar destination. The
  mode selection belongs to the active in-memory session and switching it
  preserves that session's messages. New sessions start in Chat mode.
- Composer includes a file picker (+), Chat/Agent selector, offline mic
  indicator, and accent-colored send action. Attachments are metadata-only
  previews (name/size); files are never read or uploaded, and nothing
  executes. The mic is disabled until a voice adapter connects.
- Existing chat background and opacity preferences apply to the new composer.
  The text area grows with input, capped at 180 CSS pixels.

## 0.4.3 — vertical settings and unified accent

- Lab.IoT-style vertical settings navigation: Chung, Giao diện & Glass,
  Chat and Overlay. Narrow screens stack the vertical menu above the content.
- One theme section combines the mode, color presets (including red), custom
  HEX/HSV/RGB/harmonies, wallpaper, Glass, and per-component opacity.
  Removed the redundant palette/mode tab; modal opacity is still reserved
  for future integration.
- ThemeProvider is the sole writer of the effective accent. Legacy palette-only
  preferences and explicit preset/HEX selections retain their precedence.
  Primary, accent shades, ring, sidebar, glow, and button hover follow the
  resolved accent. Native color picker and color harmony swatches intentionally
  show their own colors; semantic warning/error/success colors, uploaded
  wallpaper, and explicitly customized chat surfaces are independent.
- All existing localStorage keys are retained; old palette/opacity and custom
  accent settings are read without a reset. Browser regression includes legacy
  purple palette + red custom accent, red/purple switching, light/dark,
  opacity changes, persistence, vertical navigation and mobile sizing.
- Verification: production build, TypeScript and Chromium smoke passed.

## 0.4.4 — faithful Lab.IoT settings layout

- Match the original owner's Lab.IoT settings structure: unframed transparent
  208px vertical navigation, 24px column gap, full available content width,
  accent only on the selected item and standard hover for inactive items.
- Preserve the existing Ruiki settings groups and theme storage; no new Core
  controls or Lab.IoT-specific MQTT/remote-access features.
- Smoke coverage checks the unframed menu and full width on a 1920px display.

## 0.4.5 — Runtime and interpreter preferences

- Runtime is part of Settings → Chung. The top-bar shortcut opens the same
  section, not a separate status panel. No fabricated performance metrics.
- Appearance → Phiên dịch includes an ON/OFF preview, selection/region/manual
  modes, source and target language, opacity, and preferred language packs.
  The wallpaper sample uses the existing clipped preview, and stays local.
- The preview uses a fixed sample sentence in Vietnamese, English, Japanese,
  Chinese, Korean and French. No screen capture, OCR, AI translation or pack
  downloads happen; actual language availability must be verified by Core.
- Translation preferences persist using the existing workspace storage key,
  with backward-compatible defaults. Preview starts OFF for existing users.
  Manual text is not persisted or sent anywhere.

## 0.4.6 — sticky settings navigation

- The outer workspace clips horizontal overflow without becoming a scroll
  container, so the settings navigation and top bar follow document scrolling.
- Desktop settings menu stays below the header; if the viewport is unusually
  short, its own menu can scroll. Mobile retains the stacked layout.
- Browser regression checks sticky positioning while scrolling 1000/1500px
  and clicking another settings category while scrolled down.

## 0.4.7 — in-place translation preview

- Added a fourth interpreter mode: Thay thế văn bản. The translated sample
  occupies the original text slot, without a separate result bubble.
  Toggling preview OFF restores the original sample.
- Mode is persisted with existing translation preferences. No changes to
  source applications, screen capture, clipboard or real OCR/translation.

## Boundaries / next checkpoint

This is a runnable frontend preview, not a live assistant. Chat responses,
translation, overlay and runtime intentionally show offline status. The existing
R28 model/desktop bridge is not a public web API. Do not connect directly to
the model port or bypass the existing product/evidence/confirmation boundary.
Before real integration, Codex should design a narrow, authenticated loopback
adapter around the existing product bridge, preserve human confirmation of
actions, and rerun R28 regression on Windows. The modal opacity setting is
reserved for future dialogs. Named personal preset import/export, image color
extraction, native Mica/Acrylic and physical LED control are not implemented.
Browser configuration is persisted locally; chat sessions are in-memory only.
