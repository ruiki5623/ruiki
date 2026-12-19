import { resolveAccent, accentForeground } from "./accent";
/**
 * Theme Config — Quản lý chế độ sáng/tối, độ trong suốt, CSS variables
 * Sinh CSS variables tự động dựa trên palette + mode + opacity
 */

import {
  PaletteTokens,
  ColorShade,
  SemanticColor,
  getPresetById,
  defaultPalette,
} from './color-palette';

// --- Types ---

export interface ThemeOpacitySettings {
  sidebar: number; // 0.0 - 1.0
  header: number;
  modal: number;
  card: number;
}

export interface ThemeConfig {
  palette: string;
  mode: 'light' | 'dark';
  opacity: ThemeOpacitySettings;
}

export const defaultOpacity: ThemeOpacitySettings = {
  sidebar: 1.0,
  header: 0.95,
  modal: 0.98,
  card: 1.0,
};

export const defaultThemeConfig: ThemeConfig = {
  palette: 'default',
  mode: 'dark',
  opacity: { ...defaultOpacity },
};

// --- Storage ---

const STORAGE_KEY = 'ruiki-ui-theme-config';

export function loadThemeConfig(): ThemeConfig {
  if (typeof window === 'undefined') return { ...defaultThemeConfig };
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return { ...defaultThemeConfig };
    const parsed = JSON.parse(raw) as Partial<ThemeConfig>;
    return {
      palette: parsed.palette ?? defaultThemeConfig.palette,
      mode: parsed.mode ?? defaultThemeConfig.mode,
      opacity: {
        sidebar: parsed.opacity?.sidebar ?? defaultOpacity.sidebar,
        header: parsed.opacity?.header ?? defaultOpacity.header,
        modal: parsed.opacity?.modal ?? defaultOpacity.modal,
        card: parsed.opacity?.card ?? defaultOpacity.card,
      },
    };
  } catch {
    return { ...defaultThemeConfig };
  }
}

export function saveThemeConfig(config: ThemeConfig): void {
  if (typeof window === 'undefined') return;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(config));
  } catch {
    // localStorage không khả dụng (private browsing, v.v.)
  }
}

// --- CSS Variables generation ---

function colorVarName(color: SemanticColor, shade: ColorShade): string {
  return `--color-${color}-${shade}`;
}

function opacityToHex(opacity: number): string {
  const hex = Math.round(Math.max(0, Math.min(1, opacity)) * 255)
    .toString(16)
    .padStart(2, '0');
  return hex;
}

/**
 * Chuyển hsl string thành hsla với opacity
 */
function toHsla(hslStr: string, opacity: number): string {
  const match = hslStr.match(/hsl\(([\d.]+),\s*([\d.]+)%,\s*([\d.]+)%\)/);
  if (!match) return hslStr;
  return `hsla(${match[1]}, ${match[2]}%, ${match[3]}%, ${opacity.toFixed(2)})`;
}

interface CssVarEntry {
  name: string;
  value: string;
}

export function generateCssVariables(
  palette: PaletteTokens,
  mode: 'light' | 'dark',
  opacity: ThemeOpacitySettings
): { lightVars: CssVarEntry[]; darkVars: CssVarEntry[] } {
  const lightVars: CssVarEntry[] = [];
  const darkVars: CssVarEntry[] = [];

  const shades: ColorShade[] = [50, 100, 200, 300, 400, 500, 600, 700, 800, 900];
  const semanticColors: SemanticColor[] = [
    'primary',
    'secondary',
    'accent',
    'success',
    'warning',
    'danger',
    'info',
  ];

  // -- Ánh xạ shade light ↔ dark (đảo ngược) --
  const lightToDarkMap: Record<number, number> = {
    50: 900,
    100: 800,
    200: 700,
    300: 600,
    400: 500,
    500: 400,
    600: 300,
    700: 200,
    800: 100,
    900: 50,
  };

  // Sinh các biến màu
  for (const color of semanticColors) {
    for (const shade of shades) {
      const varName = colorVarName(color, shade);
      const darkShade = lightToDarkMap[shade] as ColorShade;

      lightVars.push({ name: varName, value: palette[color][shade] });
      darkVars.push({ name: varName, value: palette[color][darkShade] });
    }
  }

  // -- Surface colors (background, text, border) --
  const surfaceLight: CssVarEntry[] = [
    { name: '--color-bg-base', value: 'hsl(220, 20%, 98%)' },
    { name: '--color-bg-elevated', value: 'hsl(0, 0%, 100%)' },
    { name: '--color-bg-inset', value: 'hsl(220, 20%, 94%)' },
    { name: '--color-text-primary', value: 'hsl(220, 20%, 10%)' },
    { name: '--color-text-secondary', value: 'hsl(220, 15%, 40%)' },
    { name: '--color-text-muted', value: 'hsl(220, 10%, 60%)' },
    { name: '--color-border-base', value: 'hsl(220, 15%, 88%)' },
    { name: '--color-border-strong', value: 'hsl(220, 15%, 75%)' },
    { name: '--color-shadow', value: 'hsla(220, 20%, 10%, 0.08)' },
  ];

  const surfaceDark: CssVarEntry[] = [
    { name: '--color-bg-base', value: 'hsl(220, 20%, 6%)' },
    { name: '--color-bg-elevated', value: 'hsl(220, 20%, 10%)' },
    { name: '--color-bg-inset', value: 'hsl(220, 20%, 4%)' },
    { name: '--color-text-primary', value: 'hsl(220, 15%, 92%)' },
    { name: '--color-text-secondary', value: 'hsl(220, 10%, 65%)' },
    { name: '--color-text-muted', value: 'hsl(220, 10%, 45%)' },
    { name: '--color-border-base', value: 'hsl(220, 15%, 18%)' },
    { name: '--color-border-strong', value: 'hsl(220, 15%, 28%)' },
    { name: '--color-shadow', value: 'hsla(0, 0%, 0%, 0.3)' },
  ];

  lightVars.push(...surfaceLight);
  darkVars.push(...surfaceDark);

  // -- Opacity variables --
  const opacityVars: CssVarEntry[] = [
    { name: '--opacity-sidebar', value: opacity.sidebar.toString() },
    { name: '--opacity-header', value: opacity.header.toString() },
    { name: '--opacity-modal', value: opacity.modal.toString() },
    { name: '--opacity-card', value: opacity.card.toString() },
  ];
  lightVars.push(...opacityVars);
  darkVars.push(...opacityVars);

  // -- Surface với opacity --
  function addSurfaceOpacity(
    opacityKey: string,
    opacityValue: number,
    target: CssVarEntry[]
  ): void {
    target.push(
      { name: `--surface-${opacityKey}`, value: toHsla('hsl(0, 0%, 100%)', opacityValue) }
    );
  }

  addSurfaceOpacity('sidebar', opacity.sidebar, lightVars);
  addSurfaceOpacity('header', opacity.header, lightVars);
  addSurfaceOpacity('modal', opacity.modal, lightVars);
  addSurfaceOpacity('card', opacity.card, lightVars);

  // Dark mode surface opacity: dùng màu tối
  function addSurfaceOpacityDark(
    opacityKey: string,
    opacityValue: number,
    target: CssVarEntry[]
  ): void {
    target.push(
      { name: `--surface-${opacityKey}`, value: toHsla('hsl(220, 20%, 8%)', opacityValue) }
    );
  }

  addSurfaceOpacityDark('sidebar', opacity.sidebar, darkVars);
  addSurfaceOpacityDark('header', opacity.header, darkVars);
  addSurfaceOpacityDark('modal', opacity.modal, darkVars);
  addSurfaceOpacityDark('card', opacity.card, darkVars);

  return { lightVars, darkVars };
}

// --- Áp dụng CSS variables vào DOM ---

export function applyTheme(config: ThemeConfig, accentId: string): void {
  if (typeof document === 'undefined') return;

  const palette = getPresetById(config.palette).colors;
  const { lightVars, darkVars } = generateCssVariables(
    palette,
    config.mode,
    config.opacity
  );

  const root = document.documentElement;
  const color = resolveAccent(accentId, config.palette, config.mode);
  // All interactive accent aliases derive from this one value in globals.css.
  root.style.setProperty('--primary', color);
  root.style.setProperty('--primary-foreground', accentForeground(color));
  // Replace the old palette shades too; no stale purple shade when a custom hue wins.
  for (const vars of [lightVars, darkVars]) {
    const shades = [50,100,200,300,400,500,600,700,800,900];
    const mixes = [94,85,67,45,22,0,14,30,48,64];
    for (const [i, shade] of shades.entries()) {
      const value = mixes[i] === 0 ? color : `color-mix(in srgb, ${i < 5 ? 'white' : 'black'} ${mixes[i]}%, ${color})`;
      for (const family of ['primary','accent']) {
        const entry = vars.find(v => v.name === `--color-${family}-${shade}`);
        if (entry) entry.value = value;
      }
    }
  }

  // Gỡ biến cũ
  const existingStyle = document.querySelector('[data-theme-style]');
  if (existingStyle) existingStyle.remove();

  // Tạo style element chứa cả light và dark
  const style = document.createElement('style');
  style.setAttribute('data-theme-style', 'true');

  const lightCss = lightVars.map(v => `  ${v.name}: ${v.value};`).join('\n');
  const darkCss = darkVars.map(v => `  ${v.name}: ${v.value};`).join('\n');

  style.textContent = `
:root {
${lightCss}
}

[data-theme="dark"] {
${darkCss}
}
`;

  document.head.appendChild(style);

  // Set data-theme attribute
  root.setAttribute('data-theme', config.mode);

  // Save
  saveThemeConfig(config);
}
