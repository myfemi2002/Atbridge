import React, { useEffect, useState } from 'react';
import { CommunicationDashboard, CommunicationRule, fetchCommunicationDashboard, fetchCommunicationHistory, fetchCommunicationRules, runCommunicationWorker, updateCommunicationRule } from '../lib/api';

type Props = { pushToast: (message: string, tone?: 'success' | 'info' | 'warning') => void };

const money = (value: unknown) => typeof value === 'number' ? `₦${value.toLocaleString('en-NG', { minimumFractionDigits: 2 })}` : String(value ?? '—');

export const AdminCommunicationPage: React.FC<Props> = ({ pushToast }) => {
  const [dashboard, setDashboard] = useState<CommunicationDashboard | null>(null);
  const [rules, setRules] = useState<CommunicationRule[]>([]);
  const [history, setHistory] = useState<Array<Record<string, unknown>>>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<number | 'worker' | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const [nextDashboard, nextRules, nextHistory] = await Promise.all([fetchCommunicationDashboard(), fetchCommunicationRules(), fetchCommunicationHistory()]);
      setDashboard(nextDashboard); setRules(nextRules); setHistory(nextHistory);
    } catch (error) {
      pushToast(error instanceof Error ? error.message : 'Unable to load communication management.', 'warning');
    } finally { setLoading(false); }
  };

  useEffect(() => { void load(); }, []);

  const toggleRule = async (rule: CommunicationRule) => {
    setBusy(rule.id);
    try {
      const updated = await updateCommunicationRule(rule.id, { enabled: !rule.enabled });
      setRules(current => current.map(item => item.id === rule.id ? { ...item, ...updated } : item));
      pushToast(`${rule.name} ${updated.enabled ? 'enabled' : 'disabled'}.`, 'success');
    } catch (error) { pushToast(error instanceof Error ? error.message : 'The rule could not be updated.', 'warning'); }
    finally { setBusy(null); }
  };

  const runWorker = async () => {
    setBusy('worker');
    try { const result = await runCommunicationWorker(); pushToast(`Worker processed ${result.processed} message(s) and created ${result.rules_created} reminder(s).`, 'success'); await load(); }
    catch (error) { pushToast(error instanceof Error ? error.message : 'Worker could not run.', 'warning'); }
    finally { setBusy(null); }
  };

  return <div className="flex flex-col gap-gutter-lg">
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div><p className="font-label text-label-sm text-emerald-700 dark:text-emerald-300">OPERATIONS</p><h1 className="font-headline text-headline-md">Communication Management</h1><p className="mt-1 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Control customer notifications, repayment reminders and delivery history.</p></div>
      <button type="button" onClick={() => void runWorker()} disabled={busy === 'worker'} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{busy === 'worker' ? 'Running…' : 'Run worker once'}</button>
    </div>
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {[['Upcoming repayments', dashboard?.upcoming_count ?? 0, 'text-blue-700'], ['Overdue repayments', dashboard?.overdue_count ?? 0, 'text-red-700'], ['Paid obligations', dashboard?.paid_count ?? 0, 'text-emerald-700'], ['Tracked obligations', dashboard?.total_obligations ?? 0, 'text-slate-900 dark:text-white']].map(([label, value, tone]) => <section key={String(label)} className="fs-card border p-5"><p className="text-sm text-slate-500">{label}</p><p className={`mt-2 text-3xl font-bold ${tone}`}>{value}</p></section>)}
    </div>
    <section className="fs-card border p-5"><div className="flex items-center justify-between gap-3"><div><h2 className="text-lg font-semibold">Reminder rules</h2><p className="mt-1 text-sm text-slate-500">Defaults are disabled. Enabling a rule schedules messages; it does not bypass recipient preferences or provider safety.</p></div><button type="button" onClick={() => void load()} className="rounded-lg border px-3 py-2 text-sm">Refresh</button></div><div className="mt-4 divide-y dark:divide-slate-700">{loading && <p className="py-6 text-sm text-slate-500">Loading rules…</p>}{!loading && rules.map(rule => <div key={rule.id} className="flex flex-wrap items-center justify-between gap-4 py-4"><div><p className="font-semibold">{rule.name}</p><p className="text-sm text-slate-500">{rule.description}</p><p className="mt-1 text-xs text-slate-500">{rule.days_offset} day(s) before · {rule.send_time} {rule.timezone} · {rule.channels.join(', ')}</p></div><button type="button" onClick={() => void toggleRule(rule)} disabled={busy === rule.id} className={`rounded-full px-4 py-2 text-sm font-semibold ${rule.enabled ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'} disabled:opacity-50`}>{rule.enabled ? 'Enabled' : 'Disabled'}</button></div>)}</div></section>
    <div className="grid gap-gutter-lg xl:grid-cols-2">
      <section className="fs-card border p-5"><h2 className="text-lg font-semibold">Upcoming repayments</h2><div className="mt-3 space-y-3">{dashboard?.upcoming.length ? dashboard.upcoming.map(item => <div key={`${item.loan_id}-${item.installment_id}`} className="rounded-lg border p-3"><div className="flex justify-between gap-3"><span className="font-semibold">{item.loan_reference}</span><span className="text-sm text-blue-700">{item.due_date}</span></div><p className="mt-1 text-sm text-slate-500">{item.customer_name} · {money(item.amount_due)}</p></div>) : <p className="py-6 text-sm text-slate-500">No upcoming repayment obligations.</p>}</div></section>
      <section className="fs-card border p-5"><h2 className="text-lg font-semibold">Overdue repayments</h2><div className="mt-3 space-y-3">{dashboard?.overdue.length ? dashboard.overdue.map(item => <div key={`${item.loan_id}-${item.installment_id}`} className="rounded-lg border border-red-200 p-3 dark:border-red-900"><div className="flex justify-between gap-3"><span className="font-semibold">{item.loan_reference}</span><span className="text-sm text-red-700">{item.days_until_due} days</span></div><p className="mt-1 text-sm text-slate-500">{item.customer_name} · {money(item.amount_due)}</p></div>) : <p className="py-6 text-sm text-slate-500">No overdue repayment obligations.</p>}</div></section>
    </div>
    <section className="fs-card border p-5"><h2 className="text-lg font-semibold">Recent communication history</h2><div className="mt-3 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b text-xs uppercase text-slate-500"><th className="py-2">Subject</th><th className="py-2">Channels</th><th className="py-2">Status</th><th className="py-2">Scheduled</th></tr></thead><tbody>{history.slice(0, 8).map(item => <tr key={String(item.id)} className="border-b last:border-0"><td className="py-3">{String(item.subject ?? '')}</td><td className="py-3">{Array.isArray(item.channels) ? item.channels.join(', ') : ''}</td><td className="py-3">{String(item.status ?? '')}</td><td className="py-3">{String(item.scheduled_at ?? '')}</td></tr>)}{history.length === 0 && <tr><td colSpan={4} className="py-6 text-center text-slate-500">No communication messages recorded.</td></tr>}</tbody></table></div></section>
  </div>;
};
