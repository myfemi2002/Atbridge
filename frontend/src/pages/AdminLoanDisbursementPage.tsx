import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { ApiError, CustomerLoanApplication, disburseAdminApplication, fetchAdminApplications } from '../lib/api';
import { formatNaira } from '../data/finserveData';

export const AdminLoanDisbursementPage: React.FC = () => {
  const { pushToast, navigate } = useApp();
  const [applications, setApplications] = useState<CustomerLoanApplication[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<number | null>(null);
  const load = () => { setLoading(true); fetchAdminApplications().then(setApplications).catch(() => pushToast('Unable to load the disbursement queue.', 'warning')).finally(() => setLoading(false)); };
  useEffect(load, []);
  const ready = applications.filter((application) => application.status === 'offer_accepted');
  const disburse = async (applicationId: number) => {
    setBusy(applicationId);
    try { await disburseAdminApplication(applicationId, `web-disbursement-${applicationId}-${Date.now()}`); pushToast('Disbursement recorded and the loan is now active.'); load(); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to disburse this loan.', 'warning'); }
    finally { setBusy(null); }
  };
  return <div className="flex flex-col gap-6"><div className="flex flex-wrap items-start justify-between gap-3"><div><h1 className="font-headline text-headline-lg">Loan Disbursement</h1><p className="mt-1 text-sm text-slate-600">Only applications with a valid customer-accepted offer can be disbursed.</p></div><button type="button" onClick={load} className="rounded-lg border px-4 py-2 text-sm">Refresh</button></div><section className="rounded-xl border bg-white p-5 shadow-sm"><div className="grid gap-3 sm:grid-cols-3"><div><p className="text-xs text-slate-500">Ready for disbursement</p><p className="mt-1 text-2xl font-bold">{ready.length}</p></div><div><p className="text-xs text-slate-500">Customer acceptance required</p><p className="mt-1 text-2xl font-bold">{applications.filter((item) => ['approved', 'offer_issued'].includes(item.status)).length}</p></div><div><p className="text-xs text-slate-500">Blocked before acceptance</p><p className="mt-1 text-2xl font-bold">{applications.filter((item) => !['offer_accepted', 'disbursed'].includes(item.status)).length}</p></div></div><div className="mt-6 overflow-x-auto">{loading ? <p className="py-8 text-center text-sm text-slate-500">Loading disbursement queue…</p> : <table className="w-full min-w-[760px] text-left text-sm"><thead className="bg-emerald-50"><tr>{['Application', 'Customer', 'Amount', 'Duration', 'Status', 'Action'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y">{applications.map((application) => <tr key={application.id}><td className="px-3 py-3"><button type="button" onClick={() => navigate('admin', { adminSection: 'loan-application-detail', adminLoanApplicationId: application.id })} className="font-semibold text-emerald-800 hover:underline">{application.reference}</button></td><td className="px-3 py-3">Customer #{application.applicant_id}</td><td className="px-3 py-3">{formatNaira(Number(application.amount), 2)}</td><td className="px-3 py-3">{application.term_days ? `${application.term_days} days` : `${application.term_months} months`}</td><td className="px-3 py-3">{application.status.replace(/_/g, ' ')}</td><td className="px-3 py-3">{application.status === 'offer_accepted' ? <button type="button" disabled={busy === application.id} onClick={() => void disburse(application.id)} className="rounded-lg bg-emerald-800 px-3 py-2 text-xs font-semibold text-white">{busy === application.id ? 'Processing…' : 'Record disbursement'}</button> : <span className="text-xs text-slate-500">Awaiting accepted offer</span>}</td></tr>)}</tbody></table>}</div></section></div>;
};
