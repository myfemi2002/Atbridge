import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { ApiError, SettlementDetail, SettlementRequest, SettlementRow, SettlementSummary, downloadAdminSettlementStatement, fetchAdminSettlement, fetchAdminSettlementRequests, fetchAdminSettlements, fetchAdminSettlementSummary, reconcileAdminSettlements } from '../lib/api';

const naira = (value: string | number | null | undefined) => value === null || value === undefined ? 'Not available' : `₦${Number(value).toLocaleString('en-NG', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const label = (value: string) => value.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
const statusClass = (status: string) => status === 'settled' || status === 'completed' ? 'bg-emerald-100 text-emerald-800' : status === 'pending_closure' ? 'bg-amber-100 text-amber-800' : status === 'reopened' ? 'bg-red-100 text-red-800' : 'bg-slate-100 text-slate-700';

const Card: React.FC<{ children: React.ReactNode; className?: string }> = ({ children, className = '' }) => <section className={`rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-700 dark:bg-slate-900 ${className}`}>{children}</section>;
const Button: React.FC<React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: 'primary' | 'secondary' }> = ({ children, variant = 'primary', className = '', ...props }) => <button {...props} className={`inline-flex items-center justify-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold transition disabled:cursor-not-allowed disabled:opacity-50 ${variant === 'primary' ? 'bg-emerald-800 text-white hover:bg-emerald-900' : 'border border-slate-300 bg-white text-slate-800 hover:bg-slate-50 dark:border-slate-600 dark:bg-slate-900 dark:text-white dark:hover:bg-slate-800'} ${className}`}>{children}</button>;

const StatCard: React.FC<{ title: string; value: string | number; hint?: string }> = ({ title, value, hint }) => <Card><p className="text-xs text-slate-500">{title}</p><p className="mt-2 text-2xl font-bold text-slate-950 dark:text-white">{value}</p>{hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}</Card>;

const saveBlob = (blob: Blob, name: string) => { const url = URL.createObjectURL(blob); const anchor = document.createElement('a'); anchor.href = url; anchor.download = name; anchor.click(); URL.revokeObjectURL(url); };

export const AdminSettledLoansPage: React.FC = () => {
  const { pushToast } = useApp();
  const [summary, setSummary] = useState<SettlementSummary | null>(null);
  const [rows, setRows] = useState<SettlementRow[]>([]);
  const [requests, setRequests] = useState<SettlementRequest[]>([]);
  const [selected, setSelected] = useState<SettlementDetail | null>(null);
  const [query, setQuery] = useState('');
  const [type, setType] = useState('');
  const [status, setStatus] = useState('');
  const [tab, setTab] = useState<'records' | 'requests'>('records');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true); setError('');
    try {
      const [dashboard, totals, pendingRequests] = await Promise.all([
        fetchAdminSettlements({ q: query, settlement_type: type, status_filter: status, limit: 100 }),
        fetchAdminSettlementSummary(),
        fetchAdminSettlementRequests('pending_review'),
      ]);
      setRows(dashboard.items); setSummary(totals); setRequests(pendingRequests);
    } catch (cause) { setError(cause instanceof ApiError ? cause.message : 'Unable to load settled loans.'); }
    finally { setLoading(false); }
  };

  useEffect(() => { void load(); }, [type, status]);

  const filteredRows = useMemo(() => rows.filter((row) => !tab || tab === 'records'), [rows, tab]);
  const exportRows = () => {
    const header = ['Reference', 'Customer', 'Customer reference', 'Loan', 'Product', 'Type', 'Status', 'Principal repaid', 'Interest repaid', 'Total repaid', 'Settlement date'];
    const lines = [header, ...filteredRows.map((row) => [row.reference, row.customer_name, row.customer_reference ?? '', row.loan_reference ?? '', row.product_name, row.settlement_type, row.status, row.principal_repaid, row.interest_repaid, row.total_repaid, row.settlement_date])].map((line) => line.map((value) => `"${String(value).replace(/"/g, '""')}"`).join(','));
    saveBlob(new Blob([lines.join('\n')], { type: 'text/csv;charset=utf-8' }), 'atbridge-settled-loans.csv');
  };
  const openDetails = async (row: SettlementRow) => {
    try { setSelected(await fetchAdminSettlement(row.id)); } catch (cause) { pushToast(cause instanceof ApiError ? cause.message : 'Unable to load settlement details.', 'warning'); }
  };
  const downloadStatement = async (id: number, reference: string) => {
    try { saveBlob(await downloadAdminSettlementStatement(id), `Atbridge-Settlement-${reference}.pdf`); } catch (cause) { pushToast(cause instanceof ApiError ? cause.message : 'Unable to download settlement statement.', 'warning'); }
  };
  const reconcile = async () => {
    try { const result = await reconcileAdminSettlements(); pushToast(`${result.finalized} zero-balance loan${result.finalized === 1 ? '' : 's'} finalized from verified records.`, 'success'); await load(); } catch (cause) { pushToast(cause instanceof ApiError ? cause.message : 'Unable to assess zero-balance loans.', 'warning'); }
  };

  if (loading && !summary) return <div className="rounded-xl border bg-white p-8 text-center text-sm text-slate-500">Loading settled loans…</div>;
  if (error && !summary) return <Card><h1 className="text-xl font-bold">Settled Loans</h1><p className="mt-2 text-sm text-red-700">{error}</p><Button className="mt-4" onClick={() => void load()}>Try again</Button></Card>;

  return <div className="flex flex-col gap-5 pb-8">
    <div className="flex flex-wrap items-end justify-between gap-3"><div><p className="text-sm font-semibold text-emerald-800">Loan management</p><h1 className="mt-1 font-headline text-headline-lg">Settled Loans</h1><p className="mt-1 text-sm text-slate-500">Permanent records of loans closed from verified repayment activity.</p></div><div className="flex flex-wrap gap-2"><Button variant="secondary" onClick={reconcile}>Assess zero-balance loans</Button><Button variant="secondary" onClick={() => void load()}>Refresh</Button><Button onClick={exportRows}>Download report</Button></div></div>
    <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4"><StatCard title="Total settled loans" value={summary?.total_settled_loans ?? 0} hint={`${summary?.settled_this_month ?? 0} settled this month`} /><StatCard title="Principal recovered" value={naira(summary?.total_principal_recovered)} /><StatCard title="Interest recovered" value={naira(summary?.total_interest_recovered)} /><StatCard title="Pending closure" value={summary?.pending_closure ?? 0} hint={`${summary?.early_settlements ?? 0} early settlement records`} /></div>
    <Card className="p-3"><div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 dark:border-slate-700"><button type="button" onClick={() => setTab('records')} className={`rounded-lg px-3 py-2 text-sm font-semibold ${tab === 'records' ? 'bg-emerald-800 text-white' : 'hover:bg-slate-100 dark:hover:bg-white/10'}`}>Settled records ({summary?.total_settled_loans ?? 0})</button><button type="button" onClick={() => setTab('requests')} className={`rounded-lg px-3 py-2 text-sm font-semibold ${tab === 'requests' ? 'bg-emerald-800 text-white' : 'hover:bg-slate-100 dark:hover:bg-white/10'}`}>Early-settlement requests ({requests.length})</button></div>
      {tab === 'records' ? <><div className="flex flex-wrap gap-2 py-3"><input value={query} onChange={(event) => setQuery(event.target.value)} onKeyDown={(event) => { if (event.key === 'Enter') void load(); }} placeholder="Search customer, loan or settlement reference…" className="min-w-[260px] flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm outline-none focus:border-emerald-700 dark:border-slate-600 dark:bg-slate-950" /><select value={type} onChange={(event) => setType(event.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-600 dark:bg-slate-950"><option value="">All settlement types</option><option value="normal">Normal</option><option value="early">Early</option><option value="recovery">Recovery</option></select><select value={status} onChange={(event) => setStatus(event.target.value)} className="rounded-lg border border-slate-300 px-3 py-2 text-sm dark:border-slate-600 dark:bg-slate-950"><option value="">All statuses</option><option value="settled">Settled</option><option value="pending_closure">Pending closure</option><option value="reopened">Reopened</option></select><Button variant="secondary" onClick={() => void load()}>Search</Button></div>
        {filteredRows.length ? <div className="overflow-x-auto"><table className="w-full min-w-[900px] text-left text-sm"><thead className="bg-emerald-50 text-xs uppercase text-slate-600 dark:bg-emerald-950/40 dark:text-slate-300"><tr>{['Customer / loan', 'Principal', 'Settlement type', 'Status', 'Settlement date', 'Action'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y divide-slate-200 dark:divide-slate-700">{filteredRows.map((row) => <tr key={row.id} className="align-top"><td className="px-3 py-3"><p className="font-semibold">{row.customer_name}</p><p className="text-xs text-slate-500">{row.customer_reference || 'No customer reference'} · {row.loan_reference || 'No loan reference'}</p></td><td className="px-3 py-3"><p>{naira(row.original_principal)}</p><p className="text-xs text-slate-500">Repaid {naira(row.total_repaid)}</p></td><td className="px-3 py-3">{label(row.settlement_type)}</td><td className="px-3 py-3"><span className={`rounded-full px-2 py-1 text-xs font-semibold ${statusClass(row.status)}`}>{label(row.status)}</span></td><td className="px-3 py-3">{new Date(row.settlement_date).toLocaleDateString('en-NG')}</td><td className="px-3 py-3"><Button variant="secondary" onClick={() => void openDetails(row)}>View record</Button></td></tr>)}</tbody></table></div> : <div className="p-8 text-center text-sm text-slate-500">No verified settlement records match these filters.</div>}
      </> : <div className="overflow-x-auto py-3">{requests.length ? <table className="w-full min-w-[700px] text-left text-sm"><thead className="bg-amber-50 text-xs uppercase text-slate-600"><tr>{['Request', 'Customer / loan', 'Requested date', 'Current quote', 'Status'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y divide-slate-200">{requests.map((request) => <tr key={request.id}><td className="px-3 py-3 font-semibold">{request.reference}</td><td className="px-3 py-3">{request.customer_name || 'Customer'}<p className="text-xs text-slate-500">{request.loan_reference || `Loan #${request.loan_id}`}</p></td><td className="px-3 py-3">{new Date(request.proposed_settlement_date).toLocaleDateString('en-NG')}</td><td className="px-3 py-3">{request.quoted_amount ? naira(request.quoted_amount) : 'Pending policy review'}</td><td className="px-3 py-3"><span className="rounded-full bg-amber-100 px-2 py-1 text-xs font-semibold text-amber-800">{label(request.status)}</span></td></tr>)}</tbody></table> : <div className="p-8 text-center text-sm text-slate-500">No early-settlement requests are awaiting review.</div>}</div>}
    </Card>
    {selected && <SettlementDetails settlement={selected} onClose={() => setSelected(null)} onDownload={() => void downloadStatement(selected.id, selected.reference)} />}
  </div>;
};

const SettlementDetails: React.FC<{ settlement: SettlementDetail; onClose: () => void; onDownload: () => void }> = ({ settlement, onClose, onDownload }) => <div className="fixed inset-0 z-50 overflow-y-auto bg-slate-950/40 p-4"><div className="mx-auto max-w-5xl rounded-xl bg-white p-5 shadow-2xl dark:bg-slate-900"><div className="flex flex-wrap items-start justify-between gap-3"><div><p className="text-sm font-semibold text-emerald-800">Settlement record</p><h2 className="mt-1 text-2xl font-bold">{settlement.reference}</h2><p className="mt-1 text-sm text-slate-500">{settlement.customer_name} · {settlement.loan_reference}</p></div><div className="flex gap-2"><Button onClick={onDownload}>Download statement</Button><Button variant="secondary" onClick={onClose}>Close</Button></div></div><div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">{[['Original principal', naira(settlement.original_principal)], ['Principal repaid', naira(settlement.principal_repaid)], ['Interest repaid', naira(settlement.interest_repaid)], ['Final balance', naira(settlement.outstanding_balance)], ['Fees and penalties', naira(Number(settlement.fees_repaid) + Number(settlement.penalties_repaid))], ['Total verified repayments', naira(settlement.total_repaid)], ['Settlement type', label(settlement.settlement_type)], ['Settlement date', new Date(settlement.settlement_date).toLocaleDateString('en-NG')]].map(([title, value]) => <div key={title} className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800"><p className="text-xs text-slate-500">{title}</p><p className="mt-1 text-sm font-semibold">{value}</p></div>)}</div><div className="mt-5 grid gap-5 lg:grid-cols-2"><Card className="shadow-none"><h3 className="font-semibold">Settlement validation</h3><div className="mt-3 space-y-2">{settlement.validation.map((check, index) => <div key={`${check.code || 'check'}-${index}`} className="flex items-start gap-2 text-sm"><span className="material-symbols-outlined text-base text-emerald-700">{check.status === 'passed' ? 'check_circle' : 'info'}</span><span>{label(String(check.code || 'Validation check'))}: {String(check.detail || check.status || 'Recorded')}</span></div>)}</div><p className="mt-3 text-xs text-slate-500">Clearance letter status: {label(settlement.clearance_status)}. A clearance letter is only available after an approved document template is configured.</p></Card><Card className="shadow-none"><h3 className="font-semibold">Verified repayment history</h3>{settlement.repayments.length ? <div className="mt-3 divide-y text-sm">{settlement.repayments.map((repayment) => <div key={repayment.id} className="flex justify-between gap-3 py-2"><span>{repayment.reference}<span className="block text-xs text-slate-500">{repayment.payment_date || repayment.received_at.slice(0, 10)}</span></span><strong>{naira(repayment.amount)}</strong></div>)}</div> : <p className="mt-3 text-sm text-slate-500">No repayment records attached.</p>}</Card></div></div></div>;
