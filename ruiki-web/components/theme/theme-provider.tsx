'use client';

/**
 * Theme Context + Provider
 * Lưu theme state (palette name, mode, opacity), áp dụng CSS vars, persist localStorage
 */

import { useTheme } from 'next-themes';
import React, {
  createContext,
  useContext,
  useState,
  useEffect,
  useCallback,
  useMemo,
  type ReactNode,
} from 'react';
import {
  ThemeConfig,
  ThemeOpacitySettings,
  defaultThemeConfig,
  defaultOpacity,
  loadThemeConfig,
  applyTheme,
} from '@/lib/theme/theme-config';
import { getPresetById } from '@/lib/theme/color-palette';

// --- Context type ---

interface ThemeContextValue {
  config: ThemeConfig;
  /** Đổi palette (theo preset id) */
  setPalette: (paletteId: string) => void;
  /** Chuyển chế độ sáng/tối */
  setMode: (mode: 'light' | 'dark') => void;
  /** Đặt độ trong suốt cho từng thành phần */
  setOpacity: (key: keyof ThemeOpacitySettings, value: number) => void;
  /** Khôi phục mặc định */
  resetToDefaults: () => void;
  /** Toggle light/dark */
  toggleMode: () => void;
}

const ThemeContext = createContext<ThemeContextValue | null>(null);

export function useThemeContext(): ThemeContextValue {
  const ctx = useContext(ThemeContext);
  if (!ctx) {
    throw new Error('useThemeContext phải được dùng trong ThemeProvider');
  }
  return ctx;
}

// --- Provider ---

interface ThemeProviderProps {
  children: ReactNode;
  /** Ghi đè config khởi tạo (cho testing/SSR) */
  initialConfig?: Partial<ThemeConfig>;
}

export function ThemeProvider({ children, initialConfig }: ThemeProviderProps) {
  const { resolvedTheme, setTheme } = useTheme();
  const [ready, setReady] = useState(false);
  const [config, setConfig] = useState<ThemeConfig>(() => {
    const saved = defaultThemeConfig;
    return {
      palette: initialConfig?.palette ?? saved.palette,
      mode: initialConfig?.mode ?? saved.mode,
      opacity: {
        sidebar: initialConfig?.opacity?.sidebar ?? saved.opacity.sidebar,
        header: initialConfig?.opacity?.header ?? saved.opacity.header,
        modal: initialConfig?.opacity?.modal ?? saved.opacity.modal,
        card: initialConfig?.opacity?.card ?? saved.opacity.card,
      },
    };
  });

  useEffect(() => { setConfig(loadThemeConfig()); setReady(true); }, []);
  useEffect(() => {
    if (!ready || !resolvedTheme) return;
    const mode = resolvedTheme === 'dark' ? 'dark' : 'light';
    if (config.mode !== mode) { setConfig(prev => ({ ...prev, mode })); return; }
    applyTheme(config);
  }, [config, ready, resolvedTheme]);

  // --- Actions ---

  const setPalette = useCallback((paletteId: string) => {
    // Validate preset tồn tại
    try {
      getPresetById(paletteId);
      // Accent uses the palette's CSS color when no explicit custom hex is selected.
      localStorage.removeItem('ruiki-ui-accent');
      window.dispatchEvent(new CustomEvent('accent-set', { detail: { id: 'palette' } }));
    } catch {
      console.warn(`Palette "${paletteId}" không tồn tại, dùng mặc định`);
      return;
    }
    setConfig(prev => {
      const next = { ...prev, palette: paletteId };
      return next;
    });
  }, []);

  const setMode = useCallback((mode: 'light' | 'dark') => {
    setTheme(mode);
  }, [setTheme]);

  const toggleMode = useCallback(() => {
    setTheme(resolvedTheme === 'dark' ? 'light' : 'dark');
  }, [setTheme, resolvedTheme]);

  const setOpacity = useCallback(
    (key: keyof ThemeOpacitySettings, value: number) => {
      const clamped = Math.max(0, Math.min(1, Math.round(value * 100) / 100));
      setConfig(prev => ({
        ...prev,
        opacity: { ...prev.opacity, [key]: clamped },
      }));
    },
    []
  );

  const resetToDefaults = useCallback(() => {
    localStorage.removeItem("ruiki-ui-accent");
    window.dispatchEvent(new CustomEvent("accent-set", { detail: { id: "palette" } }));
    setConfig({ ...defaultThemeConfig });
    setTheme(defaultThemeConfig.mode);
  }, [setTheme]);

  const value = useMemo<ThemeContextValue>(
    () => ({
      config,
      setPalette,
      setMode,
      setOpacity,
      resetToDefaults,
      toggleMode,
    }),
    [config, setPalette, setMode, setOpacity, resetToDefaults, toggleMode]
  );

  return (
    <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
  );
}

export default ThemeProvider;
