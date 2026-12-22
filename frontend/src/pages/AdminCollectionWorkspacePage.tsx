import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { AdminSection } from '../types';
import { ApiError, AssignedCollectionCustomer, CollectionDashboard, CollectionHistoryRow, createAgentRemittance, downloadRepaymentReceipt, fetchAssignedCollectionCustomers, fetchCollectionDashboard, fetchCollectionHistory, fetchCollectionReceipts, recordAdminRepayment } from '../lib/api';
import { formatNaira } from '../data/finserveData';

type Props = { active: AdminSection };
const money = (value: string | number | null | undefined) => formatNaira(Number(value || 0), 2);
const card = 'rounded-xl border border-light-outline dark:border-dark-outline bg-white dark:bg-slate-950 p-5 shadow-sm';
const button = 'rounded-lg bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50';
const secondary = 'rounded-lg border border-light-outline dark:border-dark-outline px-4 py-2.5 text-sm';

const links: Array<[AdminSection, string, string]> = [
  ['collection-dashboard', 'Dashboard', 'dashboard'],
  ['collection-assigned-customers', 'Assigned Customers', 'group'],
  ['collection-daily', 'Daily Collections', 'today'],
  ['collection-record', 'Record Collection', 'payments'],
  ['collection-history', 'Collection History', 'history'],
  ['collection-receipts', 'Payment Receipts', 'receipt_long'],
  ['collection-my-remittances', 'My Remittances', 'account_balance'],
  ['collection-performance', 'Performance Reports', 'insights'],
];

const OperationsNav: React.FC<{ active: AdminSection }> = ({ active }) => {
  const { navigate } = useApp();
  return <div className="flex flex-wrap gap-2">{links.map(([section, label, icon]) => <button key={section} type="button" onClick={() => navigate('admin', { adminSection: section })} className={`${active === section ? 'bg-emerald-800 text-white' : 'border border-light-outline dark:border-dark-outline'} rounded-lg px-3 py-2 text-xs font-semibold`}><span className="material-symbols-outlined mr-1 align-middle text-[15px]" aria-hidden="true">{icon}</span>{label}</button>)}</div>;
};

const Metric: React.FC<{ label: string; value: string | number; hint?: string }> = ({ label, value, hint }) => <div className={card}><p className="text-xs text-slate-500">{label}</p><p className="mt-2 text-2xl font-bold tabular-nums">{value}</p>{hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}</div>;

export const AdminCollectionWorkspacePage: React.FC<Props> = ({ active }) => {
  const { pushToast } = useApp();
  const [dashboard, setDashboard] = useState<CollectionDashboard | null>(null);
  const [assigned, setAssigned] = useState<AssignedCollectionCustomer[]>([]);
  const [history, setHistory] = useState<CollectionHistoryRow[]>([]);
  const [receipts, setReceipts] = useState<Array<{ id: number; reference: string; receipt_reference?: string | null; amount: string; payment_date: string; status: string; loan_id: number }>>([]);
  const [remittances, setRemittances] = useState<Array<Record<string, string | number>>>([]);
  const [loanId, setLoanId] = useState('');
  const [amount, setAmount] = useState('');
  const [paymentMethod, setPaymentMethod] = useState('agent_collection');
  const [transactionReference, setTransactionReference] = useState('');
  const [narration, setNarration] = useState('');
  const [remittanceAmount, setRemittanceAmount] = useState('');
  const [busy, setBusy] = useState(false);

  const load = async () => {
    try {
      const [metrics, customers, payments, receiptRows] = await Promise.all([fetchCollectionDashboard(), fetchAssignedCollectionCustomers(), fetchCollectionHistory(), fetchCollectionReceipts()]);
      setDashboard(metrics); setAssigned(customers); setHistory(payments); setReceipts(receiptRows);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return;
      pushToast(error instanceof ApiError ? error.message : 'Unable to load collection data.', 'warning');
    }
  };
  useEffect(() => { void load(); }, []);
  useEffect(() => {
    if (active !== 'collection-my-remittances') return;
    fetch('/api/v1/admin/repayments/agent-remittances', { credentials: 'include' }).then((response) => response.ok ? response.json() as Promise<Array<Record<string, string | number>>> : Promise.reject(new Error('Unable to load remittances'))).then(setRemittances).catch(() => setRemittances([]));
  }, [active]);

  const selectedLoan = useMemo(() => assigned.find((item) => String(item.loan_id) === loanId), [assigned, loanId]);
  const submitCollection = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selectedLoan?.loan_id || Number(amount) <= 0) { pushToast('Select an assigned loan and enter a positive amount.', 'warning'); return; }
    setBusy(true);
    try {
      await recordAdminRepayment({ loan_id: selectedLoan.loan_id, amount, payment_method: paymentMethod, payment_date: new Date().toISOString().slice(0, 10), transaction_reference: transactionReference || undefined, narration, idempotency_key: `collection-${selectedLoan.loan_id}-${Date.now()}` });
      pushToast(paymentMethod === 'cash' ? 'Collection recorded and posted.' : 'Collection submitted for verification.');
      setAmount(''); setTransactionReference(''); setNarration(''); await load();
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to record collection.', 'warning'); } finally { setBusy(false); }
  };
  const submitRemittance = async (event: React.FormEvent) => {
    event.preventDefault();
    if (Number(remittanceAmount) <= 0) { pushToast('Enter a positive remittance amount.', 'warning'); return; }
    setBusy(true);
    try { await createAgentRemittance({ amount_remitted: remittanceAmount, remittance_date: new Date().toISOString().slice(0, 10), payment_method: 'bank_transfer' }); pushToast('Remittance submitted for finance review.'); setRemittanceAmount(''); await load(); } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to submit remittance.', 'warning'); } finally { setBusy(false); }
  };
  const download = async (id: number, reference: string) => { try { const blob = await downloadRepaymentReceipt(id); const url = URL.createObjectURL(blob); const anchor = document.createElement('a'); anchor.href = url; anchor.download = `Atbridge-Receipt-${reference}.pdf`; anchor.click(); URL.revokeObjectURL(url); } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to download receipt.', 'warning'); } };

  return <div className="flex flex-col gap-6"><OperationsNav active={active} /><div><h1 className="font-headline text-headline-lg">Collection {active === 'collection-dashboard' ? 'Dashboard' : active.replace('collection-', '').replaceAll('-', ' ')}</h1><p className="mt-1 text-sm text-slate-600 dark:text-slate-300">Collections operate inside the existing Atbridge administration portal and repayment engine.</p></div>
    {(active === 'collection-dashboard' || active === 'collection-performance') && dashboard && <><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><Metric label="Assigned customers" value={dashboard.assigned_customers} /><Metric label="Assigned active loans" value={dashboard.assigned_loans} /><Metric label="Expected today" value={money(dashboard.expected_today)} /><Metric label="Actual today" value={money(dashboard.actual_today)} /></div><div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4"><Metric label="Outstanding today" value={money(dashboard.outstanding_today)} /><Metric label="Pending verification" value={dashboard.pending_verifications} /><Metric label="This week" value={money(dashboard.collections_this_week)} /><Metric label="Unremitted funds" value={money(dashboard.unremitted_funds)} /></div><section className={card}><h2 className="font-title text-title-lg">Performance</h2><p className="mt-2 text-sm text-slate-600 dark:text-slate-300">Collection achievement for the selected operational date: <strong>{Number(dashboard.performance_percent).toFixed(2)}%</strong>.</p><p className="mt-1 text-xs text-slate-500">Verified repayment totals and agent-held collections are calculated separately from remittance events.</p></section></>}
    {(active === 'collection-assigned-customers' || active === 'collection-daily' || active === 'collection-record') && <section className={card}><h2 className="font-title text-title-lg">{active === 'collection-record' ? 'Record collection' : active === 'collection-daily' ? 'Daily collections' : 'Assigned customers'}</h2>{active === 'collection-record' ? <form onSubmit={submitCollection} className="mt-4 grid gap-4 sm:grid-cols-2"><label><span className="mb-1 block text-sm font-semibold">Assigned loan</span><select required value={loanId} onChange={(event) => setLoanId(event.target.value)} className="w-full rounded-lg border fs-input px-3 py-2.5 text-sm"><option value="">Select an assigned loan</option>{assigned.filter((item) => item.loan_id).map((item) => <option key={item.assignment_id} value={item.loan_id}>{item.customer_name} · {item.loan_reference} · due {money(item.amount_due)}</option>)}</select></label><label><span className="mb-1 block text-sm font-semibold">Amount collected (₦)</span><input required min="0.01" step="0.01" type="number" value={amount} onChange={(event) => setAmount(event.target.value)} className="w-full rounded-lg border fs-input px-3 py-2.5 text-sm" /></label><label><span className="mb-1 block text-sm font-semibold">Payment method</span><select value={paymentMethod} onChange={(event) => setPaymentMethod(event.target.value)} className="w-full rounded-lg border fs-input px-3 py-2.5 text-sm"><option value="agent_collection">Agent collection</option><option value="cash">Cash</option><option value="pos">POS</option><option value="bank_transfer">Bank transfer</option><option value="cheque">Cheque</option></select></label><label><span className="mb-1 block text-sm font-semibold">Transaction reference</span><input value={transactionReference} onChange={(event) => setTransactionReference(event.target.value)} className="w-full rounded-lg border fs-input px-3 py-2.5 text-sm" /></label><label className="sm:col-span-2"><span className="mb-1 block text-sm font-semibold">Remarks</span><textarea rows={3} value={narration} onChange={(event) => setNarration(event.target.value)} className="w-full rounded-lg border fs-input px-3 py-2.5 text-sm" /></label><button disabled={busy} className={`${button} sm:col-span-2`}>{busy ? 'Submitting…' : 'Submit collection'}</button></form> : <div className="mt-4 overflow-x-auto"><table className="w-full min-w-[860px] text-left text-sm"><thead className="bg-emerald-50 dark:bg-emerald-950/40"><tr>{['Customer', 'Reference', 'Loan product', 'Outstanding', 'Amount due', 'Next due', 'Status'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y">{assigned.map((item) => <tr key={item.assignment_id}><td className="px-3 py-3"><p className="font-semibold">{item.customer_name}</p><p className="text-xs text-slate-500">{item.customer_reference}</p></td><td className="px-3 py-3">{item.loan_reference || 'Customer assignment'}</td><td className="px-3 py-3">{item.loan_product || '—'}</td><td className="px-3 py-3">{money(item.outstanding_balance)}</td><td className="px-3 py-3">{money(item.amount_due)}</td><td className="px-3 py-3">{item.next_repayment_date || '—'}</td><td className="px-3 py-3 capitalize">{item.collection_status.replaceAll('_', ' ')}</td></tr>)}</tbody></table>{!assigned.length && <p className="py-8 text-center text-sm text-slate-500">No active collection assignments are available.</p>}</div>}</section>}
    {active === 'collection-history' && <section className={card}><h2 className="font-title text-title-lg">Collection history</h2><div className="mt-4 overflow-x-auto"><table className="w-full min-w-[760px] text-left text-sm"><thead className="bg-emerald-50 dark:bg-emerald-950/40"><tr>{['Reference', 'Customer', 'Loan', 'Amount', 'Method', 'Date', 'Status'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y">{history.map((item) => <tr key={item.id}><td className="px-3 py-3 font-mono text-xs">{item.reference}</td><td className="px-3 py-3">{item.customer_name}</td><td className="px-3 py-3">{item.loan_reference || '—'}</td><td className="px-3 py-3">{money(item.amount)}</td><td className="px-3 py-3 capitalize">{item.payment_method.replaceAll('_', ' ')}</td><td className="px-3 py-3">{item.payment_date}</td><td className="px-3 py-3 capitalize">{item.status.replaceAll('_', ' ')}</td></tr>)}</tbody></table>{!history.length && <p className="py-8 text-center text-sm text-slate-500">No collection history is available.</p>}</div></section>}
    {active === 'collection-receipts' && <section className={card}><h2 className="font-title text-title-lg">Payment receipts</h2><div className="mt-4 grid gap-3">{receipts.map((item) => <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 rounded-lg border p-3"><div><p className="font-semibold">{item.receipt_reference || item.reference}</p><p className="text-xs text-slate-500">{item.payment_date} · {money(item.amount)} · {item.status}</p></div><button type="button" className={secondary} onClick={() => void download(item.id, item.reference)}>Download PDF</button></div>)}{!receipts.length && <p className="py-8 text-center text-sm text-slate-500">Confirmed receipts will appear here.</p>}</div></section>}
    {active === 'collection-my-remittances' && <><form onSubmit={submitRemittance} className={card}><h2 className="font-title text-title-lg">Submit remittance</h2><p className="mt-1 text-sm text-slate-500">Only verified agent-held collections can be remitted. Finance must review the submission.</p><div className="mt-4 flex flex-wrap items-end gap-3"><label className="min-w-[220px] flex-1"><span className="mb-1 block text-sm font-semibold">Amount (₦)</span><input required min="0.01" step="0.01" type="number" value={remittanceAmount} onChange={(event) => setRemittanceAmount(event.target.value)} className="w-full rounded-lg border fs-input px-3 py-2.5 text-sm" /></label><button disabled={busy} className={button}>{busy ? 'Submitting…' : 'Submit remittance'}</button></div></form><section className={card}><h2 className="font-title text-title-lg">My remittances</h2><div className="mt-4 overflow-x-auto"><table className="w-full min-w-[680px] text-left text-sm"><thead className="bg-emerald-50 dark:bg-emerald-950/40"><tr>{['Reference', 'Collected', 'Remitted', 'Discrepancy', 'Date', 'Status'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y">{remittances.map((item) => <tr key={String(item.id)}><td className="px-3 py-3">{String(item.reference)}</td><td className="px-3 py-3">{money(String(item.total_collections))}</td><td className="px-3 py-3">{money(String(item.amount_remitted))}</td><td className="px-3 py-3">{money(String(item.discrepancy_amount))}</td><td className="px-3 py-3">{String(item.remittance_date)}</td><td className="px-3 py-3 capitalize">{String(item.status).replaceAll('_', ' ')}</td></tr>)}</tbody></table></div></section></>}
  </div>;
};
