import { ThemeConfiguration } from '../types';
import { hexToRgba } from './colorUtils';

export function applyThemeConfigurationToDom(
  config: ThemeConfiguration,
  resolvedMode: 'light' | 'dark'
): void {
  const root = document.documentElement;
  const palette = resolvedMode === 'dark' ? config.dark : config.light;
  const light = config.light;
  const dark = config.dark;

  root.classList.toggle('dark', resolvedMode === 'dark');
  root.classList.toggle('theme-transitions-enabled', config.general.smoothTransitions);
  root.style.colorScheme = resolvedMode;

  // Semantic CSS custom properties
  root.style.setProperty('--color-primary', palette.primary);
  root.style.setProperty('--color-primary-hover', palette.buttonHover);
  root.style.setProperty('--color-primary-foreground', palette.primaryButtonText);
  root.style.setProperty('--color-secondary', palette.secondary);
  root.style.setProperty('--color-accent', palette.accent);
  root.style.setProperty('--color-background', palette.background);
  root.style.setProperty('--color-sidebar', palette.sidebar);
  root.style.setProperty('--color-header', palette.header);
  root.style.setProperty('--color-footer', palette.footer);
  root.style.setProperty('--color-surface', palette.surface);
  root.style.setProperty('--color-surface-elevated', palette.surfaceElevated);
  root.style.setProperty('--color-modal', palette.modal);
  root.style.setProperty('--color-text-primary', palette.textPrimary);
  root.style.setProperty('--color-text-secondary', palette.textSecondary);
  root.style.setProperty('--color-border', palette.border);
  root.style.setProperty('--color-input', palette.input);
  root.style.setProperty('--color-input-border', palette.inputBorder);
  root.style.setProperty('--color-input-focus', palette.inputFocus);
  root.style.setProperty('--color-button-secondary', palette.secondaryButton);
  root.style.setProperty('--color-active-nav-bg', hexToRgba(palette.primary, resolvedMode === 'dark' ? 0.22 : 0.1));
  root.style.setProperty('--color-active-nav-text', palette.activeMenu);
  root.style.setProperty('--color-menu-hover', palette.menuHover);
  root.style.setProperty('--color-link', palette.link);
  root.style.setProperty('--color-success', palette.success);
  root.style.setProperty('--color-warning', palette.warning);
  root.style.setProperty('--color-danger', palette.danger);
  root.style.setProperty('--color-error', palette.danger);
  root.style.setProperty('--color-info', palette.info);
  root.style.setProperty('--color-chart-primary', palette.chartPrimary);
  root.style.setProperty('--color-chart-secondary', palette.chartSecondary);
  root.style.setProperty('--color-chart-tertiary', palette.chartTertiary);
  root.style.setProperty('--color-table-header', palette.tableHeader);
  root.style.setProperty('--color-table-row-hover', palette.tableRowHover);
  root.style.setProperty('--color-scrollbar', palette.scrollbar);

  // Sync Tailwind v4 light/dark theme variables dynamically
  root.style.setProperty('--color-light-primary', light.primary);
  root.style.setProperty('--color-light-on-primary', light.primaryButtonText);
  root.style.setProperty('--color-light-primary-container', hexToRgba(light.activeMenu, 0.12));
  root.style.setProperty('--color-light-on-primary-container', light.activeMenu);
  root.style.setProperty('--color-light-secondary', light.secondary);
  root.style.setProperty('--color-light-background', light.background);
  root.style.setProperty('--color-light-on-background', light.textPrimary);
  root.style.setProperty('--color-light-surface', light.surface);
  root.style.setProperty('--color-light-on-surface', light.textPrimary);
  root.style.setProperty('--color-light-surface-variant', light.surfaceElevated);
  root.style.setProperty('--color-light-on-surface-variant', light.textSecondary);
  root.style.setProperty('--color-light-outline', light.border);
  root.style.setProperty('--color-light-outline-variant', light.inputBorder);

  root.style.setProperty('--color-dark-primary', dark.primary);
  root.style.setProperty('--color-dark-on-primary', dark.primaryButtonText);
  root.style.setProperty('--color-dark-primary-container', hexToRgba(dark.activeMenu, 0.15));
  root.style.setProperty('--color-dark-on-primary-container', dark.activeMenu);
  root.style.setProperty('--color-dark-secondary', dark.secondary);
  root.style.setProperty('--color-dark-background', dark.background);
  root.style.setProperty('--color-dark-on-background', dark.textPrimary);
  root.style.setProperty('--color-dark-surface', dark.surface);
  root.style.setProperty('--color-dark-on-surface', dark.textPrimary);
  root.style.setProperty('--color-dark-surface-variant', dark.surfaceElevated);
  root.style.setProperty('--color-dark-on-surface-variant', dark.textSecondary);
  root.style.setProperty('--color-dark-outline', dark.border);
  root.style.setProperty('--color-dark-outline-variant', dark.inputBorder);

  root.style.setProperty('--color-deep-emerald', light.primary);
  root.style.setProperty('--color-emerald-green', palette.success);
  root.style.setProperty('--color-bright-green', palette.success);
  root.style.setProperty('--color-premium-gold', palette.accent);

  // Brand panel & admin sidebar tokens
  if (resolvedMode === 'dark') {
    root.style.setProperty('--color-brand-panel', palette.sidebar);
    root.style.setProperty('--color-brand-panel-elevated', palette.surfaceElevated);
    root.style.setProperty('--color-brand-panel-border', palette.border);
    root.style.setProperty('--color-brand-panel-text', palette.textPrimary);
    root.style.setProperty('--color-brand-panel-muted', palette.textSecondary);
    root.style.setProperty('--color-admin-sidebar', palette.sidebar);
    root.style.setProperty('--color-admin-sidebar-border', palette.border);
    root.style.setProperty('--color-admin-sidebar-text', palette.textPrimary);
    root.style.setProperty('--color-admin-sidebar-muted', palette.textSecondary);
    root.style.setProperty('--color-admin-sidebar-hover', palette.menuHover);
    root.style.setProperty('--color-admin-sidebar-active-bg', hexToRgba(palette.primary, 0.22));
    root.style.setProperty('--color-admin-sidebar-active-text', palette.activeMenu);
  } else {
    root.style.setProperty('--color-brand-panel', light.primary);
    root.style.setProperty('--color-brand-panel-elevated', light.secondary);
    root.style.setProperty('--color-brand-panel-border', hexToRgba('#FFFFFF', 0.18));
    root.style.setProperty('--color-brand-panel-text', '#FFFFFF');
    root.style.setProperty('--color-brand-panel-muted', hexToRgba('#FFFFFF', 0.82));
    root.style.setProperty('--color-admin-sidebar', light.primary);
    root.style.setProperty('--color-admin-sidebar-border', hexToRgba('#FFFFFF', 0.16));
    root.style.setProperty('--color-admin-sidebar-text', '#FFFFFF');
    root.style.setProperty('--color-admin-sidebar-muted', hexToRgba('#FFFFFF', 0.78));
    root.style.setProperty('--color-admin-sidebar-hover', hexToRgba('#FFFFFF', 0.12));
    root.style.setProperty('--color-admin-sidebar-active-bg', hexToRgba('#FFFFFF', 0.18));
    root.style.setProperty('--color-admin-sidebar-active-text', '#FFFFFF');
  }

  // Typography
  root.style.setProperty('--font-display', config.typography.displayFont);
  root.style.setProperty('--font-headline', config.typography.displayFont);
  root.style.setProperty('--font-title', config.typography.bodyFont);
  root.style.setProperty('--font-body', config.typography.bodyFont);
  root.style.setProperty('--font-label', config.typography.bodyFont);
  root.style.setProperty('--font-mono', config.typography.monoFont);

  const scaleFactor =
    config.typography.scale === 'compact'
      ? '13.5px'
      : config.typography.scale === 'comfortable'
      ? '15.5px'
      : '14.5px';
  root.style.setProperty('font-size', scaleFactor);

  // Elevation & Radius
  const shadow =
    config.general.elevation === 'flat'
      ? 'none'
      : config.general.elevation === 'elevated'
      ? resolvedMode === 'dark'
      ? '0 8px 24px rgba(3, 10, 24, 0.5)'
        : '0 6px 18px rgba(15, 23, 42, 0.08)'
      : resolvedMode === 'dark'
      ? '0 2px 8px rgba(3, 10, 24, 0.34)'
      : '0 1px 2px rgba(15, 23, 42, 0.04)';
  root.style.setProperty('--fs-card-shadow', shadow);

  const radius =
    config.general.radius === 'sharp'
      ? '3px'
      : config.general.radius === 'rounded'
      ? '14px'
      : '8px';
  root.style.setProperty('--fs-radius-card', radius);
}
