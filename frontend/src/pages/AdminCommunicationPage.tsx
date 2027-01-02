import React, { useEffect, useState } from 'react';
import {
  CommunicationDashboard,
  CommunicationRule,
  fetchCommunicationDashboard,
  fetchCommunicationHistory,
  fetchCommunicationRules,
  fetchCommunicationSpecialDays,
  createCommunicationSpecialDay,
  updateCommunicationSpecialDay,
  updateCommunicationAutomation,
  updateCommunicationRule,
} from '../lib/api';

type Props = { pushToast: (message: string, tone?: 'success' | 'info' | 'warning') => void };

const money = (value: unknown) => typeof value === 'number'
  ? `₦${value.toLocaleString('en-NG', { minimumFractionDigits: 2 })}`
  : String(value ?? '—');

const dateTime = (value?: string | null) => value
  ? new Date(value).toLocaleString('en-NG', { dateStyle: 'medium', timeStyle: 'short' })
  : 'Not recorded yet';

const statusLabel = (value: string) => value.charAt(0).toUpperCase() + value.slice(1);

export const AdminCommunicationPage: React.FC<Props> = ({ pushToast }) => {
  const [dashboard, setDashboard] = useState<CommunicationDashboard | null>(null);
  const [rules, setRules] = useState<CommunicationRule[]>([]);
  const [history, setHistory] = useState<Array<Record<string, unknown>>>([]);
  const [specialDays, setSpecialDays] = useState<Array<{ id: number; code: string; name: string; occasion_date: string; send_time: string; timezone: string; template_code: string; channels: string[]; recurrence: string; enabled: boolean }>>([]);
  const [specialDayForm, setSpecialDayForm] = useState({ code: '', name: '', occasion_date: '', send_time: '08:00' });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<number | 'automation' | null>(null);

  const load = async (showLoading = true) => {
    if (showLoading) setLoading(true);
    try {
      const [nextDashboard, nextRules, nextHistory, nextSpecialDays] = await Promise.all([
        fetchCommunicationDashboard(),
        fetchCommunicationRules(),
        fetchCommunicationHistory(),
        fetchCommunicationSpecialDays(),
      ]);
      setDashboard(nextDashboard);
      setRules(nextRules);
      setHistory(nextHistory);
      setSpecialDays(nextSpecialDays);
    } catch (error) {
      pushToast(error instanceof Error ? error.message : 'Unable to load communication management.', 'warning');
    } finally {
      if (showLoading) setLoading(false);
    }
  };

  const saveSpecialDay = async (event: React.FormEvent) => {
    event.preventDefault();
    try {
      const created = await createCommunicationSpecialDay({ ...specialDayForm, channels: ['in_app', 'email'], recurrence: 'annual', enabled: false });
      setSpecialDayForm({ code: '', name: '', occasion_date: '', send_time: '08:00' });
      pushToast('Special day saved in disabled state. Enable it after approval.', 'success');
      await load();
      return created;
    } catch (error) { pushToast(error instanceof Error ? error.message : 'The special day could not be saved.', 'warning'); }
  };

  const toggleSpecialDay = async (day: typeof specialDays[number]) => {
    try {
      await updateCommunicationSpecialDay(day.id, { ...day, enabled: !day.enabled });
      await load(false);
      pushToast(`${day.name} ${day.enabled ? 'disabled' : 'enabled'}.`, 'success');
    } catch (error) { pushToast(error instanceof Error ? error.message : 'The special day could not be updated.', 'warning'); }
  };

  useEffect(() => {
    void load();
    const timer = window.setInterval(() => void load(), 60_000);
    return () => window.clearInterval(timer);
  }, []);

  const toggleRule = async (rule: CommunicationRule) => {
    setBusy(rule.id);
    try {
      const updated = await updateCommunicationRule(rule.id, { enabled: !rule.enabled });
      setRules(current => current.map(item => item.id === rule.id ? { ...item, ...updated } : item));
      pushToast(`${rule.name} ${updated.enabled ? 'enabled' : 'disabled'}.`, 'success');
    } catch (error) {
      pushToast(error instanceof Error ? error.message : 'The rule could not be updated.', 'warning');
    } finally {
      setBusy(null);
    }
  };

  const togglePause = async () => {
    const automation = dashboard?.automation;
    if (!automation) return;
    setBusy('automation');
    try {
      await updateCommunicationAutomation({ emergency_paused: !automation.emergency_paused });
      pushToast(automation.emergency_paused ? 'Outbound communication resumed.' : 'Outbound communication paused.', 'success');
      await load();
    } catch (error) {
      pushToast(error instanceof Error ? error.message : 'Automation state could not be updated.', 'warning');
    } finally {
      setBusy(null);
    }
  };

  const automation = dashboard?.automation;
  const status = automation?.status ?? 'offline';
  const statusTone = status === 'running' ? 'text-emerald-700 bg-emerald-50' : status === 'paused' ? 'text-amber-700 bg-amber-50' : 'text-red-700 bg-red-50';

  return <div className="flex flex-col gap-gutter-lg">
    <div className="flex flex-wrap items-start justify-between gap-4">
      <div>
        <p className="font-label text-label-sm text-emerald-700 dark:text-emerald-300">OPERATIONS</p>
        <h1 className="font-headline text-headline-md">Communication Management</h1>
        <p className="mt-1 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Automated customer notifications and repayment monitoring.</p>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <span className={`rounded-full px-3 py-1.5 text-sm font-semibold ${statusTone}`}>Automation {statusLabel(status)}</span>
        <button type="button" onClick={() => void togglePause()} disabled={!automation || busy === 'automation'} className="rounded-lg border px-3 py-2 text-sm disabled:opacity-50">
          {automation?.emergency_paused ? 'Resume automation' : 'Emergency pause'}
        </button>
        <button type="button" onClick={() => void load()} className="rounded-lg border px-3 py-2 text-sm">Refresh</button>
      </div>
    </div>

    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {[
        ['Upcoming repayments', dashboard?.upcoming_count ?? 0, 'text-blue-700'],
        ['Overdue repayments', dashboard?.overdue_count ?? 0, 'text-red-700'],
        ['Paid obligations', dashboard?.paid_count ?? 0, 'text-emerald-700'],
        ['Tracked obligations', dashboard?.total_obligations ?? 0, 'text-slate-900 dark:text-white'],
      ].map(([label, value, tone]) => <section key={String(label)} className="fs-card border p-5"><p className="text-sm text-slate-500">{label}</p><p className={`mt-2 text-3xl font-bold ${tone}`}>{value}</p></section>)}
    </div>

    <section className="fs-card border p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h2 className="text-lg font-semibold">Automation service</h2><p className="mt-1 text-sm text-slate-500">The supervised database-backed worker continues when this page is closed.</p></div>
        <span className={`rounded-full px-3 py-1 text-sm font-semibold ${statusTone}`}>{statusLabel(status)}</span>
      </div>
      <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4 text-sm">
        <div><p className="text-slate-500">Background scheduler</p><p className="mt-1 font-semibold">{automation?.scheduler_status === 'running' ? 'Active' : statusLabel(automation?.scheduler_status ?? 'offline')}</p></div>
        <div><p className="text-slate-500">Repayment monitoring</p><p className="mt-1 font-semibold">Automatic</p></div>
        <div><p className="text-slate-500">Last successful check</p><p className="mt-1 font-semibold">{dateTime(automation?.last_successful_evaluation_at)}</p></div>
        <div><p className="text-slate-500">Time zone</p><p className="mt-1 font-semibold">{automation?.business_timezone ?? 'Africa/Lagos'}</p></div>
      </div>
      <div className="mt-4 grid gap-4 sm:grid-cols-3 border-t pt-4 text-sm">
        <div><p className="text-slate-500">Next scheduled evaluation</p><p className="mt-1 font-semibold">{dateTime(automation?.next_evaluation_at)}</p></div>
        <div><p className="text-slate-500">Pending jobs</p><p className="mt-1 font-semibold">{automation?.pending_job_count ?? 0}</p></div>
        <div><p className="text-slate-500">Failed jobs</p><p className="mt-1 font-semibold text-red-700">{automation?.failed_job_count ?? 0}</p></div>
      </div>
      {automation?.last_error && <p className="mt-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">Last worker error: {automation.last_error}</p>}
      <div className="mt-4 border-t pt-4"><p className="text-sm font-semibold">Provider availability</p><div className="mt-2 flex flex-wrap gap-2">{automation?.providers?.map(provider => <span key={provider.code} className={`rounded-full px-3 py-1 text-xs font-semibold ${provider.status === 'healthy' || provider.status === 'sandbox' ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-700'}`}>{provider.name}: {provider.status}</span>) ?? <span className="text-sm text-slate-500">No provider health data</span>}</div></div>
    </section>

    <section className="fs-card border p-5">
      <div><h2 className="text-lg font-semibold">Reminder rules</h2><p className="mt-1 text-sm text-slate-500">Rules are evaluated automatically. External delivery remains subject to provider configuration, consent and rule safety.</p></div>
      <div className="mt-4 divide-y dark:divide-slate-700">
        {loading && <p className="py-6 text-sm text-slate-500">Loading rules…</p>}
        {!loading && rules.map(rule => <div key={rule.id} className="flex flex-wrap items-center justify-between gap-4 py-4">
          <div><p className="font-semibold">{rule.name}</p><p className="text-sm text-slate-500">{rule.description}</p><p className="mt-1 text-xs text-slate-500">{rule.days_offset ? `${rule.days_offset} day(s) before` : 'Daily assessment'} · {rule.send_time} {rule.timezone} · {rule.channels.join(', ')}</p></div>
          <button type="button" onClick={() => void toggleRule(rule)} disabled={busy === rule.id} className={`rounded-full px-4 py-2 text-sm font-semibold ${rule.enabled ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'} disabled:opacity-50`}>{rule.enabled ? 'Active' : 'Disabled'}</button>
        </div>)}
      </div>
    </section>

    <section className="fs-card border p-5"><div><h2 className="text-lg font-semibold">Approved special days</h2><p className="mt-1 text-sm text-slate-500">Create an approved annual occasion, then enable it when the template and audience have been reviewed.</p></div><form onSubmit={(event) => void saveSpecialDay(event)} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5"><input required value={specialDayForm.code} onChange={event => setSpecialDayForm(current => ({ ...current, code: event.target.value }))} placeholder="Code e.g. christmas" className="rounded-lg border px-3 py-2 text-sm" /><input required value={specialDayForm.name} onChange={event => setSpecialDayForm(current => ({ ...current, name: event.target.value }))} placeholder="Occasion name" className="rounded-lg border px-3 py-2 text-sm" /><input required type="date" value={specialDayForm.occasion_date} onChange={event => setSpecialDayForm(current => ({ ...current, occasion_date: event.target.value }))} className="rounded-lg border px-3 py-2 text-sm" /><input required type="time" value={specialDayForm.send_time} onChange={event => setSpecialDayForm(current => ({ ...current, send_time: event.target.value }))} className="rounded-lg border px-3 py-2 text-sm" /><button type="submit" className="rounded-lg bg-emerald-800 px-3 py-2 text-sm font-semibold text-white">Save occasion</button></form><div className="mt-4 divide-y dark:divide-slate-700">{specialDays.map(day => <div key={day.id} className="flex flex-wrap items-center justify-between gap-3 py-3"><div><p className="font-semibold">{day.name}</p><p className="text-xs text-slate-500">{day.occasion_date} · {day.send_time} {day.timezone}</p></div><button type="button" onClick={() => void toggleSpecialDay(day)} className={`rounded-full px-3 py-1 text-xs font-semibold ${day.enabled ? 'bg-emerald-100 text-emerald-800' : 'bg-slate-100 text-slate-600'}`}>{day.enabled ? 'Active' : 'Disabled'}</button></div>)}{!specialDays.length && <p className="py-4 text-sm text-slate-500">No special days have been configured.</p>}</div></section>

    <div className="grid gap-gutter-lg xl:grid-cols-2">
      <section className="fs-card border p-5"><h2 className="text-lg font-semibold">Upcoming repayments</h2><div className="mt-3 space-y-3">{dashboard?.upcoming.length ? dashboard.upcoming.map(item => <div key={`${item.loan_id}-${item.installment_id}`} className="rounded-lg border p-3"><div className="flex justify-between gap-3"><span className="font-semibold">{item.loan_reference}</span><span className="text-sm text-blue-700">{item.due_date}</span></div><p className="mt-1 text-sm text-slate-500">{item.customer_name} · {money(item.amount_due)}</p></div>) : <p className="py-6 text-sm text-slate-500">No upcoming repayment obligations.</p>}</div></section>
      <section className="fs-card border p-5"><h2 className="text-lg font-semibold">Overdue repayments</h2><div className="mt-3 space-y-3">{dashboard?.overdue.length ? dashboard.overdue.map(item => <div key={`${item.loan_id}-${item.installment_id}`} className="rounded-lg border border-red-200 p-3 dark:border-red-900"><div className="flex justify-between gap-3"><span className="font-semibold">{item.loan_reference}</span><span className="text-sm text-red-700">{Math.abs(Number(item.days_until_due ?? 0))} days overdue</span></div><p className="mt-1 text-sm text-slate-500">{item.customer_name} · {money(item.amount_due)}</p></div>) : <p className="py-6 text-sm text-slate-500">No overdue repayment obligations.</p>}</div></section>
    </div>

    <section className="fs-card border p-5"><h2 className="text-lg font-semibold">Recent communication history</h2><div className="mt-3 overflow-x-auto"><table className="w-full text-left text-sm"><thead><tr className="border-b text-xs uppercase text-slate-500"><th className="py-2">Subject</th><th className="py-2">Channels</th><th className="py-2">Status</th><th className="py-2">Scheduled</th></tr></thead><tbody>{history.slice(0, 8).map(item => <tr key={String(item.id)} className="border-b last:border-0"><td className="py-3">{String(item.subject ?? '')}</td><td className="py-3">{Array.isArray(item.channels) ? item.channels.join(', ') : ''}</td><td className="py-3">{String(item.status ?? '')}</td><td className="py-3">{dateTime(String(item.scheduled_at ?? ''))}</td></tr>)}{history.length === 0 && <tr><td colSpan={4} className="py-6 text-center text-slate-500">No communication messages recorded.</td></tr>}</tbody></table></div></section>
  </div>;
};
