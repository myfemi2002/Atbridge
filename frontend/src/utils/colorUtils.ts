import { ThemeConfiguration, ThemeModePalette } from '../types';

export function normalizeHex(hex: string): string | null {
  const cleaned = hex.trim().replace(/^#/, '');
  if (/^[0-9A-Fa-f]{3}$/.test(cleaned)) {
    const r = cleaned[0] + cleaned[0];
    const g = cleaned[1] + cleaned[1];
    const b = cleaned[2] + cleaned[2];
    return `#${r}${g}${b}`.toUpperCase();
  }
  if (/^[0-9A-Fa-f]{6}$/.test(cleaned)) {
    return `#${cleaned}`.toUpperCase();
  }
  return null;
}

export function isValidHex(hex: string): boolean {
  return normalizeHex(hex) !== null;
}

export function hexToRgb(hex: string): { r: number; g: number; b: number } {
  const norm = normalizeHex(hex) ?? '#000000';
  const num = parseInt(norm.slice(1), 16);
  return {
    r: (num >> 16) & 255,
    g: (num >> 8) & 255,
    b: num & 255,
  };
}

export function hexToRgba(hex: string, alpha: number): string {
  const { r, g, b } = hexToRgb(hex);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
}

export function relativeLuminance(hex: string): number {
  const { r, g, b } = hexToRgb(hex);
  const toLinear = (c: number) => {
    const s = c / 255;
    return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4);
  };
  return 0.2126 * toLinear(r) + 0.7152 * toLinear(g) + 0.0722 * toLinear(b);
}

export function getContrastRatio(fgHex: string, bgHex: string): number {
  const l1 = relativeLuminance(fgHex);
  const l2 = relativeLuminance(bgHex);
  const lighter = Math.max(l1, l2);
  const darker = Math.min(l1, l2);
  return Number(((lighter + 0.05) / (darker + 0.05)).toFixed(2));
}

export interface ContrastCheckResult {
  id: string;
  label: string;
  foreground: string;
  background: string;
  ratio: number;
  minRequired: number;
  passesAA: boolean;
  passesAAA: boolean;
}

export function evaluatePaletteContrast(palette: ThemeModePalette): ContrastCheckResult[] {
  const checks: Array<{
    id: string;
    label: string;
    fg: string;
    bg: string;
    min: number;
  }> = [
    {
      id: 'text-bg',
      label: 'Primary text on main background',
      fg: palette.textPrimary,
      bg: palette.background,
      min: 4.5,
    },
    {
      id: 'text-card',
      label: 'Primary text on card surface',
      fg: palette.textPrimary,
      bg: palette.surface,
      min: 4.5,
    },
    {
      id: 'sec-bg',
      label: 'Secondary text on main background',
      fg: palette.textSecondary,
      bg: palette.background,
      min: 4.5,
    },
    {
      id: 'sec-card',
      label: 'Secondary text on card surface',
      fg: palette.textSecondary,
      bg: palette.surface,
      min: 4.5,
    },
    {
      id: 'btn-primary',
      label: 'Primary button text on button background',
      fg: palette.primaryButtonText,
      bg: palette.primaryButton,
      min: 4.5,
    },
    {
      id: 'input-text',
      label: 'Primary text inside form inputs',
      fg: palette.textPrimary,
      bg: palette.input,
      min: 4.5,
    },
    {
      id: 'active-nav',
      label: 'Active navigation text on sidebar',
      fg: palette.activeMenu,
      bg: palette.sidebar,
      min: 4.5,
    },
    {
      id: 'link-card',
      label: 'Link colour on card background',
      fg: palette.link,
      bg: palette.surface,
      min: 4.5,
    },
  ];

  return checks.map((c) => {
    const ratio = getContrastRatio(c.fg, c.bg);
    return {
      id: c.id,
      label: c.label,
      foreground: c.fg,
      background: c.bg,
      ratio,
      minRequired: c.min,
      passesAA: ratio >= c.min,
      passesAAA: ratio >= 7.0,
    };
  });
}

const REQUIRED_PALETTE_KEYS: Array<keyof ThemeModePalette> = [
  'primary',
  'secondary',
  'accent',
  'background',
  'sidebar',
  'header',
  'footer',
  'surface',
  'surfaceElevated',
  'modal',
  'textPrimary',
  'textSecondary',
  'border',
  'input',
  'inputBorder',
  'inputFocus',
  'primaryButton',
  'primaryButtonText',
  'secondaryButton',
  'buttonHover',
  'activeMenu',
  'menuHover',
  'link',
  'success',
  'warning',
  'danger',
  'info',
  'chartPrimary',
  'chartSecondary',
  'chartTertiary',
  'tableHeader',
  'tableRowHover',
  'scrollbar',
];

export function validateThemeImport(
  raw: unknown,
  fallback: ThemeConfiguration
): { valid: boolean; config?: ThemeConfiguration; error?: string } {
  if (!raw || typeof raw !== 'object') {
    return { valid: false, error: 'Theme file must be a valid JSON object.' };
  }
  const obj = raw as Record<string, unknown>;
  if (!obj.light || typeof obj.light !== 'object' || !obj.dark || typeof obj.dark !== 'object') {
    return { valid: false, error: 'Theme JSON must include both "light" and "dark" colour palettes.' };
  }

  const validatePalette = (
    src: Record<string, unknown>,
    base: ThemeModePalette,
    modeLabel: string
  ): { ok: boolean; palette?: ThemeModePalette; err?: string } => {
    const next: Record<string, string> = { ...base };
    for (const key of REQUIRED_PALETTE_KEYS) {
      const val = src[key];
      if (val !== undefined) {
        if (typeof val !== 'string' || !isValidHex(val)) {
          return {
            ok: false,
            err: `Invalid HEX colour for "${modeLabel}.${key}": ${String(val)}`,
          };
        }
        next[key] = normalizeHex(val)!;
      }
    }
    return { ok: true, palette: next as unknown as ThemeModePalette };
  };

  const lightRes = validatePalette(obj.light as Record<string, unknown>, fallback.light, 'light');
  if (!lightRes.ok || !lightRes.palette) {
    return { valid: false, error: lightRes.err };
  }
  const darkRes = validatePalette(obj.dark as Record<string, unknown>, fallback.dark, 'dark');
  if (!darkRes.ok || !darkRes.palette) {
    return { valid: false, error: darkRes.err };
  }

  const merged: ThemeConfiguration = {
    ...fallback,
    id: typeof obj.id === 'string' && obj.id.trim() ? obj.id.trim() : `theme-${Date.now()}`,
    name: typeof obj.name === 'string' && obj.name.trim() ? obj.name.trim() : 'Imported Theme',
    presetKey: 'custom',
    light: lightRes.palette,
    dark: darkRes.palette,
    general: {
      ...fallback.general,
      ...(typeof obj.general === 'object' && obj.general ? (obj.general as Partial<ThemeConfiguration['general']>) : {}),
    },
    typography: {
      ...fallback.typography,
      ...(typeof obj.typography === 'object' && obj.typography
        ? (obj.typography as Partial<ThemeConfiguration['typography']>)
        : {}),
    },
    branding: {
      ...fallback.branding,
      ...(typeof obj.branding === 'object' && obj.branding
        ? (obj.branding as Partial<ThemeConfiguration['branding']>)
        : {}),
    },
    advanced: {
      ...fallback.advanced,
      ...(typeof obj.advanced === 'object' && obj.advanced
        ? (obj.advanced as Partial<ThemeConfiguration['advanced']>)
        : {}),
    },
    updatedAt: new Date().toISOString(),
    updatedBy: 'Super Admin',
  };

  return { valid: true, config: merged };
}
