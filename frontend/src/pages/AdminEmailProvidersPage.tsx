import React, { useEffect, useState } from 'react';
import { ApiError, EmailProviderStatus, fetchEmailProviders, sendEmailTest, updateEmailProviders } from '../lib/api';

export const AdminEmailProvidersPage: React.FC<{ pushToast: (text: string, tone?: 'success' | 'info' | 'warning') => void }> = ({ pushToast }) => {
  const [providers, setProviders] = useState<EmailProviderStatus[]>([]);
  const [sandbox, setSandbox] = useState(false);
  const [testEmail, setTestEmail] = useState('');
  const [testProvider, setTestProvider] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testing, setTesting] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const result = await fetchEmailProviders();
      setProviders(result.providers);
      setSandbox(result.sandbox);
      setTestProvider((current) => current || result.providers[0]?.code || '');
    } catch (error) {
      pushToast(error instanceof ApiError ? error.message : 'Email provider settings could not be loaded.', 'warning');
    } finally { setLoading(false); }
  };
  useEffect(() => { void load(); }, []);

  const change = (code: string, patch: Partial<EmailProviderStatus>) => setProviders((current) => current.map((item) => item.code === code ? { ...item, ...patch } : item));
  const toggle = (item: EmailProviderStatus) => {
    if (!item.enabled && !item.configured) {
      pushToast(`${item.name} needs server credentials and a verified sender domain before it can be enabled.`, 'warning');
      return;
    }
    change(item.code, { enabled: !item.enabled, ...(item.enabled ? { primary: false } : {}) });
  };
  const makePrimary = (code: string) => setProviders((current) => current.map((item) => ({ ...item, primary: item.code === code, enabled: item.code === code ? true : item.enabled })));
  const save = async () => {
    setSaving(true);
    try {
      const result = await updateEmailProviders(providers.map(({ code, enabled, priority, primary }) => ({ code, enabled, priority, primary })));
      setProviders(result.providers);
      pushToast('Email provider routing saved.', 'success');
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Email provider settings could not be saved.', 'warning'); }
    finally { setSaving(false); }
  };
  const test = async () => {
    if (!testEmail.trim()) return;
    setTesting(true);
    try {
      const result = await sendEmailTest(testEmail.trim(), testProvider);
      pushToast(result.status === 'sent' || result.status === 'sandboxed' ? `Test email ${result.status}.` : result.error || 'Test email was not sent.', result.status === 'sent' || result.status === 'sandboxed' ? 'success' : 'warning');
      await load();
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Test email failed.', 'warning'); }
    finally { setTesting(false); }
  };

  return <div className="space-y-6">
    <div className="flex flex-col gap-3 md:flex-row md:items-end md:justify-between">
      <div><p className="text-xs font-semibold uppercase tracking-[0.18em] text-emerald-700">System configuration</p><h1 className="mt-1 text-2xl font-bold text-slate-950 dark:text-white">Email Providers</h1><p className="mt-1 max-w-3xl text-sm text-slate-600 dark:text-slate-300">Choose the primary transactional email provider and ordered backups. Credentials remain server-side and are never displayed here.</p></div>
      <div className="flex gap-2"><button type="button" onClick={() => void load()} className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-semibold">Refresh</button><button type="button" disabled={saving} onClick={() => void save()} className="rounded-lg bg-emerald-700 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{saving ? 'Saving…' : 'Save routing'}</button></div>
    </div>
    {sandbox && <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">Local email sandbox is enabled. Test messages are recorded as sandboxed and cannot reach a real recipient.</div>}
    <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-900">
      <div className="mb-4"><h2 className="font-semibold text-slate-950 dark:text-white">Provider routing</h2><p className="text-sm text-slate-500">Brevo, Mailtrap Live Sending and Mailjet are pre-ordered proposals. A provider must be configured before it can be enabled.</p></div>
      {loading ? <p className="py-8 text-center text-sm text-slate-500">Loading provider settings…</p> : <div className="space-y-3">{providers.map((item) => <div key={item.code} className="grid gap-3 rounded-lg border border-slate-200 p-4 md:grid-cols-[1.5fr_1fr_auto_auto] md:items-center dark:border-slate-700">
        <div><div className="flex flex-wrap items-center gap-2"><span className="font-semibold text-slate-900 dark:text-white">{item.name}</span><span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">{item.proposed_role}</span></div><p className="mt-1 text-xs text-slate-500">{item.configured ? 'Server credentials present' : 'Not configured'} · {item.status}</p>{item.last_error && <p className="mt-1 text-xs text-rose-600">{item.last_error}</p>}</div>
        <div className="flex items-center gap-3 text-sm"><label className="flex items-center gap-2"><input type="checkbox" checked={item.enabled} disabled={!item.configured} onChange={() => toggle(item)} /> Enabled</label><label className="flex items-center gap-2">Priority <input className="w-16 rounded border px-2 py-1" type="number" min="1" max="100" value={item.priority} onChange={(event) => change(item.code, { priority: Number(event.target.value) || 1 })} /></label></div>
        <button type="button" disabled={!item.configured} onClick={() => makePrimary(item.code)} className={`rounded-lg border px-3 py-2 text-sm ${item.primary ? 'border-emerald-600 bg-emerald-50 text-emerald-800' : 'border-slate-300 text-slate-700'} disabled:cursor-not-allowed disabled:opacity-50`}>{item.primary ? 'Primary provider' : 'Make primary'}</button>
        <div className="text-xs text-slate-500">{item.last_success_at ? `Last success ${new Date(item.last_success_at).toLocaleString()}` : 'Not tested'}</div>
      </div>)}</div>}
    </section>
    <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-900"><h2 className="font-semibold text-slate-950 dark:text-white">Send test email</h2><p className="mt-1 text-sm text-slate-500">Test one configured provider before enabling it. Transactional messages use the saved routing and failover rules.</p><div className="mt-3 grid gap-2 sm:grid-cols-[1fr_1fr_auto]"><input value={testEmail} onChange={(event) => setTestEmail(event.target.value)} type="email" placeholder="recipient@example.com" className="rounded-lg border border-slate-300 px-3 py-2" /><select value={testProvider} onChange={(event) => setTestProvider(event.target.value)} className="rounded-lg border border-slate-300 px-3 py-2">{providers.map((item) => <option key={item.code} value={item.code} disabled={!item.configured}>{item.name}{item.configured ? '' : ' (not configured)'}</option>)}</select><button type="button" disabled={testing || !testEmail.trim() || !testProvider} onClick={() => void test()} className="rounded-lg bg-emerald-700 px-4 py-2 font-semibold text-white disabled:opacity-50">{testing ? 'Sending…' : 'Send test email'}</button></div></section>
  </div>;
};
