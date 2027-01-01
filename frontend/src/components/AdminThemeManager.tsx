import React, { useMemo, useRef, useState } from 'react';
import { useApp } from '../context/AppContext';
import { DEFAULT_THEME_CONFIG, THEME_PRESETS } from '../data/themePresets';
import {
  ThemeConfiguration,
  ThemeModePalette,
  ThemeModePreference,
  ThemePresetKey,
} from '../types';
import {
  evaluatePaletteContrast,
  hexToRgba,
  isValidHex,
  normalizeHex,
  validateThemeImport,
} from '../utils/colorUtils';

type SettingsTab =
  | 'general'
  | 'light'
  | 'dark'
  | 'typography'
  | 'branding'
  | 'advanced';

interface ColourFieldMeta {
  key: keyof ThemeModePalette;
  label: string;
  hint: string;
}

const COLOUR_GROUPS: Array<{ title: string; fields: ColourFieldMeta[] }> = [
  {
    title: 'Brand & Action Buttons',
    fields: [
      { key: 'primary', label: 'Primary Brand Colour', hint: 'Core accent & active highlights' },
      { key: 'secondary', label: 'Secondary Brand Colour', hint: 'Supporting brand accents' },
      { key: 'accent', label: 'Accent Colour', hint: 'Premium highlights & badges' },
      { key: 'primaryButton', label: 'Primary Button Colour', hint: 'Main CTA background' },
      { key: 'primaryButtonText', label: 'Primary Button Text Colour', hint: 'Text on primary CTA' },
      { key: 'buttonHover', label: 'Button Hover Colour', hint: 'Hover state for primary CTA' },
      { key: 'secondaryButton', label: 'Secondary Button Colour', hint: 'Outline/secondary action fill' },
    ],
  },
  {
    title: 'Layout & Surfaces',
    fields: [
      { key: 'background', label: 'Main Background', hint: 'Application canvas background' },
      { key: 'sidebar', label: 'Sidebar Background', hint: 'Navigation rail surface' },
      { key: 'header', label: 'Header Background', hint: 'Top navigation bar surface' },
      { key: 'footer', label: 'Footer Background', hint: 'Public & portal footer surface' },
      { key: 'surface', label: 'Card Background', hint: 'KPI cards & primary panels' },
      { key: 'surfaceElevated', label: 'Elevated Panels', hint: 'Nested trays & raised containers' },
      { key: 'modal', label: 'Modal Background', hint: 'Dialogs & confirmation drawers' },
    ],
  },
  {
    title: 'Typography, Borders & Navigation',
    fields: [
      { key: 'textPrimary', label: 'Primary Text Colour', hint: 'Headings & primary figures' },
      { key: 'textSecondary', label: 'Secondary Text Colour', hint: 'Labels, captions & muted text' },
      { key: 'border', label: 'Border Colour', hint: 'Card borders & hairline dividers' },
      { key: 'activeMenu', label: 'Active Menu Colour', hint: 'Active nav text & 15% tint fill' },
      { key: 'menuHover', label: 'Menu Hover Colour', hint: 'Sidebar/dropdown hover fill' },
      { key: 'link', label: 'Link Colour', hint: 'Inline links & action text' },
    ],
  },
  {
    title: 'Forms, Tables & Scrollbars',
    fields: [
      { key: 'input', label: 'Input Background', hint: 'Text fields, selects & date pickers' },
      { key: 'inputBorder', label: 'Input Border', hint: 'Default form control outline' },
      { key: 'inputFocus', label: 'Input Focus Border', hint: 'Active focus outline ring' },
      { key: 'tableHeader', label: 'Table Header Colour', hint: 'Ledger & directory table headers' },
      { key: 'tableRowHover', label: 'Table Row Hover Colour', hint: 'Hover highlight on rows' },
      { key: 'scrollbar', label: 'Scrollbar Colour', hint: 'Custom scrollbar thumb' },
    ],
  },
  {
    title: 'Semantic Status & Charts',
    fields: [
      { key: 'success', label: 'Success Colour', hint: 'Approved & positive deltas' },
      { key: 'warning', label: 'Warning Colour', hint: 'Pending review & due notices' },
      { key: 'danger', label: 'Error Colour', hint: 'Declined & validation alerts' },
      { key: 'info', label: 'Information Colour', hint: 'Informational callouts' },
      { key: 'chartPrimary', label: 'Chart Primary Colour', hint: 'Primary series / deposits' },
      { key: 'chartSecondary', label: 'Chart Secondary Colour', hint: 'Secondary series / repayments' },
      { key: 'chartTertiary', label: 'Chart Tertiary Colour', hint: 'Tertiary series / property' },
    ],
  },
];

export const AdminThemeManager: React.FC = () => {
  const {
    theme,
    publishedTheme,
    draftTheme,
    previewThemeOverride,
    auditTrail,
    saveThemeDraft,
    publishTheme,
    resetThemeToDefault,
    startThemePreview,
    stopThemePreview,
    addAuditLog,
    pushToast,
  } = useApp();

  const [workingTheme, setWorkingTheme] = useState<ThemeConfiguration>(
    () => draftTheme ?? previewThemeOverride ?? publishedTheme
  );
  const [activeTab, setActiveTab] = useState<SettingsTab>('dark');
  const [previewMode, setPreviewMode] = useState<'light' | 'dark'>(theme);
  const [previewViewport, setPreviewViewport] = useState<'desktop' | 'tablet' | 'mobile'>('desktop');
  const [confirmModal, setConfirmModal] = useState<null | 'publish' | 'reset'>(null);
  const [importModalOpen, setImportModalOpen] = useState(false);
  const [importJsonText, setImportJsonText] = useState('');
  const [importError, setImportError] = useState('');
  const [hexDrafts, setHexDrafts] = useState<Record<string, string>>({});
  const [previewHoverPrimary, setPreviewHoverPrimary] = useState(false);
  const [previewShowMiniModal, setPreviewShowMiniModal] = useState(false);

  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const hasUnsavedChanges = useMemo(
    () => JSON.stringify(workingTheme) !== JSON.stringify(publishedTheme),
    [workingTheme, publishedTheme]
  );

  const editMode: 'light' | 'dark' = activeTab === 'light' ? 'light' : 'dark';
  const activePalette = editMode === 'light' ? workingTheme.light : workingTheme.dark;

  const contrastResults = useMemo(
    () => evaluatePaletteContrast(activePalette),
    [activePalette]
  );
  const failingChecks = contrastResults.filter((c) => !c.passesAA);

  const lightContrastIssues = useMemo(
    () => evaluatePaletteContrast(workingTheme.light).filter((c) => !c.passesAA).length,
    [workingTheme.light]
  );
  const darkContrastIssues = useMemo(
    () => evaluatePaletteContrast(workingTheme.dark).filter((c) => !c.passesAA).length,
    [workingTheme.dark]
  );

  const updatePaletteColour = (
    mode: 'light' | 'dark',
    key: keyof ThemeModePalette,
    value: string
  ) => {
    const draftKey = `${mode}.${key}`;
    setHexDrafts((prev) => ({ ...prev, [draftKey]: value }));

    const normalized = normalizeHex(value);
    if (!normalized) return;

    setWorkingTheme((prev) => ({
      ...prev,
      presetKey: 'custom',
      name: prev.presetKey === 'custom' ? prev.name : 'Custom Theme',
      [mode]: {
        ...prev[mode],
        [key]: normalized,
      },
    }));
  };

  const applyPreset = (presetKey: ThemePresetKey) => {
    if (presetKey === 'custom') {
      setWorkingTheme((prev) => ({
        ...prev,
        presetKey: 'custom',
        name: 'Custom Theme',
      }));
      return;
    }
    const preset = THEME_PRESETS.find((p) => p.key === presetKey);
    if (!preset) return;
    setHexDrafts({});
    setWorkingTheme((prev) => ({
      ...prev,
      id: `theme-${preset.key}`,
      name: preset.name,
      presetKey: preset.key,
      light: { ...preset.light },
      dark: { ...preset.dark },
    }));
    pushToast(`Loaded "${preset.name}" into editor. Preview or Save & Publish to apply globally.`, 'info');
  };

  const handleDuplicateTheme = () => {
    const cloned: ThemeConfiguration = {
      ...workingTheme,
      id: `theme-copy-${Date.now()}`,
      name: `${workingTheme.name.replace(/\s*\(Copy\)$/, '')} (Copy)`,
      presetKey: 'custom',
      updatedAt: new Date().toISOString(),
      updatedBy: 'Super Admin',
    };
    setWorkingTheme(cloned);
    addAuditLog('Theme Duplicated', `Cloned theme configuration as "${cloned.name}".`);
    pushToast(`Duplicated theme as "${cloned.name}".`);
  };

  const handleExportTheme = () => {
    const payload = JSON.stringify(workingTheme, null, 2);
    const blob = new Blob([payload], { type: 'application/json;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `atbridge-theme-${workingTheme.presetKey}.json`;
    a.click();
    URL.revokeObjectURL(url);
    addAuditLog('Theme Exported', `Exported JSON configuration for "${workingTheme.name}".`);
    pushToast('Theme configuration exported as JSON.');
  };

  const handleCopyColourSettings = () => {
    const payload = JSON.stringify(
      {
        name: workingTheme.name,
        presetKey: workingTheme.presetKey,
        light: workingTheme.light,
        dark: workingTheme.dark,
      },
      null,
      2
    );
    navigator.clipboard?.writeText(payload).catch(() => {});
    pushToast('Copied light and dark colour settings to clipboard.', 'info');
  };

  const handleImportSubmit = () => {
    try {
      const parsed = JSON.parse(importJsonText);
      const result = validateThemeImport(parsed, workingTheme);
      if (!result.valid || !result.config) {
        setImportError(result.error ?? 'Invalid theme JSON.');
        return;
      }
      setWorkingTheme(result.config);
      setHexDrafts({});
      setImportError('');
      setImportModalOpen(false);
      setImportJsonText('');
      addAuditLog('Theme Imported', `Imported validated theme "${result.config.name}".`);
      pushToast(`Imported "${result.config.name}" into editor.`);
    } catch {
      setImportError('Malformed JSON syntax. Please check brackets and quotes.');
    }
  };

  const handleFileUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        setImportJsonText(reader.result);
        setImportError('');
      }
    };
    reader.readAsText(file);
  };

  const previewPalette = previewMode === 'dark' ? workingTheme.dark : workingTheme.light;
  const previewCardRadius =
    workingTheme.general.radius === 'sharp'
      ? '3px'
      : workingTheme.general.radius === 'rounded'
      ? '14px'
      : '8px';

  return (
    <section className="flex flex-col gap-gutter-lg">
      {/* Header & Live Preview Banner */}
      <div className="rounded-md fs-card border p-gutter-lg flex flex-col gap-gutter-md">
        <div className="flex flex-wrap items-start justify-between gap-gutter-md">
          <div>
            <div className="flex flex-wrap items-center gap-2 text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant font-label">
              <span>Administration</span>
              <span aria-hidden="true">/</span>
              <span>Settings</span>
              <span aria-hidden="true">/</span>
              <span className="text-light-primary dark:text-dark-on-primary-container font-semibold">
                Appearance &amp; Theme
              </span>
            </div>
            <h1 className="font-headline text-headline-md text-light-on-surface dark:text-dark-on-surface mt-1">
              Appearance &amp; Theme Management
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-0.5">
              Customise light and dark palettes, typography, and brand tokens independently without
              editing source code.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {draftTheme && (
              <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded text-xs font-label bg-gold-95 text-gold-30 dark:bg-gold-30 dark:text-gold-95">
                <span className="material-symbols-outlined text-[14px]" aria-hidden="true">
                  edit_note
                </span>
                Draft saved locally
              </span>
            )}
            {previewThemeOverride && (
              <button
                type="button"
                onClick={stopThemePreview}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded border border-warning bg-gold-95 text-gold-30 dark:bg-gold-30 dark:text-gold-95 font-label text-label-sm"
              >
                <span className="material-symbols-outlined text-[15px]" aria-hidden="true">
                  visibility_off
                </span>
                Exit App Preview
              </button>
            )}
          </div>
        </div>

        {/* Prototype localStorage persistence transparency banner */}
        <div className="rounded border border-light-outline dark:border-dark-outline bg-light-surface-variant dark:bg-dark-surface-variant px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <span
              className="material-symbols-outlined text-[18px] text-info shrink-0"
              aria-hidden="true"
            >
              info
            </span>
            <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Frontend prototype persistence: published themes, drafts, and user Light/Dark/System
              preferences are saved in browser <span className="font-mono">localStorage</span>.
              Changes remain local to the editor until you click{' '}
              <strong className="text-light-on-surface dark:text-dark-on-surface">
                Save and Publish
              </strong>
              .
            </p>
          </div>
          <span className="font-mono text-mono-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Active: {publishedTheme.name}
          </span>
        </div>

        {/* 7 Theme Presets Strip */}
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between">
            <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Theme Presets (Matching Light &amp; Dark Configurations)
            </span>
            <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
              Selected: {workingTheme.name}
            </span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-7 gap-2">
            {THEME_PRESETS.map((preset) => {
              const selected = workingTheme.presetKey === preset.key;
              return (
                <button
                  key={preset.key}
                  type="button"
                  onClick={() => applyPreset(preset.key)}
                  className={`p-2.5 rounded border text-left transition-colors flex flex-col gap-1.5 ${
                    selected
                      ? 'border-light-primary dark:border-dark-primary bg-light-primary-container dark:bg-dark-primary-container'
                      : 'border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant'
                  }`}
                >
                  <div className="flex items-center gap-1">
                    <span
                      className="w-3.5 h-3.5 rounded-sm border border-black/15"
                      style={{ backgroundColor: preset.dark.background }}
                    />
                    <span
                      className="w-3.5 h-3.5 rounded-sm border border-black/15"
                      style={{ backgroundColor: preset.dark.sidebar }}
                    />
                    <span
                      className="w-3.5 h-3.5 rounded-sm border border-black/15"
                      style={{ backgroundColor: preset.dark.primary }}
                    />
                  </div>
                  <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface leading-tight truncate w-full">
                    {preset.name.replace(' — Default', '')}
                  </span>
                </button>
              );
            })}
            <button
              type="button"
              onClick={() => applyPreset('custom')}
              className={`p-2.5 rounded border text-left transition-colors flex flex-col gap-1.5 ${
                workingTheme.presetKey === 'custom'
                  ? 'border-light-primary dark:border-dark-primary bg-light-primary-container dark:bg-dark-primary-container'
                  : 'border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant'
              }`}
            >
              <div className="flex items-center gap-1">
                <span className="material-symbols-outlined text-[15px] text-light-primary dark:text-dark-on-primary-container">
                  tune
                </span>
              </div>
              <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface leading-tight">
                Custom Theme
              </span>
            </button>
          </div>
        </div>

        {/* All 8 Theme Management Action Buttons */}
        <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-light-outline dark:border-dark-outline">
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() =>
                previewThemeOverride ? stopThemePreview() : startThemePreview(workingTheme)
              }
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded border border-light-outline dark:border-dark-outline bg-light-surface-variant dark:bg-dark-surface-variant text-light-on-surface dark:text-dark-on-surface font-label text-label-sm hover:opacity-90 whitespace-nowrap"
            >
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                preview
              </span>
              {previewThemeOverride ? 'Stop Preview' : 'Preview Changes'}
            </button>

            <button
              type="button"
              onClick={() => saveThemeDraft(workingTheme)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface font-label text-label-sm hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
            >
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                save
              </span>
              Save as Draft
            </button>

            <button
              type="button"
              onClick={() => setConfirmModal('publish')}
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded fs-btn-primary font-label text-label-sm font-semibold whitespace-nowrap"
            >
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                publish
              </span>
              Save and Publish
            </button>

            {hasUnsavedChanges && (
              <button
                type="button"
                onClick={() => {
                  setWorkingTheme(publishedTheme);
                  setHexDrafts({});
                  stopThemePreview();
                  pushToast('Reverted unsaved changes back to published theme.', 'info');
                }}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded border border-light-outline dark:border-dark-outline text-light-on-surface-variant dark:text-dark-on-surface-variant font-label text-label-sm hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
              >
                Cancel Changes
              </button>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleDuplicateTheme}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface font-label text-label-sm hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
            >
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                content_copy
              </span>
              Duplicate Theme
            </button>

            <button
              type="button"
              onClick={handleExportTheme}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface font-label text-label-sm hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
            >
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                download
              </span>
              Export Theme
            </button>

            <button
              type="button"
              onClick={() => setImportModalOpen(true)}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface font-label text-label-sm hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
            >
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                upload
              </span>
              Import Theme
            </button>

            <button
              type="button"
              onClick={() => setConfirmModal('reset')}
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded border border-light-outline dark:border-dark-outline text-error font-label text-label-sm hover:bg-error-95 dark:hover:bg-error-30/30 whitespace-nowrap"
            >
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                restart_alt
              </span>
              Reset to Default
            </button>
          </div>
        </div>
      </div>

      {/* Main Split: Left Configuration Tabs (7 cols) + Right Live Preview (5 cols) */}
      <div className="grid grid-cols-1 xl:grid-cols-12 gap-gutter-lg items-start">
        {/* Left Settings Editor */}
        <div className="xl:col-span-7 rounded-md fs-card border p-gutter-lg flex flex-col gap-gutter-md">
          {/* 6 Settings Tabs */}
          <div className="flex flex-wrap gap-1.5 pb-gutter-sm border-b border-light-outline dark:border-dark-outline">
            {(
              [
                { id: 'general', label: 'General Appearance' },
                { id: 'light', label: 'Light Mode' },
                { id: 'dark', label: 'Dark Mode' },
                { id: 'typography', label: 'Typography' },
                { id: 'branding', label: 'Branding' },
                { id: 'advanced', label: 'Advanced Settings' },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setActiveTab(tab.id);
                  if (tab.id === 'light' || tab.id === 'dark') {
                    setPreviewMode(tab.id);
                  }
                }}
                className={`px-3 py-1.5 rounded font-label text-label-sm transition-colors whitespace-nowrap ${
                  activeTab === tab.id
                    ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-semibold'
                    : 'text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant'
                }`}
              >
                {tab.label}
                {tab.id === 'light' && lightContrastIssues > 0 && (
                  <span className="ml-1.5 text-warning font-bold">({lightContrastIssues})</span>
                )}
                {tab.id === 'dark' && darkContrastIssues > 0 && (
                  <span className="ml-1.5 text-warning font-bold">({darkContrastIssues})</span>
                )}
              </button>
            ))}
          </div>

          {/* Tab 1: General Appearance */}
          {activeTab === 'general' && (
            <div className="flex flex-col gap-gutter-md">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                    Theme Display Name
                  </span>
                  <input
                    type="text"
                    value={workingTheme.name}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        name: e.target.value,
                        presetKey: 'custom',
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  />
                </label>

                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                    Default Mode for New Users
                  </span>
                  <select
                    value={workingTheme.general.defaultModeForNewUsers}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        general: {
                          ...prev.general,
                          defaultModeForNewUsers: e.target.value as ThemeModePreference,
                        },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value="light">Light Mode (Recommended Default)</option>
                    <option value="dark">Dark Mode (Atbridge Midnight #0B1220)</option>
                    <option value="system">System Default</option>
                  </select>
                </label>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                    Surface Corner Radius
                  </span>
                  <select
                    value={workingTheme.general.radius}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        general: {
                          ...prev.general,
                          radius: e.target.value as ThemeConfiguration['general']['radius'],
                        },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value="sharp">Sharp (3px — Institutional)</option>
                    <option value="medium">Medium (8px — Balanced Fintech)</option>
                    <option value="rounded">Rounded (14px — Soft Modern)</option>
                  </select>
                </label>

                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                    Card Shadow &amp; Elevation
                  </span>
                  <select
                    value={workingTheme.general.elevation}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        general: {
                          ...prev.general,
                          elevation: e.target.value as ThemeConfiguration['general']['elevation'],
                        },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value="subtle">Subtle Border &amp; Soft Shadow</option>
                    <option value="elevated">Elevated Cards</option>
                    <option value="flat">Flat Hairline Borders</option>
                  </select>
                </label>
              </div>

              <div className="flex flex-col gap-2 pt-2">
                <label className="flex items-center justify-between p-3 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background cursor-pointer">
                  <div>
                    <p className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                      Allow Individual Users to Switch Light / Dark / System Mode
                    </p>
                    <p className="font-body text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      User mode preference never overrides the administrator&apos;s published colour
                      palette.
                    </p>
                  </div>
                  <input
                    type="checkbox"
                    checked={workingTheme.general.allowUserModeSwitch}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        general: { ...prev.general, allowUserModeSwitch: e.target.checked },
                      }))
                    }
                    className="w-4 h-4 accent-emerald-600"
                  />
                </label>

                <label className="flex items-center justify-between p-3 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background cursor-pointer">
                  <div>
                    <p className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                      Smooth Theme Transitions
                    </p>
                    <p className="font-body text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Gentle 150ms transition when switching modes without flashing backgrounds.
                    </p>
                  </div>
                  <input
                    type="checkbox"
                    checked={workingTheme.general.smoothTransitions}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        general: { ...prev.general, smoothTransitions: e.target.checked },
                      }))
                    }
                    className="w-4 h-4 accent-emerald-600"
                  />
                </label>
              </div>
            </div>
          )}

          {/* Tab 2 & 3: Light Mode / Dark Mode Independent Colour Editors */}
          {(activeTab === 'light' || activeTab === 'dark') && (
            <div className="flex flex-col gap-gutter-md">
              {/* WCAG AA Automated Contrast Validation Summary */}
              <div
                className={`rounded border p-3.5 flex flex-col gap-2 ${
                  failingChecks.length > 0
                    ? 'border-warning bg-gold-95/50 dark:bg-gold-30/25'
                    : 'border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background'
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className={`material-symbols-outlined text-[18px] ${
                        failingChecks.length > 0 ? 'text-warning' : 'text-success'
                      }`}
                      aria-hidden="true"
                    >
                      {failingChecks.length > 0 ? 'warning' : 'verified'}
                    </span>
                    <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                      {failingChecks.length > 0
                        ? `WCAG AA Contrast Warning (${failingChecks.length} combination${
                            failingChecks.length > 1 ? 's' : ''
                          } below 4.5:1)`
                        : `WCAG AA Contrast Verified (${editMode === 'dark' ? 'Dark' : 'Light'} Mode — all ${contrastResults.length} critical pairs ≥ 4.5:1)`}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={handleCopyColourSettings}
                    className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container hover:underline"
                  >
                    Copy colour settings
                  </button>
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5 pt-1">
                  {contrastResults.map((res) => (
                    <div
                      key={res.id}
                      className="flex items-center justify-between px-2.5 py-1.5 rounded bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline text-xs"
                    >
                      <span className="text-light-on-surface-variant dark:text-dark-on-surface-variant truncate pr-2">
                        {res.label}
                      </span>
                      <span
                        className={`inline-flex items-center gap-1 font-mono tabular-nums shrink-0 ${
                          res.passesAA ? 'text-success' : 'text-danger font-semibold'
                        }`}
                      >
                        <span className="material-symbols-outlined text-[13px]" aria-hidden="true">
                          {res.passesAA ? 'check_circle' : 'error'}
                        </span>
                        {res.ratio}:1 ({res.passesAAA ? 'AAA' : res.passesAA ? 'AA' : 'Fail'})
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Grouped Colour Pickers + HEX Inputs */}
              {COLOUR_GROUPS.map((group) => (
                <div key={group.title} className="flex flex-col gap-2.5">
                  <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface border-b border-light-outline dark:border-dark-outline pb-1">
                    {group.title}
                  </h3>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    {group.fields.map((field) => {
                      const currentHex = activePalette[field.key];
                      const draftKey = `${editMode}.${field.key}`;
                      const inputValue = hexDrafts[draftKey] ?? currentHex;
                      const invalidHex =
                        hexDrafts[draftKey] !== undefined && !isValidHex(hexDrafts[draftKey]);

                      return (
                        <div
                          key={field.key}
                          className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-2.5 flex items-center justify-between gap-2"
                        >
                          <div className="min-w-0">
                            <label
                              htmlFor={`color-${draftKey}`}
                              className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface block truncate"
                            >
                              {field.label}
                            </label>
                            <span className="font-body text-[11px] text-light-on-surface-variant dark:text-dark-on-surface-variant block truncate">
                              {field.hint}
                            </span>
                          </div>
                          <div className="flex items-center gap-1.5 shrink-0">
                            <input
                              id={`color-${draftKey}`}
                              type="color"
                              aria-label={`${field.label} colour picker`}
                              value={currentHex}
                              onChange={(e) =>
                                updatePaletteColour(editMode, field.key, e.target.value)
                              }
                              className="w-8 h-8 rounded border border-light-outline dark:border-dark-outline cursor-pointer bg-transparent p-0.5"
                            />
                            <input
                              type="text"
                              aria-label={`${field.label} HEX value`}
                              value={inputValue}
                              maxLength={7}
                              onChange={(e) =>
                                updatePaletteColour(editMode, field.key, e.target.value)
                              }
                              onBlur={() => {
                                setHexDrafts((prev) => {
                                  const copy = { ...prev };
                                  delete copy[draftKey];
                                  return copy;
                                });
                              }}
                              className={`w-22 rounded border px-2 py-1 font-mono text-mono-sm uppercase tabular-nums fs-input ${
                                invalidHex ? 'border-error' : ''
                              }`}
                            />
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Tab 4: Typography */}
          {activeTab === 'typography' && (
            <div className="flex flex-col gap-gutter-md">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm">Display &amp; Heading Font</span>
                  <select
                    value={workingTheme.typography.displayFont}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        typography: { ...prev.typography, displayFont: e.target.value },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value='"Instrument Sans", sans-serif'>Instrument Sans (Default)</option>
                    <option value='"Plus Jakarta Sans", sans-serif'>Plus Jakarta Sans</option>
                    <option value='"Outfit", sans-serif'>Outfit</option>
                    <option value='"DM Sans", sans-serif'>DM Sans</option>
                    <option value='"Manrope", sans-serif'>Manrope</option>
                  </select>
                </label>

                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm">Body &amp; UI Font</span>
                  <select
                    value={workingTheme.typography.bodyFont}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        typography: { ...prev.typography, bodyFont: e.target.value },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value='"Plus Jakarta Sans", sans-serif'>
                      Plus Jakarta Sans (Default)
                    </option>
                    <option value='"DM Sans", sans-serif'>DM Sans</option>
                    <option value='"Manrope", sans-serif'>Manrope</option>
                    <option value='"Instrument Sans", sans-serif'>Instrument Sans</option>
                  </select>
                </label>

                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm">Financial &amp; Tabular Mono Font</span>
                  <select
                    value={workingTheme.typography.monoFont}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        typography: { ...prev.typography, monoFont: e.target.value },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value='"Red Hat Mono", monospace'>Red Hat Mono (Default)</option>
                    <option value='"JetBrains Mono", monospace'>JetBrains Mono</option>
                  </select>
                </label>

                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm">Global Interface Density Scale</span>
                  <select
                    value={workingTheme.typography.scale}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        typography: {
                          ...prev.typography,
                          scale: e.target.value as ThemeConfiguration['typography']['scale'],
                        },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value="compact">Compact (13.5px base)</option>
                    <option value="standard">Standard (14.5px base)</option>
                    <option value="comfortable">Comfortable (15.5px base)</option>
                  </select>
                </label>
              </div>
            </div>
          )}

          {/* Tab 5: Branding */}
          {activeTab === 'branding' && (
            <div className="flex flex-col gap-gutter-md">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm">Platform Brand Name</span>
                  <input
                    type="text"
                    value={workingTheme.branding.brandName}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        branding: { ...prev.branding, brandName: e.target.value },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  />
                </label>
                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm">Logo Monogram Initial</span>
                  <input
                    type="text"
                    maxLength={2}
                    value={workingTheme.branding.logoInitial}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        branding: {
                          ...prev.branding,
                          logoInitial: e.target.value.toUpperCase() || 'F',
                        },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-mono text-mono-md"
                  />
                </label>
              </div>

              <label className="flex flex-col gap-1.5">
                <span className="font-label text-label-sm">Institutional Tagline</span>
                <input
                  type="text"
                  value={workingTheme.branding.tagline}
                  onChange={(e) =>
                    setWorkingTheme((prev) => ({
                      ...prev,
                      branding: { ...prev.branding, tagline: e.target.value },
                    }))
                  }
                  className="rounded border fs-input px-3 py-2 font-body text-body-md"
                />
              </label>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm">Admin Portal Subtitle</span>
                  <input
                    type="text"
                    value={workingTheme.branding.portalLabel}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        branding: { ...prev.branding, portalLabel: e.target.value },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  />
                </label>
                <label className="flex flex-col gap-1.5">
                  <span className="font-label text-label-sm">Brand Mark Shape</span>
                  <select
                    value={workingTheme.branding.logoShape}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        branding: {
                          ...prev.branding,
                          logoShape: e.target.value as ThemeConfiguration['branding']['logoShape'],
                        },
                      }))
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value="rounded">Rounded Square</option>
                    <option value="square">Sharp Square</option>
                    <option value="circle">Circular Emblem</option>
                  </select>
                </label>
              </div>
            </div>
          )}

          {/* Tab 6: Advanced Settings & Audit Trail */}
          {activeTab === 'advanced' && (
            <div className="flex flex-col gap-gutter-md">
              <div className="flex flex-col gap-2">
                <label className="flex items-center justify-between p-3 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background cursor-pointer">
                  <div>
                    <p className="font-label text-label-sm">Enforce WCAG AA Contrast Warning Gate</p>
                    <p className="font-body text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Alerts administrators before publishing low-contrast combinations (&lt; 4.5:1).
                    </p>
                  </div>
                  <input
                    type="checkbox"
                    checked={workingTheme.advanced.enforceWcagContrast}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        advanced: { ...prev.advanced, enforceWcagContrast: e.target.checked },
                      }))
                    }
                    className="w-4 h-4 accent-emerald-600"
                  />
                </label>

                <label className="flex items-center justify-between p-3 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background cursor-pointer">
                  <div>
                    <p className="font-label text-label-sm">High-Contrast Keyboard Focus Rings</p>
                    <p className="font-body text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Maintains clear 2px focus indicators across inputs, buttons, and tables.
                    </p>
                  </div>
                  <input
                    type="checkbox"
                    checked={workingTheme.advanced.highContrastFocusRing}
                    onChange={(e) =>
                      setWorkingTheme((prev) => ({
                        ...prev,
                        advanced: { ...prev.advanced, highContrastFocusRing: e.target.checked },
                      }))
                    }
                    className="w-4 h-4 accent-emerald-600"
                  />
                </label>
              </div>

              <div className="flex flex-col gap-2 pt-2">
                <h3 className="font-title text-title-md">Theme Change Audit Trail</h3>
                <div className="rounded border border-light-outline dark:border-dark-outline divide-y divide-light-outline dark:divide-dark-outline max-h-64 overflow-y-auto">
                  {auditTrail.slice(0, 12).map((entry) => (
                    <div key={entry.id} className="p-3 flex flex-col gap-0.5">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface font-semibold">
                          {entry.action}
                        </span>
                        <span className="font-mono text-[11px] text-light-on-surface-variant dark:text-dark-on-surface-variant">
                          {entry.timestamp}
                        </span>
                      </div>
                      <p className="font-body text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">
                        {entry.details} ({entry.actor})
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Right Live Theme Preview Panel */}
        <aside className="xl:col-span-5 rounded-md fs-card border p-gutter-md flex flex-col gap-gutter-md sticky top-20">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Live Theme Preview
              </h2>
              <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Instant sandbox — updates as you edit
              </p>
            </div>

            <div className="flex items-center gap-1.5">
              {/* Viewport switcher */}
              <div className="inline-flex rounded border border-light-outline dark:border-dark-outline p-0.5 bg-light-background dark:bg-dark-background">
                {(
                  [
                    { id: 'desktop', icon: 'desktop_windows', label: 'Desktop' },
                    { id: 'tablet', icon: 'tablet_mac', label: 'Tablet' },
                    { id: 'mobile', icon: 'smartphone', label: 'Mobile' },
                  ] as const
                ).map((vp) => (
                  <button
                    key={vp.id}
                    type="button"
                    onClick={() => setPreviewViewport(vp.id)}
                    aria-label={`${vp.label} preview`}
                    className={`px-2 py-1 rounded-sm inline-flex items-center gap-1 font-label text-[11px] ${
                      previewViewport === vp.id
                        ? 'bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary'
                        : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
                    }`}
                  >
                    <span className="material-symbols-outlined text-[14px]" aria-hidden="true">
                      {vp.icon}
                    </span>
                    <span className="hidden sm:inline">{vp.label}</span>
                  </button>
                ))}
              </div>

              {/* Preview Light/Dark toggle */}
              <div className="inline-flex rounded border border-light-outline dark:border-dark-outline p-0.5 bg-light-background dark:bg-dark-background">
                {(['light', 'dark'] as const).map((m) => (
                  <button
                    key={m}
                    type="button"
                    onClick={() => setPreviewMode(m)}
                    className={`px-2.5 py-1 rounded-sm font-label text-[11px] capitalize ${
                      previewMode === m
                        ? 'bg-light-primary text-light-on-primary dark:bg-dark-primary dark:text-dark-on-primary'
                        : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
                    }`}
                  >
                    {m}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Preview Frame Container */}
          <div className="flex justify-center overflow-x-auto py-1">
            <div
              className="w-full overflow-hidden border transition-all"
              style={{
                maxWidth:
                  previewViewport === 'mobile'
                    ? '340px'
                    : previewViewport === 'tablet'
                    ? '480px'
                    : '100%',
                backgroundColor: previewPalette.background,
                borderColor: previewPalette.border,
                color: previewPalette.textPrimary,
                borderRadius: previewCardRadius,
                fontFamily: workingTheme.typography.bodyFont,
              }}
            >
              <div className="flex min-h-[460px]">
                {/* Sample Sidebar */}
                {previewViewport !== 'mobile' && (
                  <div
                    className="w-36 shrink-0 p-3 flex flex-col justify-between border-r"
                    style={{
                      backgroundColor: previewPalette.sidebar,
                      borderColor: previewPalette.border,
                    }}
                  >
                    <div className="flex flex-col gap-3">
                      <div className="flex items-center gap-2">
                        <div
                          className="w-6 h-6 flex items-center justify-center font-bold text-xs"
                          style={{
                            backgroundColor: previewPalette.primary,
                            color: previewPalette.primaryButtonText,
                            borderRadius:
                              workingTheme.branding.logoShape === 'circle'
                                ? '9999px'
                                : workingTheme.branding.logoShape === 'square'
                                ? '2px'
                                : '6px',
                          }}
                        >
                          {workingTheme.branding.logoInitial}
                        </div>
                        <span
                          className="text-xs font-bold truncate"
                          style={{
                            color: previewPalette.textPrimary,
                            fontFamily: workingTheme.typography.displayFont,
                          }}
                        >
                          {workingTheme.branding.brandName}
                        </span>
                      </div>

                      <div className="flex flex-col gap-1">
                        <span
                          className="text-[10px] tracking-wider font-semibold px-1.5"
                          style={{ color: previewPalette.textSecondary }}
                        >
                          WORKSPACE
                        </span>
                        <div
                          className="px-2 py-1.5 rounded text-[11px] font-semibold flex items-center gap-1.5"
                          style={{
                            backgroundColor: hexToRgba(previewPalette.activeMenu, 0.15),
                            color: previewPalette.activeMenu,
                          }}
                        >
                          <span className="material-symbols-outlined text-[14px]">dashboard</span>
                          <span>Dashboard</span>
                        </div>
                        <div
                          className="px-2 py-1.5 rounded text-[11px] flex items-center gap-1.5"
                          style={{ color: previewPalette.textSecondary }}
                        >
                          <span className="material-symbols-outlined text-[14px]">credit_score</span>
                          <span>Loans</span>
                        </div>
                        <div
                          className="px-2 py-1.5 rounded text-[11px] flex items-center gap-1.5"
                          style={{
                            backgroundColor: previewPalette.menuHover,
                            color: previewPalette.textPrimary,
                          }}
                        >
                          <span className="material-symbols-outlined text-[14px]">palette</span>
                          <span>Hover Item</span>
                        </div>
                      </div>
                    </div>

                    <span className="text-[10px]" style={{ color: previewPalette.textSecondary }}>
                      {previewMode === 'dark' ? 'Dark Preview' : 'Light Preview'}
                    </span>
                  </div>
                )}

                {/* Sample Header + Dashboard Body */}
                <div className="flex-1 flex flex-col min-w-0">
                  {/* Sample Header */}
                  <div
                    className="px-3 py-2.5 border-b flex items-center justify-between gap-2"
                    style={{
                      backgroundColor: previewPalette.header,
                      borderColor: previewPalette.border,
                    }}
                  >
                    <div className="flex items-center gap-1.5 min-w-0">
                      <span
                        className="text-xs font-semibold truncate"
                        style={{ color: previewPalette.textPrimary }}
                      >
                        Welcome back, Admin
                      </span>
                    </div>
                    <button
                      type="button"
                      onMouseEnter={() => setPreviewHoverPrimary(true)}
                      onMouseLeave={() => setPreviewHoverPrimary(false)}
                      onClick={() => setPreviewShowMiniModal((v) => !v)}
                      className="px-2.5 py-1 rounded text-[11px] font-semibold whitespace-nowrap"
                      style={{
                        backgroundColor: previewHoverPrimary
                          ? previewPalette.buttonHover
                          : previewPalette.primaryButton,
                        color: previewPalette.primaryButtonText,
                      }}
                    >
                      + Create Loan Application
                    </button>
                  </div>

                  {/* Preview Canvas */}
                  <div className="p-3 flex flex-col gap-3">
                    {/* Sample KPI Cards */}
                    <div
                      className={`grid gap-2 ${
                        previewViewport === 'mobile' ? 'grid-cols-1' : 'grid-cols-2'
                      }`}
                    >
                      <div
                        className="p-2.5 border flex flex-col gap-1"
                        style={{
                          backgroundColor: previewPalette.surface,
                          borderColor: previewPalette.border,
                          borderRadius: previewCardRadius,
                        }}
                      >
                        <span
                          className="text-[10px]"
                          style={{ color: previewPalette.textSecondary }}
                        >
                          Loan Portfolio
                        </span>
                        <span
                          className="text-sm font-bold tabular-nums"
                          style={{
                            color: previewPalette.textPrimary,
                            fontFamily: workingTheme.typography.monoFont,
                          }}
                        >
                          ₦96.8M
                        </span>
                        <span
                          className="inline-flex items-center gap-1 text-[10px] font-medium"
                          style={{ color: previewPalette.success }}
                        >
                          <span className="material-symbols-outlined text-[12px]">trending_up</span>
                          94.2% performing
                        </span>
                      </div>

                      <div
                        className="p-2.5 border flex flex-col gap-1"
                        style={{
                          backgroundColor: previewPalette.surface,
                          borderColor: previewPalette.border,
                          borderRadius: previewCardRadius,
                        }}
                      >
                        <span
                          className="text-[10px]"
                          style={{ color: previewPalette.textSecondary }}
                        >
                          Pending Approvals
                        </span>
                        <span
                          className="text-sm font-bold tabular-nums"
                          style={{
                            color: previewPalette.textPrimary,
                            fontFamily: workingTheme.typography.monoFont,
                          }}
                        >
                          30 Apps
                        </span>
                        <span
                          className="inline-flex items-center gap-1 text-[10px] font-medium"
                          style={{ color: previewPalette.warning }}
                        >
                          <span className="material-symbols-outlined text-[12px]">schedule</span>
                          Requires check
                        </span>
                      </div>
                    </div>

                    {/* Sample Chart + Form Input */}
                    <div
                      className="p-2.5 border flex flex-col gap-2"
                      style={{
                        backgroundColor: previewPalette.surface,
                        borderColor: previewPalette.border,
                        borderRadius: previewCardRadius,
                      }}
                    >
                      <div className="flex items-center justify-between">
                        <span
                          className="text-xs font-semibold"
                          style={{ color: previewPalette.textPrimary }}
                        >
                          Loan Performance
                        </span>
                        <span
                          className="text-[10px] font-medium"
                          style={{ color: previewPalette.link }}
                        >
                          View Ledger →
                        </span>
                      </div>
                      <svg viewBox="0 0 280 72" className="w-full h-16">
                        <line
                          x1="8"
                          y1="62"
                          x2="272"
                          y2="62"
                          stroke={previewPalette.border}
                          strokeWidth="1"
                        />
                        <polyline
                          fill="none"
                          stroke={previewPalette.chartPrimary}
                          strokeWidth="2.5"
                          points="14,52 66,42 118,36 170,24 222,18 266,10"
                        />
                        <polyline
                          fill="none"
                          stroke={previewPalette.chartSecondary}
                          strokeWidth="2"
                          points="14,58 66,50 118,46 170,38 222,30 266,24"
                        />
                        <polyline
                          fill="none"
                          stroke={previewPalette.chartTertiary}
                          strokeWidth="2"
                          strokeDasharray="4 3"
                          points="14,60 66,56 118,52 170,48 222,42 266,38"
                        />
                      </svg>
                    </div>

                    {/* Sample Form Input + Secondary Button */}
                    <div
                      className="p-2.5 border flex flex-col gap-2"
                      style={{
                        backgroundColor: previewPalette.surface,
                        borderColor: previewPalette.border,
                        borderRadius: previewCardRadius,
                      }}
                    >
                      <div className="flex flex-wrap items-center gap-2">
                        <input
                          type="text"
                          readOnly
                          value="₦250,000 • SME Credit"
                          aria-label="Preview sample input"
                          className="flex-1 min-w-[120px] rounded border px-2 py-1 text-[11px]"
                          style={{
                            backgroundColor: previewPalette.input,
                            borderColor: previewPalette.inputBorder,
                            color: previewPalette.textPrimary,
                          }}
                        />
                        <button
                          type="button"
                          onClick={() => setPreviewShowMiniModal((v) => !v)}
                          className="px-2.5 py-1 rounded border text-[11px] font-medium"
                          style={{
                            backgroundColor: previewPalette.secondaryButton,
                            borderColor: previewPalette.border,
                            color: previewPalette.textPrimary,
                          }}
                        >
                          {previewShowMiniModal ? 'Hide Modal' : 'Sample Modal'}
                        </button>
                      </div>
                    </div>

                    {/* Sample Data Table + Status Badges */}
                    <div
                      className="border overflow-hidden"
                      style={{
                        backgroundColor: previewPalette.surface,
                        borderColor: previewPalette.border,
                        borderRadius: previewCardRadius,
                      }}
                    >
                      <table className="w-full text-left text-[11px] border-collapse">
                        <thead
                          style={{
                            backgroundColor: previewPalette.tableHeader,
                            color: previewPalette.textSecondary,
                          }}
                        >
                          <tr>
                            <th className="px-2.5 py-1.5 font-medium">Facility</th>
                            <th className="px-2.5 py-1.5 font-medium text-right">Amount</th>
                            <th className="px-2.5 py-1.5 font-medium">Status</th>
                          </tr>
                        </thead>
                        <tbody>
                          <tr
                            className="border-t"
                            style={{ borderColor: previewPalette.border }}
                          >
                            <td className="px-2.5 py-1.5">Adebayo SME</td>
                            <td className="px-2.5 py-1.5 text-right tabular-nums">₦450k</td>
                            <td className="px-2.5 py-1.5">
                              <span
                                className="inline-flex items-center gap-1 font-medium"
                                style={{ color: previewPalette.success }}
                              >
                                <span className="material-symbols-outlined text-[12px]">
                                  check_circle
                                </span>
                                Approved
                              </span>
                            </td>
                          </tr>
                          <tr
                            className="border-t"
                            style={{
                              borderColor: previewPalette.border,
                              backgroundColor: previewPalette.tableRowHover,
                            }}
                          >
                            <td className="px-2.5 py-1.5">Kano Agro</td>
                            <td className="px-2.5 py-1.5 text-right tabular-nums">₦180k</td>
                            <td className="px-2.5 py-1.5">
                              <span
                                className="inline-flex items-center gap-1 font-medium"
                                style={{ color: previewPalette.danger }}
                              >
                                <span className="material-symbols-outlined text-[12px]">
                                  cancel
                                </span>
                                Declined
                              </span>
                            </td>
                          </tr>
                        </tbody>
                      </table>
                    </div>

                    {/* Sample Notification Banner & Optional Mini Modal Preview */}
                    <div
                      className="px-2.5 py-2 rounded border flex items-center justify-between gap-2 text-[11px]"
                      style={{
                        backgroundColor: previewPalette.surfaceElevated,
                        borderColor: previewPalette.border,
                        color: previewPalette.textPrimary,
                      }}
                    >
                      <span className="inline-flex items-center gap-1.5">
                        <span
                          className="material-symbols-outlined text-[14px]"
                          style={{ color: previewPalette.info }}
                        >
                          notifications
                        </span>
                        Sample notification: Repayment verified.
                      </span>
                      <span style={{ color: previewPalette.textSecondary }}>Just now</span>
                    </div>

                    {previewShowMiniModal && (
                      <div
                        className="p-3 rounded border shadow-md flex flex-col gap-2"
                        style={{
                          backgroundColor: previewPalette.modal,
                          borderColor: previewPalette.border,
                          color: previewPalette.textPrimary,
                        }}
                      >
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-bold">Sample Confirmation Modal</span>
                          <button
                            type="button"
                            onClick={() => setPreviewShowMiniModal(false)}
                            className="text-xs"
                            style={{ color: previewPalette.textSecondary }}
                          >
                            ✦
                          </button>
                        </div>
                        <p className="text-[11px]" style={{ color: previewPalette.textSecondary }}>
                          Modal background ({previewPalette.modal}) with readable hierarchy.
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="flex items-center justify-between text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant pt-1 border-t border-light-outline dark:border-dark-outline">
            <span>Interactive dark mode preview — sample data</span>
            <button
              type="button"
              onClick={() => setConfirmModal('reset')}
              className="text-light-primary dark:text-dark-on-primary-container hover:underline font-label"
            >
              Reset colours
            </button>
          </div>
        </aside>
      </div>

      {/* Publish / Reset Confirmation Modal */}
      {confirmModal && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label={confirmModal === 'publish' ? 'Confirm Publish Theme' : 'Confirm Reset Theme'}
          className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-gutter-md"
        >
          <div className="w-full max-w-md rounded-md fs-modal border p-gutter-lg flex flex-col gap-gutter-md shadow-xl">
            <div className="flex items-center gap-2">
              <span
                className={`material-symbols-outlined text-[22px] ${
                  confirmModal === 'reset' ? 'text-danger' : 'text-success'
                }`}
                aria-hidden="true"
              >
                {confirmModal === 'reset' ? 'restart_alt' : 'publish'}
              </span>
              <h3 className="font-headline text-title-lg">
                {confirmModal === 'publish'
                  ? 'Publish Theme Globally?'
                  : 'Reset Theme to Default?'}
              </h3>
            </div>

            {confirmModal === 'publish' ? (
              <div className="flex flex-col gap-2">
                <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Publishing <strong>{workingTheme.name}</strong> will immediately apply its light
                  and dark colour palettes, typography, and branding across the public website,
                  customer dashboard, and admin portal.
                </p>
                {(lightContrastIssues > 0 || darkContrastIssues > 0) &&
                  workingTheme.advanced.enforceWcagContrast && (
                    <div className="rounded border border-warning bg-gold-95/60 dark:bg-gold-30/30 p-2.5 text-xs flex items-start gap-2">
                      <span className="material-symbols-outlined text-[16px] text-warning shrink-0">
                        warning
                      </span>
                      <span>
                        Contrast check detected {lightContrastIssues} light-mode and{' '}
                        {darkContrastIssues} dark-mode pairs below 4.5:1. Review before publishing
                        if strict readability is required.
                      </span>
                    </div>
                  )}
              </div>
            ) : (
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                This will restore all Light Mode and Dark Mode colours to the default{' '}
                <strong>Atbridge Midnight</strong> configuration (#0B1220 background, #0F192B sidebar
                &amp; header, #152238 cards, and #2548B8 primary actions) and discard any saved
                drafts.
              </p>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => setConfirmModal(null)}
                className="px-4 py-2 rounded border fs-btn-secondary font-label text-label-sm"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={() => {
                  if (confirmModal === 'publish') {
                    publishTheme(workingTheme);
                  } else {
                    resetThemeToDefault();
                    setWorkingTheme(DEFAULT_THEME_CONFIG);
                    setHexDrafts({});
                  }
                  setConfirmModal(null);
                }}
                className={`px-4 py-2 rounded font-label text-label-sm font-semibold ${
                  confirmModal === 'reset'
                    ? 'bg-[#DC2626] text-white dark:bg-danger dark:text-[#042F24] hover:opacity-90'
                    : 'fs-btn-primary'
                }`}
              >
                {confirmModal === 'publish' ? 'Confirm & Publish' : 'Confirm Reset'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Import Theme JSON Modal */}
      {importModalOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Import Theme Configuration"
          className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-gutter-md"
        >
          <div className="w-full max-w-lg rounded-md fs-modal border p-gutter-lg flex flex-col gap-gutter-md shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="font-headline text-title-lg">Import Theme Configuration (JSON)</h3>
              <button
                type="button"
                onClick={() => {
                  setImportModalOpen(false);
                  setImportError('');
                }}
                aria-label="Close import modal"
                className="w-8 h-8 rounded border border-light-outline dark:border-dark-outline flex items-center justify-center"
              >
                <span className="material-symbols-outlined text-[18px]">close</span>
              </button>
            </div>

            <div className="flex items-center gap-2">
              <input
                ref={fileInputRef}
                type="file"
                accept=".json,application/json"
                onChange={handleFileUpload}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="inline-flex items-center gap-1.5 px-3 py-2 rounded border fs-btn-secondary font-label text-label-sm"
              >
                <span className="material-symbols-outlined text-[16px]">upload_file</span>
                Choose JSON File
              </button>
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                or paste exported JSON below
              </span>
            </div>

            <textarea
              rows={8}
              value={importJsonText}
              onChange={(e) => {
                setImportJsonText(e.target.value);
                setImportError('');
              }}
              placeholder='{ "name": "Custom Theme", "light": { ... }, "dark": { ... } }'
              className="w-full rounded border fs-input p-3 font-mono text-mono-sm"
            />

            {importError && (
              <div className="rounded border border-error bg-error-95 dark:bg-error-30/30 px-3 py-2 text-xs text-error dark:text-error-95 flex items-center gap-2">
                <span className="material-symbols-outlined text-[16px]">error</span>
                <span>{importError}</span>
              </div>
            )}

            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => {
                  setImportModalOpen(false);
                  setImportError('');
                }}
                className="px-4 py-2 rounded border fs-btn-secondary font-label text-label-sm"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={handleImportSubmit}
                className="px-4 py-2 rounded fs-btn-primary font-label text-label-sm font-semibold"
              >
                Validate &amp; Apply to Editor
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
};

