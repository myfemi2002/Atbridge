import React, { useEffect, useMemo, useState } from 'react';
import { ApiError, fetchAdminModules, ModuleRecord, updateAdminModule } from '../lib/api';

type PendingChange = { module: ModuleRecord; field: 'admin_enabled' | 'customer_enabled' | 'operational_status'; value: boolean | string };

const statusLabel: Record<string, string> = {
  enabled: 'Enabled',
  restricted: 'Restricted',
  disabled: 'Disabled',
};

const implementationLabel = (value: string) => value.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());

export const AdminModuleManagementPage: React.FC<{ pushToast: (text: string, tone?: 'success' | 'info' | 'warning') => void; refreshModuleAvailability?: () => Promise<void> }> = ({ pushToast, refreshModuleAvailability }) => {
  const [modules, setModules] = useState<ModuleRecord[]>([]);
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('all');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [pending, setPending] = useState<PendingChange | null>(null);
  const [reason, setReason] = useState('');
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      setModules(await fetchAdminModules());
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Modules could not be loaded.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void load(); }, []);

  const categories = useMemo(() => ['all', ...Array.from(new Set(modules.map((module) => module.category)))], [modules]);
  const filtered = useMemo(() => modules.filter((module) => {
    const matchesQuery = !query.trim() || `${module.module_name} ${module.module_key} ${module.description}`.toLowerCase().includes(query.toLowerCase());
    return matchesQuery && (category === 'all' || module.category === category);
  }), [category, modules, query]);
  const counts = useMemo(() => ({
    total: modules.length,
    enabled: modules.filter((module) => module.operational_status === 'enabled' && module.implementation_status === 'operational').length,
    restricted: modules.filter((module) => module.operational_status === 'restricted').length,
    notReady: modules.filter((module) => module.implementation_status !== 'operational').length,
  }), [modules]);

  const beginChange = (module: ModuleRecord, field: PendingChange['field'], value: PendingChange['value']) => {
    if (module.is_protected && field === 'operational_status' && value === 'disabled') {
      pushToast('Protected modules cannot be disabled.', 'warning');
      return;
    }
    if (field === 'operational_status' && value === 'enabled' && module.implementation_status !== 'operational') {
      pushToast('A module must be operational before it can be enabled.', 'warning');
      return;
    }
    setPending({ module, field, value });
    setReason('');
  };

  const save = async () => {
    if (!pending || reason.trim().length < 3) return;
    setSaving(true);
    try {
      const updated = await updateAdminModule(pending.module.id, {
        [pending.field]: pending.value,
        reason: reason.trim(),
        expected_version: pending.module.version,
      });
      setModules((current) => current.map((module) => module.id === updated.id ? updated : module));
      setPending(null);
      await refreshModuleAvailability?.();
      pushToast(`${updated.module_name} was updated.`, 'success');
    } catch (err) {
      pushToast(err instanceof ApiError ? err.message : 'The module could not be updated.', 'warning');
      if (err instanceof ApiError && err.status === 409) void load();
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.18em] text-emerald-700">System configuration</p>
          <h1 className="mt-1 text-2xl font-bold text-slate-950 dark:text-white">Module Management</h1>
          <p className="mt-1 max-w-2xl text-sm text-slate-600 dark:text-slate-300">Control which approved product areas are visible and operational in each portal. Changes are audited and protected modules cannot be disabled.</p>
        </div>
        <button type="button" onClick={() => void load()} className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-600 dark:text-slate-200 dark:hover:bg-slate-800">Refresh</button>
      </div>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {[
          ['Total modules', counts.total, 'text-slate-900 dark:text-white'],
          ['Operational', counts.enabled, 'text-emerald-700'],
          ['Restricted', counts.restricted, 'text-amber-700'],
          ['Needs work', counts.notReady, 'text-slate-600 dark:text-slate-300'],
        ].map(([label, value, color]) => <div key={String(label)} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-900"><p className="text-xs text-slate-500">{label}</p><p className={`mt-1 text-2xl font-bold ${color}`}>{value}</p></div>)}
      </div>

      <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm md:flex-row dark:border-slate-700 dark:bg-slate-900">
        <label className="flex-1"><span className="sr-only">Search modules</span><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search modules" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-600 dark:border-slate-600 dark:bg-slate-800" /></label>
        <label><span className="sr-only">Filter by category</span><select value={category} onChange={(event) => setCategory(event.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-600 dark:bg-slate-800 md:w-48">{categories.map((item) => <option key={item} value={item}>{item === 'all' ? 'All categories' : implementationLabel(item)}</option>)}</select></label>
      </div>

      {error && <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-700">{error}</div>}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm dark:border-slate-700 dark:bg-slate-900">
        <div className="overflow-x-auto">
          <table className="min-w-[900px] w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500 dark:bg-slate-800"><tr><th className="px-4 py-3">Module</th><th className="px-4 py-3">Portals</th><th className="px-4 py-3">Operational status</th><th className="px-4 py-3">Implementation</th><th className="px-4 py-3">Controls</th></tr></thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
              {loading && <tr><td colSpan={5} className="px-4 py-10 text-center text-slate-500">Loading module registry…</td></tr>}
              {!loading && filtered.length === 0 && <tr><td colSpan={5} className="px-4 py-10 text-center text-slate-500">No modules match this filter.</td></tr>}
              {!loading && filtered.map((module) => <tr key={module.id} className="align-top"><td className="px-4 py-4"><div className="flex items-start gap-3"><span className="material-symbols-outlined mt-0.5 text-emerald-700" aria-hidden="true">{module.icon}</span><div><p className="font-semibold text-slate-900 dark:text-white">{module.module_name}{module.is_protected && <span className="ml-2 rounded-full bg-slate-100 px-2 py-0.5 text-[10px] uppercase text-slate-600 dark:bg-slate-800 dark:text-slate-300">Protected</span>}</p><p className="font-mono text-xs text-slate-500">{module.module_key}</p><p className="mt-1 max-w-sm text-xs text-slate-500">{module.description}</p></div></div></td><td className="px-4 py-4"><div className="space-y-2">{module.supports_admin_portal && <PortalToggle label="Admin" checked={module.admin_enabled} disabled={module.implementation_status !== 'operational'} onChange={(value) => beginChange(module, 'admin_enabled', value)} />}{module.supports_customer_portal && <PortalToggle label="Customer" checked={module.customer_enabled} disabled={module.implementation_status !== 'operational'} onChange={(value) => beginChange(module, 'customer_enabled', value)} />}</div></td><td className="px-4 py-4"><select aria-label={`${module.module_name} status`} value={module.operational_status} onChange={(event) => beginChange(module, 'operational_status', event.target.value)} className="rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-600 dark:bg-slate-800"><option value="enabled">{statusLabel.enabled}</option><option value="restricted">{statusLabel.restricted}</option><option value="disabled">{statusLabel.disabled}</option></select></td><td className="px-4 py-4"><span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${module.implementation_status === 'operational' ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'}`}>{implementationLabel(module.implementation_status)}</span></td><td className="px-4 py-4 text-xs text-slate-500">Version {module.version}<br />Updated {new Date(module.updated_at).toLocaleDateString('en-NG')}</td></tr>)}
            </tbody>
          </table>
        </div>
      </div>

      {pending && <div role="dialog" aria-modal="true" aria-labelledby="module-change-title" className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"><div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl dark:bg-slate-900"><h2 id="module-change-title" className="text-lg font-bold text-slate-950 dark:text-white">Confirm module change</h2><p className="mt-2 text-sm text-slate-600 dark:text-slate-300">You are changing <strong>{pending.module.module_name}</strong>. This will be recorded in the module history and security audit log.</p><label className="mt-4 block text-sm font-semibold text-slate-700 dark:text-slate-200">Reason<textarea autoFocus value={reason} onChange={(event) => setReason(event.target.value)} rows={3} className="mt-1 w-full rounded-lg border border-slate-300 p-3 text-sm dark:border-slate-600 dark:bg-slate-800" placeholder="Explain why this change is required" /></label><div className="mt-5 flex justify-end gap-2"><button type="button" onClick={() => setPending(null)} className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold dark:border-slate-600">Cancel</button><button type="button" disabled={saving || reason.trim().length < 3} onClick={() => void save()} className="rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50">{saving ? 'Saving…' : 'Confirm change'}</button></div></div></div>}
    </div>
  );
};

const PortalToggle: React.FC<{ label: string; checked: boolean; disabled: boolean; onChange: (value: boolean) => void }> = ({ label, checked, disabled, onChange }) => <label className="flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300"><span>{label}</span><button type="button" role="switch" aria-checked={checked} aria-label={`${label} portal`} disabled={disabled} onClick={() => onChange(!checked)} className={`relative h-5 w-9 rounded-full transition ${checked ? 'bg-emerald-600' : 'bg-slate-300 dark:bg-slate-700'} disabled:cursor-not-allowed disabled:opacity-50`}><span className={`absolute top-0.5 h-4 w-4 rounded-full bg-white transition ${checked ? 'left-4' : 'left-0.5'}`} /></button></label>;
