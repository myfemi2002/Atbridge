import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { ApiLoan, fetchAdminLoans } from '../lib/api';
import { formatNaira } from '../data/finserveData';
import { Pagination } from '../components/Pagination';

export const AdminActiveLoansPage: React.FC = () => {
  const { pushToast } = useApp();
  const [loans, setLoans] = useState<ApiLoan[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const load = () => { setLoading(true); fetchAdminLoans().then(setLoans).catch(() => pushToast('Unable to load active loans.', 'warning')).finally(() => setLoading(false)); };
  useEffect(load, []);
  const pageSize = 10;
  const pageCount = Math.max(1, Math.ceil(loans.length / pageSize));
  const visibleLoans = loans.slice((page - 1) * pageSize, page * pageSize);
  useEffect(() => { if (page > pageCount) setPage(pageCount); }, [page, pageCount]);
  return <div className="flex flex-col gap-6"><div className="flex flex-wrap items-start justify-between gap-3"><div><h1 className="font-headline text-headline-lg">Active Loans</h1><p className="mt-1 text-sm text-slate-600">Database-backed disbursed facilities and current outstanding balances.</p></div><button type="button" onClick={() => { setPage(1); load(); }} className="rounded-lg border px-4 py-2 text-sm">Refresh</button></div><section className="rounded-xl border bg-white p-5 shadow-sm">{loading ? <p className="py-8 text-center text-sm text-slate-500">Loading active loans…</p> : loans.length === 0 ? <p className="py-8 text-center text-sm text-slate-500">No disbursed loans are recorded.</p> : <><div className="overflow-x-auto"><table className="w-full min-w-[760px] text-left text-sm"><thead className="bg-emerald-50"><tr>{['Loan reference', 'Customer', 'Principal', 'Outstanding', 'Term', 'Status', 'Disbursed'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y">{visibleLoans.map((loan) => <tr key={loan.id}><td className="px-3 py-3 font-semibold text-emerald-800">{loan.reference}</td><td className="px-3 py-3">Customer #{loan.customer_id}</td><td className="px-3 py-3">{formatNaira(Number(loan.principal), 2)}</td><td className="px-3 py-3">{formatNaira(Number(loan.principal_outstanding) + Number(loan.interest_outstanding), 2)}</td><td className="px-3 py-3">{loan.term_months} months</td><td className="px-3 py-3">{loan.status}</td><td className="px-3 py-3">{new Date(loan.disbursed_at).toLocaleDateString('en-NG')}</td></tr>)}</tbody></table></div><Pagination page={page} pageCount={pageCount} total={loans.length} pageSize={pageSize} onPageChange={setPage} /></>}</section></div>;
};
