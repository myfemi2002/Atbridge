import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { ApiError, CreditAssessment, CreditAssessmentCustomer, LoanProduct, downloadAdminCreditAssessmentReport, fetchAdminCreditAssessmentCustomers, fetchAdminCreditAssessments, fetchAdminLoanProducts, recalculateAdminCreditAssessment, runAdminCreditAssessment } from '../lib/api';

const money = (value: unknown) => {
  if (value === null || value === undefined || value === '') return '—';
  return `₦${Number(value).toLocaleString('en-NG', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
};
const label = (value: string) => value.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
const badge = (value: string) => value === 'low' || value === 'eligible' ? 'bg-emerald-100 text-emerald-800' : value === 'high' || value === 'not_eligible' ? 'bg-red-100 text-red-700' : 'bg-amber-100 text-amber-800';

const Card: React.FC<{ children: React.ReactNode; className?: string }> = ({ children, className = '' }) => <section className={`rounded-xl border bg-white p-5 shadow-sm ${className}`}>{children}</section>;

export const AdminCreditAssessmentPage: React.FC = () => {
  const { pushToast, navigate } = useApp();
  const [items, setItems] = useState<CreditAssessment[]>([]);
  const [stats, setStats] = useState<Record<string, number>>({});
  const [query, setQuery] = useState('');
  const [status, setStatus] = useState('');
  const [risk, setRisk] = useState('');
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [customerId, setCustomerId] = useState('');
  const [running, setRunning] = useState(false);
  const [selected, setSelected] = useState<CreditAssessment | null>(null);
  const [assessCustomerOpen, setAssessCustomerOpen] = useState(false);
  const [customerSearch, setCustomerSearch] = useState('');
  const [customers, setCustomers] = useState<CreditAssessmentCustomer[]>([]);
  const [selectedCustomer, setSelectedCustomer] = useState<CreditAssessmentCustomer | null>(null);
  const [assessmentMode, setAssessmentMode] = useState<'general' | 'loan_specific'>('general');
  const [products, setProducts] = useState<LoanProduct[]>([]);
  const [assessmentProduct, setAssessmentProduct] = useState('');
  const [proposedAmount, setProposedAmount] = useState('');
  const [proposedTerm, setProposedTerm] = useState('');
  const pageSize = 10;

  const load = async () => {
    setLoading(true);
    try {
      const response = await fetchAdminCreditAssessments({ search: query, status, riskLevel: risk, skip: (page - 1) * pageSize, limit: pageSize });
      setItems(response.items);
      setStats(response.stats);
      setTotal(response.total);
    } catch (error) {
      pushToast(error instanceof ApiError ? error.message : 'Unable to load credit assessments.', 'warning');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void load(); }, [page, status, risk]);
  useEffect(() => { const timer = window.setTimeout(() => { setPage(1); void load(); }, 350); return () => window.clearTimeout(timer); }, [query]);

  const run = async () => {
    const id = selectedCustomer?.id ?? Number(customerId);
    if (!Number.isInteger(id) || id < 1) { pushToast('Select a registered customer first.', 'warning'); return; }
    setRunning(true);
    try {
      const assessment = await runAdminCreditAssessment(id, { mode: assessmentMode, productId: assessmentProduct ? Number(assessmentProduct) : undefined, proposedAmount: proposedAmount || undefined, proposedTermMonths: assessmentMode === 'loan_specific' ? Number(proposedTerm) : undefined });
      setSelected(assessment);
      setCustomerId('');
      setSelectedCustomer(null);
      setAssessCustomerOpen(false);
      pushToast('Credit assessment completed and saved.');
      await load();
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to run the assessment.', 'warning'); }
    finally { setRunning(false); }
  };

  useEffect(() => { if (!assessCustomerOpen) return; const timer = window.setTimeout(() => { void fetchAdminCreditAssessmentCustomers(customerSearch).then(setCustomers).catch(() => pushToast('Unable to search customers.', 'warning')); }, 250); return () => window.clearTimeout(timer); }, [assessCustomerOpen, customerSearch]);
  useEffect(() => { if (assessCustomerOpen && products.length === 0) void fetchAdminLoanProducts().then(setProducts).catch(() => pushToast('Unable to load loan products.', 'warning')); }, [assessCustomerOpen]);

  const recalculate = async (assessment: CreditAssessment) => {
    try { const updated = await recalculateAdminCreditAssessment(assessment.id); setSelected(updated); pushToast('Assessment recalculated from current database records.'); await load(); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to recalculate the assessment.', 'warning'); }
  };

  const downloadReport = async (assessment: CreditAssessment) => {
    try {
      const blob = await downloadAdminCreditAssessmentReport(assessment.id);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `${assessment.reference}.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to download the assessment report.', 'warning'); }
  };

  return <div className="flex flex-col gap-6">
    <div className="flex flex-wrap items-start justify-between gap-4"><div><h1 className="font-headline text-headline-lg">Credit Assessment</h1><p className="mt-1 text-sm text-slate-600">Explainable affordability, verification and risk analysis for customer and loan decisions.</p></div><div className="flex flex-wrap gap-2"><button type="button" onClick={() => navigate('admin', { adminSection: 'credit-assessment-settings' })} className="rounded-lg border px-4 py-2 text-sm">Configuration</button><button type="button" onClick={() => { setAssessCustomerOpen(true); setCustomerSearch(''); }} className="rounded-lg border border-emerald-800 px-4 py-2 text-sm font-semibold text-emerald-800">Assess Customer</button><div className="hidden items-center gap-2 sm:flex"><input aria-label="Customer ID" value={customerId} onChange={(event) => setCustomerId(event.target.value)} placeholder="Customer ID" className="w-32 rounded-lg border px-3 py-2 text-sm" inputMode="numeric" /><button type="button" disabled={running} onClick={() => void run()} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">{running ? 'Assessing…' : 'Run ID'}</button></div></div></div>
    <div className="grid grid-cols-2 gap-3 lg:grid-cols-6">{[['Total', stats.total], ['Completed', stats.completed], ['Needs information', stats.insufficient_information], ['Low risk', stats.low_risk], ['Medium risk', stats.medium_risk], ['High risk', stats.high_risk]].map(([name, value]) => <Card key={name as string} className="p-4"><p className="text-xs text-slate-500">{name}</p><p className="mt-2 text-2xl font-bold">{value ?? 0}</p></Card>)}</div>
    <Card><div className="flex flex-wrap gap-2"><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search reference, customer or email" className="min-w-[240px] flex-1 rounded-lg border px-3 py-2.5 text-sm" /><select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }} className="rounded-lg border px-3 py-2.5 text-sm"><option value="">All statuses</option><option value="completed">Completed</option><option value="insufficient_information">Insufficient information</option></select><select value={risk} onChange={(event) => { setRisk(event.target.value); setPage(1); }} className="rounded-lg border px-3 py-2.5 text-sm"><option value="">All risk levels</option><option value="low">Low</option><option value="medium">Medium</option><option value="high">High</option><option value="unassessed">Unassessed</option></select><button type="button" onClick={() => void load()} className="rounded-lg border px-4 py-2.5 text-sm">Refresh</button></div>
      <div className="mt-5 overflow-x-auto">{loading ? <p className="py-12 text-center text-sm text-slate-500">Loading assessments…</p> : items.length === 0 ? <div className="rounded-lg border border-dashed p-12 text-center"><p className="font-semibold">No assessments found</p><p className="mt-1 text-sm text-slate-500">Assessments are created automatically when a customer submits a loan.</p></div> : <table className="w-full min-w-[850px] text-left text-sm"><thead className="bg-emerald-50 text-xs"><tr>{['Reference', 'Customer', 'Category', 'Score', 'Risk', 'Recommendation', 'Created', 'Action'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y">{items.map((item) => <tr key={item.id}><td className="px-3 py-3 font-semibold text-emerald-800">{item.reference}</td><td className="px-3 py-3">{item.result.customer?.name || `Customer #${item.customer_id}`}<p className="text-xs text-slate-500">{item.result.customer?.reference || 'Reference unavailable'}</p></td><td className="px-3 py-3">{label(item.customer_category)}</td><td className="px-3 py-3">{item.score ?? '—'}</td><td className="px-3 py-3"><span className={`rounded-full px-2 py-1 text-xs font-semibold ${badge(item.risk_level)}`}>{label(item.risk_level)}</span></td><td className="px-3 py-3"><span className={`rounded-full px-2 py-1 text-xs font-semibold ${badge(item.recommendation)}`}>{label(item.recommendation)}</span></td><td className="px-3 py-3 text-xs text-slate-500">{new Date(item.created_at).toLocaleString('en-NG')}</td><td className="px-3 py-3"><div className="flex gap-2"><button type="button" onClick={() => setSelected(item)} className="rounded border px-2.5 py-1.5 text-xs">View</button><button type="button" onClick={() => void recalculate(item)} className="rounded border px-2.5 py-1.5 text-xs">Recalculate</button>{item.application_id && <button type="button" onClick={() => navigate('admin', { adminSection: 'loan-application-detail', adminLoanApplicationId: item.application_id })} className="rounded border px-2.5 py-1.5 text-xs">Loan</button>}</div></td></tr>)}</tbody></table>}</div>
      {total > pageSize && <div className="mt-4 flex items-center justify-between border-t pt-4 text-sm"><span>Showing {(page - 1) * pageSize + 1}–{Math.min(page * pageSize, total)} of {total}</span><div className="flex gap-2"><button type="button" disabled={page === 1} onClick={() => setPage((current) => current - 1)} className="rounded border px-3 py-1.5 disabled:opacity-40">Previous</button><button type="button" disabled={page * pageSize >= total} onClick={() => setPage((current) => current + 1)} className="rounded border px-3 py-1.5 disabled:opacity-40">Next</button></div></div>}</Card>
    {assessCustomerOpen && <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4" role="dialog" aria-modal="true"><div className="w-full max-w-2xl rounded-xl bg-white p-6 shadow-2xl"><div className="flex items-start justify-between"><div><h2 className="font-headline text-xl">Assess Customer</h2><p className="mt-1 text-sm text-slate-500">This creates an advisory assessment only. It does not create or approve a loan.</p></div><button type="button" onClick={() => setAssessCustomerOpen(false)} aria-label="Close">×</button></div><input autoFocus value={customerSearch} onChange={(e) => setCustomerSearch(e.target.value)} placeholder="Search customer name, reference, phone or email" className="mt-5 w-full rounded-lg border px-3 py-2.5 text-sm" /><div className="mt-2 max-h-44 overflow-y-auto rounded-lg border">{customers.map((customer) => <button type="button" key={customer.id} onClick={() => setSelectedCustomer(customer)} className={`block w-full border-b p-3 text-left text-sm hover:bg-emerald-50 ${selectedCustomer?.id === customer.id ? 'bg-emerald-50' : ''}`}><strong>{customer.name}</strong><span className="ml-2 text-slate-500">{customer.reference || customer.email}</span><span className="block text-xs text-slate-500">KYC: {customer.kyc_status || 'pending'} · {customer.category || 'Category not set'}</span></button>)}{customers.length === 0 && <p className="p-4 text-sm text-slate-500">Start typing to search registered customers.</p>}</div>{selectedCustomer && <div className="mt-4 grid gap-3 rounded-lg bg-slate-50 p-4"><select value={assessmentMode} onChange={(e) => setAssessmentMode(e.target.value as 'general' | 'loan_specific')} className="rounded border px-3 py-2 text-sm"><option value="general">General assessment</option><option value="loan_specific">Assess proposed loan</option></select>{assessmentMode === 'loan_specific' && <><select required value={assessmentProduct} onChange={(e) => setAssessmentProduct(e.target.value)} className="rounded border px-3 py-2 text-sm"><option value="">Select loan product</option>{products.map((product) => <option key={product.id} value={product.id}>{product.name}</option>)}</select><div className="grid gap-3 sm:grid-cols-2"><input required value={proposedAmount} onChange={(e) => setProposedAmount(e.target.value)} placeholder="Proposed amount" inputMode="decimal" className="rounded border px-3 py-2 text-sm" /><input required value={proposedTerm} onChange={(e) => setProposedTerm(e.target.value)} placeholder="Duration (months)" inputMode="numeric" className="rounded border px-3 py-2 text-sm" /></div></>}<button type="button" disabled={running} onClick={() => void run()} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">{running ? 'Running assessment…' : 'Run assessment'}</button></div>}</div></div>}
    {selected && <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4" role="dialog" aria-modal="true"><div className="max-h-[90vh] w-full max-w-3xl overflow-y-auto rounded-xl bg-white p-6 shadow-2xl"><div className="flex items-start justify-between gap-4"><div><p className="text-xs text-slate-500">{selected.reference}</p><h2 className="mt-1 font-headline text-xl">{selected.result.customer?.name || `Customer #${selected.customer_id}`}</h2></div><div className="flex gap-2"><button type="button" onClick={() => void downloadReport(selected)} className="rounded border px-3 py-1 text-xs">Download PDF</button><button type="button" onClick={() => setSelected(null)} aria-label="Close assessment details" className="rounded border px-3 py-1">×</button></div></div><div className="mt-4 grid gap-3 sm:grid-cols-4"><div className="rounded bg-slate-50 p-3"><p className="text-xs text-slate-500">Score</p><p className="text-xl font-bold">{selected.score ?? '—'}</p></div><div className="rounded bg-slate-50 p-3"><p className="text-xs text-slate-500">Risk</p><p className="font-semibold">{label(selected.risk_level)}</p></div><div className="rounded bg-slate-50 p-3"><p className="text-xs text-slate-500">Recommendation</p><p className="font-semibold">{label(selected.recommendation)}</p></div><div className="rounded bg-slate-50 p-3"><p className="text-xs text-slate-500">Category</p><p className="font-semibold">{label(selected.customer_category)}</p></div></div><h3 className="mt-5 font-semibold">Financial analysis</h3><div className="mt-2 grid gap-3 sm:grid-cols-4">{Object.entries(selected.result.financial_analysis ?? {}).map(([key, value]) => <div key={key} className="rounded border p-3"><p className="text-xs text-slate-500">{label(key)}</p><p className="mt-1 text-sm font-semibold">{key.includes('income') || key.includes('repayment') || key.includes('obligation') ? money(value) : String(value ?? '—')}</p></div>)}</div><h3 className="mt-5 font-semibold">Risks and precautions</h3>{selected.result.risks?.length ? <ul className="mt-2 space-y-2 text-sm">{selected.result.risks.map((riskItem) => <li key={riskItem.code} className="rounded border-l-4 border-amber-500 bg-amber-50 p-3"><strong>{riskItem.label}</strong><p className="mt-1 text-slate-600">{riskItem.precaution}</p></li>)}</ul> : <p className="mt-2 text-sm text-emerald-700">No configured risk flags were raised.</p>}{selected.result.missing_information?.length ? <><h3 className="mt-5 font-semibold">Missing information</h3><ul className="mt-2 list-disc pl-5 text-sm">{selected.result.missing_information.map((item) => <li key={item}>{item}</li>)}</ul></> : null}<p className="mt-5 text-xs text-slate-500">Assessment policy: {String(selected.result.policy?.template_name || 'No published policy configured')} · Version {String(selected.result.policy?.template_version || '—')}</p></div></div>}
  </div>;
};
