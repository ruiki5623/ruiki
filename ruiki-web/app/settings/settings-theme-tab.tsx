'use client';

/**
 * Settings Theme Tab — Giao diện chọn preset màu, chế độ sáng/tối, độ trong suốt
 */

import React from 'react';
import { useThemeContext } from '@/components/theme/theme-provider';
import { palettePresets } from '@/lib/theme/color-palette';
import type { ThemeOpacitySettings } from '@/lib/theme/theme-config';

// --- Swatch preview nhỏ ---

function ColorSwatch({ color, label }: { color: string; label: string }) {
  return (
    <span
      className="inline-block w-4 h-4 rounded-full border border-gray-300 dark:border-gray-600 align-middle mr-1"
      style={{ backgroundColor: color }}
      title={label}
    />
  );
}

function PalettePreview({ presetId }: { presetId: string }) {
  const preset = palettePresets.find(p => p.id === presetId);
  if (!preset) return null;
  const primary = preset.colors.primary;
  return (
    <span className="inline-flex gap-[2px] align-middle ml-1">
      <span
        className="w-3 h-3 rounded-sm"
        style={{ backgroundColor: primary[300] }}
      />
      <span
        className="w-3 h-3 rounded-sm"
        style={{ backgroundColor: primary[500] }}
      />
      <span
        className="w-3 h-3 rounded-sm"
        style={{ backgroundColor: primary[700] }}
      />
    </span>
  );
}

// --- Slider component nhúng ---

function OpacitySlider({
  label,
  value,
  onChange,
}: {
  label: string;
  value: number;
  onChange: (v: number) => void;
}) {
  return (
    <div className="flex items-center gap-3 py-1.5">
      <span className="w-20 text-sm text-[var(--color-text-secondary)]">
        {label}
      </span>
      <input
        type="range"
        min="0"
        max="1"
        step="0.05"
        value={value}
        onChange={e => onChange(parseFloat(e.target.value))}
        className="flex-1 h-2 rounded-full appearance-none cursor-pointer
                   bg-[var(--color-border-base)]
                   [&::-webkit-slider-thumb]:appearance-none
                   [&::-webkit-slider-thumb]:w-4 [&::-webkit-slider-thumb]:h-4
                   [&::-webkit-slider-thumb]:rounded-full
                   [&::-webkit-slider-thumb]:bg-[var(--color-primary-500)]
                   [&::-webkit-slider-thumb]:cursor-pointer
                   [&::-webkit-slider-thumb]:shadow-sm
                   dark:[&::-webkit-slider-thumb]:bg-[var(--color-primary-400)]"
      />
      <span className="w-10 text-right text-sm text-[var(--color-text-muted)] tabular-nums">
        {Math.round(value * 100)}%
      </span>
    </div>
  );
}

// --- Tab chính ---

export default function SettingsThemeTab() {
  const { config, setPalette, setMode, setOpacity, resetToDefaults } =
    useThemeContext();

  const opacityKeys: { key: keyof ThemeOpacitySettings; label: string }[] = [
    { key: 'sidebar', label: 'Thanh bên' },
    { key: 'header', label: 'Tiêu đề' },
    { key: 'modal', label: 'Modal (dành cho tích hợp sau)' },
    { key: 'card', label: 'Thẻ (card)' },
  ];

  return (
    <div className="space-y-8 max-w-2xl">
      {/* --- Preset màu --- */}
      <section>
        <h3 className="text-lg font-semibold text-[var(--color-text-primary)] mb-3">
          Bảng màu
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          {palettePresets.map(preset => (
            <button
              key={preset.id}
              onClick={() => setPalette(preset.id)}
              className={`
                flex items-center gap-3 p-3 rounded-lg border text-left transition-all duration-150
                ${
                  config.palette === preset.id
                    ? 'border-[var(--color-primary-500)] bg-[var(--color-primary-50)] dark:bg-[var(--color-primary-900)] ring-2 ring-[var(--color-primary-200)] dark:ring-[var(--color-primary-800)]'
                    : 'border-[var(--color-border-base)] hover:border-[var(--color-border-strong)] bg-[var(--color-bg-elevated)]'
                }
              `}
            >
              <div className="shrink-0">
                <PalettePreview presetId={preset.id} />
              </div>
              <div className="min-w-0">
                <div className="text-sm font-medium text-[var(--color-text-primary)]">
                  {preset.name}
                </div>
                <div className="text-xs text-[var(--color-text-muted)] truncate">
                  {preset.description}
                </div>
              </div>
            </button>
          ))}
        </div>
      </section>

      {/* --- Chế độ sáng/tối --- */}
      <section>
        <h3 className="text-lg font-semibold text-[var(--color-text-primary)] mb-3">
          Chế độ hiển thị
        </h3>
        <div className="flex items-center gap-4">
          <button
            onClick={() => setMode('light')}
            className={`
              flex items-center gap-2 px-4 py-2.5 rounded-lg border text-sm font-medium transition-all
              ${
                config.mode === 'light'
                  ? 'border-[var(--color-primary-500)] bg-[var(--color-primary-50)] text-[var(--color-primary-700)] dark:bg-[var(--color-primary-900)] dark:text-[var(--color-primary-200)]'
                  : 'border-[var(--color-border-base)] text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]'
              }
            `}
          >
            {/* Sun icon */}
            <svg
              className="w-4 h-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M12 3v1m0 16v1m8.66-13.66l-.71.71M4.05 19.95l-.71.71M21 12h-1M4 12H3m16.66 7.66l-.71-.71M4.05 4.05l-.71-.71M16 12a4 4 0 11-8 0 4 4 0 018 0z"
              />
            </svg>
            Sáng
          </button>
          <button
            onClick={() => setMode('dark')}
            className={`
              flex items-center gap-2 px-4 py-2.5 rounded-lg border text-sm font-medium transition-all
              ${
                config.mode === 'dark'
                  ? 'border-[var(--color-primary-500)] bg-[var(--color-primary-900)] text-[var(--color-primary-200)]'
                  : 'border-[var(--color-border-base)] text-[var(--color-text-secondary)] hover:border-[var(--color-border-strong)]'
              }
            `}
          >
            {/* Moon icon */}
            <svg
              className="w-4 h-4"
              fill="none"
              viewBox="0 0 24 24"
              stroke="currentColor"
              strokeWidth={2}
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z"
              />
            </svg>
            Tối
          </button>
        </div>
      </section>

      {/* --- Độ trong suốt --- */}
      <section>
        <h3 className="text-lg font-semibold text-[var(--color-text-primary)] mb-3">
          Độ trong suốt
        </h3>
        <div className="p-4 rounded-lg border border-[var(--color-border-base)] bg-[var(--color-bg-elevated)]">
          {opacityKeys.map(({ key, label }) => (
            <OpacitySlider
              key={key}
              label={label}
              value={config.opacity[key]}
              onChange={v => setOpacity(key, v)}
            />
          ))}
        </div>
        <p className="mt-2 text-xs text-[var(--color-text-muted)]">
          Điều chỉnh độ trong suốt cho các thành phần giao diện.
          Giá trị 100% là hoàn toàn đục, 0% là trong suốt hoàn toàn.
        </p>
      </section>

      {/* --- Khôi phục mặc định --- */}
      <section>
        <button
          onClick={resetToDefaults}
          className="px-4 py-2 rounded-lg border border-[var(--color-border-base)]
                     text-sm font-medium text-[var(--color-text-secondary)]
                     hover:bg-[var(--color-bg-inset)] hover:border-[var(--color-border-strong)]
                     transition-colors"
        >
          Khôi phục mặc định
        </button>
      </section>
    </div>
  );
}
