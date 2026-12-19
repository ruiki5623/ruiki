/**
 * Bảng màu (Color Palette) cho Lab.IoT
 * Định nghĩa các bộ màu với 10 mức shade (50-900) và các preset
 */

export type ColorShade = 50 | 100 | 200 | 300 | 400 | 500 | 600 | 700 | 800 | 900;

export type SemanticColor = 'primary' | 'secondary' | 'accent' | 'success' | 'warning' | 'danger' | 'info';

export type PaletteTokens = Record<SemanticColor, Record<ColorShade, string>>;

export interface PalettePreset {
  id: string;
  name: string;
  description: string;
  colors: PaletteTokens;
}

// --- Hàm sinh shade từ màu gốc (HSL-based) ---

function hsl(h: number, s: number, l: number): string {
  return `hsl(${Math.round(h)}, ${Math.round(s)}%, ${Math.round(l)}%)`;
}

function oklch(l: number, c: number, h: number): string {
  return `oklch(${l.toFixed(3)} ${c.toFixed(3)} ${Math.round(h)})`;
}

export function generateShades(
  baseHue: number,
  baseSat: number
): Record<ColorShade, string> {
  return {
    50:  hsl(baseHue, baseSat, 97),
    100: hsl(baseHue, baseSat, 93),
    200: hsl(baseHue, baseSat, 85),
    300: hsl(baseHue, baseSat, 72),
    400: hsl(baseHue, baseSat, 60),
    500: hsl(baseHue, baseSat, 48),
    600: hsl(baseHue, baseSat, 40),
    700: hsl(baseHue, baseSat, 32),
    800: hsl(baseHue, baseSat, 24),
    900: hsl(baseHue, baseSat, 16),
  };
}

// --- Hàm sinh toàn bộ palette dựa trên primary hue ---

export function generatePalette(primaryHue: number, primarySat: number): PaletteTokens {
  return {
    primary:   generateShades(primaryHue, primarySat),
    secondary: generateShades(220, 15),
    accent:    generateShades(primaryHue + 30, primarySat + 5),
    success:   generateShades(142, 72),
    warning:   generateShades(36, 100),
    danger:    generateShades(0, 84),
    info:      generateShades(200, 80),
  };
}

// --- Các preset ---

export const palettePresets: PalettePreset[] = [
  {
    id: 'default',
    name: 'Mặc định',
    description: 'Tông xanh trung tính, phù hợp mọi loại dashboard',
    colors: generatePalette(215, 65),
  },
  {
    id: 'blue',
    name: 'Xanh Dương',
    description: 'Tông xanh dương đậm, chuyên nghiệp',
    colors: generatePalette(225, 75),
  },
  {
    id: 'purple',
    name: 'Tím',
    description: 'Tông tím hiện đại, sáng tạo',
    colors: generatePalette(270, 60),
  },
  {
    id: 'green',
    name: 'Xanh Lá',
    description: 'Tông xanh lá tự nhiên, dễ chịu',
    colors: generatePalette(160, 55),
  },
];

export function getPresetById(id: string): PalettePreset {
  return palettePresets.find(p => p.id === id) ?? palettePresets[0];
}

export const defaultPalette = palettePresets[0];
