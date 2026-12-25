import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import {
  enrolCustomerThrift,
  fetchCustomerThriftAccount,
  fetchCustomerThriftAccounts,
  fetchCustomerThriftPackages,
  submitCustomerThriftContribution,
  ThriftAccount,
  ThriftAccountDetail,
  ThriftPackage,
} from '../lib/api';

type CentreTab = 'available' | 'individual' | 'rotational' | 'contributions' | 'payouts';
type DetailTab = 'overview' | 'schedule' | 'contributions' | 'payouts';
type PaymentMethod = 'cash' | 'transfer' | 'card' | 'direct_debit' | 'wallet';

const naira = (value: string | number | null | undefined) => `₦${Number(value ?? 0).toLocaleString('en-NG', { minimumFractionDigits: 2 })}`;
const dateLabel = (value?: string | null) => value ? new Date(`${value.slice(0, 10)}T00:00:00`).toLocaleDateString('en-NG', { day: 'numeric', month: 'short', year: 'numeric' }) : 'Not set';
const titleCase = (value?: string | null) => (value ?? 'unknown').replace(/[_-]/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
const statusTone = (status?: string | null) => {
  if (['in_progress', 'verified', 'confirmed', 'paid', 'completed'].includes(status ?? '')) return 'bg-emerald-100 text-emerald-800';
  if (['rejected', 'cancelled', 'restricted', 'failed'].includes(status ?? '')) return 'bg-red-100 text-red-800';
  return 'bg-amber-100 text-amber-800';
};

const accountIdFromPath = () => {
  if (typeof window === 'undefined') return null;
  const match = window.location.pathname.match(/^\/(?:dashboard|customer)\/thrift\/accounts\/(\d+)\/?$/);
  return match ? Number(match[1]) : null;
};

const Metric: React.FC<{ label: string; value: string; hint?: string }> = ({ label, value, hint }) => (
  <div className="rounded-xl border border-light-outline bg-light-surface-container-low p-4 dark:border-dark-outline dark:bg-dark-surface-container-low">
    <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{label}</p>
    <p className="mt-2 font-headline text-headline-sm">{value}</p>
    {hint && <p className="mt-1 text-xs text-light-on-surface-variant dark:text-dark-on-surface-variant">{hint}</p>}
  </div>
);

const StatusBadge: React.FC<{ status?: string | null }> = ({ status }) => (
  <span className={`rounded-full px-2.5 py-1 font-label text-label-sm ${statusTone(status)}`}>{titleCase(status)}</span>
);

const EmptyState: React.FC<{ title: string; body: string; action?: React.ReactNode }> = ({ title, body, action }) => (
  <div className="rounded-xl border border-dashed border-light-outline p-8 text-center dark:border-dark-outline">
    <span className="material-symbols-outlined text-3xl text-emerald-700">savings</span>
    <h3 className="mt-3 font-title text-title-lg">{title}</h3>
    <p className="mx-auto mt-2 max-w-lg text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{body}</p>
    {action && <div className="mt-4">{action}</div>}
  </div>
);

export const CustomerThriftPage: React.FC = () => {
  const { pushToast, navigate } = useApp();
  const [packages, setPackages] = useState<ThriftPackage[]>([]);
  const [accounts, setAccounts] = useState<ThriftAccount[]>([]);
  const [details, setDetails] = useState<Record<number, ThriftAccountDetail>>({});
  const [loading, setLoading] = useState(true);
  const [enrolling, setEnrolling] = useState<number | null>(null);
  const [activeTab, setActiveTab] = useState<CentreTab>('individual');
  const [selectedAccountId, setSelectedAccountId] = useState<number | null>(accountIdFromPath());
  const [detailTab, setDetailTab] = useState<DetailTab>('overview');
  const [showContribution, setShowContribution] = useState(false);
  const [payment, setPayment] = useState({ amount: '', payment_date: new Date().toISOString().slice(0, 10), payment_method: 'transfer' as PaymentMethod, transaction_reference: '', supporting_evidence: '', notes: '' });
  const [submitting, setSubmitting] = useState(false);

  const reload = async () => {
    setLoading(true);
    try {
      const [available, enrolled] = await Promise.all([fetchCustomerThriftPackages(), fetchCustomerThriftAccounts()]);
      setPackages(available);
      setAccounts(enrolled);
      const loaded = await Promise.all(enrolled.map(async (account) => {
        try {
          return [account.id, await fetchCustomerThriftAccount(account.id)] as const;
        } catch {
          return null;
        }
      }));
      setDetails(Object.fromEntries(loaded.filter((item): item is readonly [number, ThriftAccountDetail] => item !== null)));
    } catch (error) {
      pushToast(error instanceof Error ? error.message : 'Unable to load your thrift information.', 'warning');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void reload(); }, []);
  useEffect(() => {
    const onPopState = () => setSelectedAccountId(accountIdFromPath());
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);
  useEffect(() => {
    if (!selectedAccountId || loading || details[selectedAccountId]) return;
    let active = true;
    void fetchCustomerThriftAccount(selectedAccountId).then((detail) => {
      if (active) setDetails((current) => ({ ...current, [selectedAccountId]: detail }));
    }).catch((error) => {
      if (active) pushToast(error instanceof Error ? error.message : 'Unable to load this thrift account.', 'warning');
    });
    return () => { active = false; };
  }, [selectedAccountId, loading]);

  const openAccount = (accountId: number) => {
    window.history.pushState({}, '', `/customer/thrift/accounts/${accountId}`);
    setSelectedAccountId(accountId);
    setDetailTab('overview');
    setShowContribution(false);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const closeAccount = () => {
    navigate('dashboard', { customerSection: 'thrift' });
    setSelectedAccountId(null);
    setShowContribution(false);
  };

  const enrol = async (item: ThriftPackage) => {
    setEnrolling(item.id);
    try {
      await enrolCustomerThrift({ package_id: item.id, accept_terms: true });
      pushToast(`${item.name} has been added to your thrift plans.`);
      setActiveTab(item.thrift_type === 'rotational' ? 'rotational' : 'individual');
      await reload();
    } catch (error) {
      pushToast(error instanceof Error ? error.message : 'Unable to enrol in this package.', 'warning');
    } finally {
      setEnrolling(null);
    }
  };

  const selectedDetail = selectedAccountId ? details[selectedAccountId] : undefined;
  const verifiedTotal = accounts.reduce((sum, item) => sum + Number(item.verified_contributions ?? 0), 0);
  const outstandingTotal = accounts.reduce((sum, item) => sum + Number(item.outstanding_due ?? 0), 0);
  const nextDue = accounts.map((item) => item.next_due_date).filter(Boolean).sort()[0];
  const payouts = Object.values(details).flatMap((item) => item.payouts ?? []);
  const contributions = Object.values(details).flatMap((item) => item.contributions ?? []);
  const upcomingPayouts = payouts.filter((item) => !['confirmed', 'paid'].includes(item.status)).length + accounts.filter((item) => item.rotation_position).length;

  const filteredAccounts = useMemo(() => {
    if (activeTab === 'individual') return accounts.filter((item) => item.thrift_type === 'individual');
    if (activeTab === 'rotational') return accounts.filter((item) => item.thrift_type === 'rotational');
    return accounts;
  }, [accounts, activeTab]);

  const downloadStatement = (detail: ThriftAccountDetail) => {
    const lines = [
      `Atbridge Thrift Statement`, `Account: ${detail.account.reference}`, `Package: ${detail.account.package_name ?? detail.account.thrift_type}`,
      `Status: ${titleCase(detail.account.lifecycle_status)}`, `Verified contributions: ${naira(detail.account.verified_contributions)}`,
      '', 'Contributions', ...detail.contributions.map((item) => `${item.reference},${item.payment_date},${item.payment_method},${item.verification_status},${naira(item.amount)}`),
    ];
    const blob = new Blob([lines.join('\n')], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a'); link.href = url; link.download = `${detail.account.reference}-statement.txt`; link.click(); URL.revokeObjectURL(url);
  };

  const startContribution = (detail: ThriftAccountDetail) => {
    setPayment((current) => ({ ...current, amount: current.amount || detail.account.outstanding_due || detail.account.contribution_amount }));
    setShowContribution(true);
  };

  const submitContribution = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selectedDetail) return;
    setSubmitting(true);
    try {
      await submitCustomerThriftContribution({ ...payment, account_id: selectedDetail.account.id, idempotency_key: `customer-${selectedDetail.account.id}-${Date.now()}-${Math.random().toString(36).slice(2)}` });
      pushToast('Your contribution has been submitted successfully and is awaiting verification.', 'success');
      setShowContribution(false);
      setPayment((current) => ({ ...current, transaction_reference: '', supporting_evidence: '', notes: '' }));
      const refreshed = await fetchCustomerThriftAccount(selectedDetail.account.id);
      setDetails((current) => ({ ...current, [selectedDetail.account.id]: refreshed }));
      setAccounts((current) => current.map((item) => item.id === refreshed.account.id ? refreshed.account : item));
    } catch (error) {
      pushToast(error instanceof Error ? error.message : 'Unable to submit the contribution.', 'warning');
    } finally {
      setSubmitting(false);
    }
  };

  if (selectedDetail) {
    const { account, schedule = [], rotation_schedule: rotationSchedule = [], contributions: accountContributions = [], payouts: accountPayouts = [] } = selectedDetail;
    const progress = Math.min(100, Number(account.target_amount) ? (Number(account.verified_contributions) / Number(account.target_amount)) * 100 : 0);
    const currentRotation = rotationSchedule.filter((item) => item.period_start && item.period_start <= new Date().toISOString().slice(0, 10)).at(-1)?.rotation_number ?? 0;
    const groupStatus = account.group_status ?? (account.group_id ? 'group_details_pending' : 'group_unassigned');
    const hasGroupCapacity = typeof account.required_members === 'number' && account.required_members > 0;
    const rotationLabel = rotationSchedule.length ? `${currentRotation} of ${rotationSchedule.length}` : account.group_id ? 'Awaiting allocation' : 'Not applicable';
    return <section className="flex flex-col gap-gutter-lg">
      <button type="button" onClick={closeAccount} className="inline-flex w-fit items-center gap-2 font-label text-label-sm text-emerald-700 hover:underline"><span className="material-symbols-outlined text-base">arrow_back</span>Back to Thrift Management</button>
      <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start"><div><p className="font-label text-label-sm text-emerald-700">THRIFT ACCOUNT DETAILS</p><h1 className="font-headline text-headline-lg">{account.package_name ?? titleCase(account.thrift_type)}</h1><p className="mt-1 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{account.reference} · {titleCase(account.thrift_type)} thrift</p></div><StatusBadge status={account.lifecycle_status} /></div>
      <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-4 dark:border-emerald-900 dark:bg-emerald-950/30"><p className="font-label text-label-sm text-emerald-800 dark:text-emerald-200">WHAT HAPPENS NEXT</p><p className="mt-1 text-sm text-emerald-950 dark:text-emerald-50">{account.next_action}</p></div>
      {account.thrift_type === 'rotational' && <div className="rounded-xl border border-light-outline p-5 dark:border-dark-outline"><div className="flex flex-wrap items-center justify-between gap-3"><div><p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">GROUP MEMBERSHIP</p><p className="mt-1 font-title text-title-lg">{hasGroupCapacity ? `${account.confirmed_members ?? 0} of ${account.required_members} members` : 'Group details are being synchronised'}</p></div><StatusBadge status={groupStatus === 'open_for_enrolment' ? 'awaiting_members' : groupStatus} /></div><div className="mt-4 h-2 overflow-hidden rounded-full bg-light-surface-container-high dark:bg-dark-surface-container-high"><div className="h-full rounded-full bg-emerald-600" style={{ width: `${account.group_progress_percent ?? 0}%` }} /></div><p className="mt-2 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{!account.group_id ? 'This account is awaiting assignment to a rotation group.' : !hasGroupCapacity ? 'The rotation group is linked, but its latest membership details have not reached the customer portal yet. Refresh after the API service is restarted.' : (account.available_members ?? 0) > 0 ? `Waiting for ${account.available_members} more participant${account.available_members === 1 ? '' : 's'}. Your payout position will be automatically assigned once the group is full.` : 'Enrolment is closed for this group. The system will use the persisted allocation and eligibility records for the next stage.'}</p></div>}
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Expected gross payout" value={account.expected_gross_payout ? naira(account.expected_gross_payout) : naira(account.target_amount)} /><Metric label="Monthly contribution" value={naira(account.contribution_amount)} hint={titleCase(account.frequency)} /><Metric label="Verified contributions" value={naira(account.verified_contributions)} /><Metric label="Outstanding due" value={naira(account.outstanding_due)} /></div>
      {account.thrift_type === 'rotational' && <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Your random position" value={account.rotation_position ? `${account.rotation_position} of ${account.required_members}` : 'Awaiting assignment'} /><Metric label="Current rotation" value={rotationLabel} /><Metric label="Expected payout date" value={rotationSchedule.find((item) => item.is_my_payout)?.payout_date ? dateLabel(rotationSchedule.find((item) => item.is_my_payout)?.payout_date) : 'Awaiting allocation'} /><Metric label="Group reference" value={account.group_reference ?? (account.group_id ? 'Group details pending' : 'Not applicable')} /></div>}
      <div className="flex flex-wrap gap-2"><button type="button" disabled={!account.can_make_contribution} onClick={() => startContribution(selectedDetail)} className="fs-btn-primary rounded px-4 py-2 text-sm disabled:cursor-not-allowed disabled:opacity-50">Make Contribution</button><button type="button" onClick={() => downloadStatement(selectedDetail)} className="rounded border border-light-outline px-4 py-2 text-sm dark:border-dark-outline">Download Statement</button></div>
      {showContribution && <form onSubmit={submitContribution} className="rounded-xl border border-light-outline p-5 dark:border-dark-outline"><div className="flex items-center justify-between gap-3"><div><h2 className="font-title text-title-lg">Make Contribution</h2><p className="text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{account.reference} · payment remains pending until verified by authorised personnel.</p></div><button type="button" onClick={() => setShowContribution(false)} aria-label="Close contribution form"><span className="material-symbols-outlined">close</span></button></div><div className="mt-4 grid gap-4 md:grid-cols-2"><label className="text-sm">Amount<input required min="0.01" step="0.01" type="number" value={payment.amount} onChange={(event) => setPayment({ ...payment, amount: event.target.value })} className="mt-1 w-full rounded border border-light-outline bg-transparent px-3 py-2 dark:border-dark-outline" /></label><label className="text-sm">Payment date<input required type="date" value={payment.payment_date} onChange={(event) => setPayment({ ...payment, payment_date: event.target.value })} className="mt-1 w-full rounded border border-light-outline bg-transparent px-3 py-2 dark:border-dark-outline" /></label><label className="text-sm">Payment method<select value={payment.payment_method} onChange={(event) => setPayment({ ...payment, payment_method: event.target.value as PaymentMethod })} className="mt-1 w-full rounded border border-light-outline bg-transparent px-3 py-2 dark:border-dark-outline"><option value="transfer">Bank transfer</option><option value="cash">Cash</option><option value="card">Card</option><option value="direct_debit">Direct debit</option><option value="wallet">Wallet</option></select></label><label className="text-sm">Transaction reference<input value={payment.transaction_reference} onChange={(event) => setPayment({ ...payment, transaction_reference: event.target.value })} placeholder="Enter transaction reference" className="mt-1 w-full rounded border border-light-outline bg-transparent px-3 py-2 dark:border-dark-outline" /></label><label className="text-sm md:col-span-2">Payment evidence reference<input value={payment.supporting_evidence} onChange={(event) => setPayment({ ...payment, supporting_evidence: event.target.value })} placeholder="Receipt number, evidence filename or collection reference" className="mt-1 w-full rounded border border-light-outline bg-transparent px-3 py-2 dark:border-dark-outline" /></label><label className="text-sm md:col-span-2">Remarks<textarea value={payment.notes} onChange={(event) => setPayment({ ...payment, notes: event.target.value })} rows={2} className="mt-1 w-full rounded border border-light-outline bg-transparent px-3 py-2 dark:border-dark-outline" /></label></div><button disabled={submitting} className="fs-btn-primary mt-4 rounded px-4 py-2 text-sm">{submitting ? 'Submitting…' : 'Submit Contribution'}</button></form>}
      <div className="border-b border-light-outline dark:border-dark-outline"><div className="flex gap-5 overflow-x-auto">{(['overview', 'schedule', 'contributions', 'payouts'] as DetailTab[]).map((tab) => <button key={tab} type="button" onClick={() => setDetailTab(tab)} className={`border-b-2 px-1 py-3 font-label text-label-sm ${detailTab === tab ? 'border-emerald-600 text-emerald-700' : 'border-transparent text-light-on-surface-variant dark:text-dark-on-surface-variant'}`}>{titleCase(tab)}</button>)}</div></div>
      {detailTab === 'overview' && <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><Metric label="Contribution target" value={naira(account.target_amount)} /><Metric label="Start date" value={dateLabel(account.start_date)} /><Metric label="Expected maturity" value={dateLabel(account.maturity_date)} /><Metric label="Progress" value={`${progress.toFixed(2)}%`} /><div className="sm:col-span-2 lg:col-span-4"><div className="h-3 overflow-hidden rounded-full bg-light-surface-container-high dark:bg-dark-surface-container-high"><div className="h-full rounded-full bg-emerald-600" style={{ width: `${progress}%` }} /></div><p className="mt-2 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{naira(Math.max(Number(account.target_amount) - Number(account.verified_contributions), 0))} remaining to target.</p></div></div>}
      {detailTab === 'schedule' && <ScheduleTable account={account} schedule={schedule} rotationSchedule={rotationSchedule} />}
      {detailTab === 'contributions' && <ContributionTable contributions={accountContributions} />}
      {detailTab === 'payouts' && <PayoutTable payouts={accountPayouts} />}
    </section>;
  }

  const tabItems: Array<[CentreTab, string]> = [['available', 'Available Packages'], ['individual', 'My Individual Thrift'], ['rotational', 'My Rotational Thrift'], ['contributions', 'Contribution History'], ['payouts', 'My Payouts']];
  return <section className="flex flex-col gap-gutter-lg">
    <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end"><div><p className="font-label text-label-sm text-emerald-700">FINANCIAL SERVICES</p><h1 className="font-headline text-headline-lg">Thrift Management</h1><p className="mt-1 text-light-on-surface-variant dark:text-dark-on-surface-variant">See what stage each thrift plan is in, what is due next and what action is available.</p></div><button type="button" onClick={() => { setActiveTab('available'); document.getElementById('available-packages')?.scrollIntoView({ behavior: 'smooth' }); }} className="fs-btn-primary rounded px-4 py-2 text-sm">Join New Thrift</button></div>
    <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6"><Metric label="Verified contributions" value={naira(verifiedTotal)} /><Metric label="Individual plans" value={String(accounts.filter((item) => item.thrift_type === 'individual').length)} /><Metric label="Rotational plans" value={String(accounts.filter((item) => item.thrift_type === 'rotational').length)} /><Metric label="Next contribution" value={dateLabel(nextDue)} /><Metric label="Outstanding due" value={naira(outstandingTotal)} /><Metric label="Upcoming payouts" value={String(upcomingPayouts)} /></div>
    <div className="border-b border-light-outline dark:border-dark-outline"><div className="flex gap-5 overflow-x-auto">{tabItems.map(([tab, label]) => <button key={tab} type="button" onClick={() => setActiveTab(tab)} className={`border-b-2 px-1 py-3 font-label text-label-sm whitespace-nowrap ${activeTab === tab ? 'border-emerald-600 text-emerald-700' : 'border-transparent text-light-on-surface-variant dark:text-dark-on-surface-variant'}`}>{label}</button>)}</div></div>
    {loading ? <div className="fs-card border p-8 text-center text-light-on-surface-variant">Loading your thrift centre…</div> : activeTab === 'available' ? <div id="available-packages" className="grid gap-3 md:grid-cols-2">{packages.map((item) => <div key={item.id} className="fs-card border p-5"><div className="flex items-start justify-between gap-3"><div><h2 className="font-title text-title-lg">{item.name}</h2><p className="mt-1 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{titleCase(item.thrift_type)} · {naira(item.default_amount)} / {titleCase(item.frequency)}</p><p className="mt-2 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{item.contribution_periods} contribution periods{item.participant_capacity ? ` · ${item.participant_capacity} members` : ''}</p></div><StatusBadge status="published" /></div><button type="button" disabled={enrolling === item.id} onClick={() => void enrol(item)} className="fs-btn-primary mt-4 rounded px-3 py-2 text-sm disabled:opacity-50">{enrolling === item.id ? 'Joining…' : 'Enrol'}</button></div>)}{!packages.length && <EmptyState title="No packages available" body="There are no published thrift packages open for enrolment right now." />}</div> : activeTab === 'contributions' ? <ContributionTable contributions={contributions} emptyText="No contributions have been recorded for your thrift accounts yet." /> : activeTab === 'payouts' ? <PayoutTable payouts={payouts} emptyText="No payout records are available yet." /> : filteredAccounts.length ? <div className="grid gap-4 lg:grid-cols-2">{filteredAccounts.map((account) => <AccountCard key={account.id} account={account} onOpen={() => openAccount(account.id)} onContribute={() => { openAccount(account.id); setShowContribution(true); }} />)}</div> : <EmptyState title={activeTab === 'individual' ? 'No individual thrift plans' : 'No rotational thrift plans'} body="Join an eligible package to start a new thrift plan. Existing plans remain available even if a package later closes enrolment." action={<button type="button" onClick={() => setActiveTab('available')} className="fs-btn-primary rounded px-4 py-2 text-sm">Browse packages</button>} />}
  </section>;
};

const AccountCard: React.FC<{ account: ThriftAccount; onOpen: () => void; onContribute: () => void }> = ({ account, onOpen, onContribute }) => {
  const progress = Number(account.target_amount) ? Math.min(100, (Number(account.verified_contributions) / Number(account.target_amount)) * 100) : 0;
  return <article className="fs-card border p-5"><div className="flex items-start justify-between gap-3"><div><h2 className="font-title text-title-lg">{account.package_name ?? titleCase(account.thrift_type)}</h2><p className="mt-1 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{account.reference} · {titleCase(account.thrift_type)} thrift</p></div><StatusBadge status={account.lifecycle_status ?? account.status} /></div><div className="mt-4 grid grid-cols-2 gap-3 text-sm"><div><span className="text-light-on-surface-variant dark:text-dark-on-surface-variant">Contribution</span><p className="font-semibold">{naira(account.contribution_amount)} / {titleCase(account.frequency)}</p></div><div><span className="text-light-on-surface-variant dark:text-dark-on-surface-variant">Next due</span><p className="font-semibold">{dateLabel(account.next_due_date)}</p></div><div><span className="text-light-on-surface-variant dark:text-dark-on-surface-variant">Verified</span><p className="font-semibold">{naira(account.verified_contributions)}</p></div><div><span className="text-light-on-surface-variant dark:text-dark-on-surface-variant">Outstanding</span><p className="font-semibold">{naira(account.outstanding_due)}</p></div></div>{account.thrift_type === 'rotational' && <div className="mt-4 rounded-lg bg-light-surface-container-low p-3 text-sm dark:bg-dark-surface-container-low"><p className="font-semibold">Group: {account.group_reference ?? 'Not assigned'}</p><p className="mt-1 text-light-on-surface-variant dark:text-dark-on-surface-variant">{account.confirmed_members ?? 0} of {account.required_members ?? 0} members · {account.rotation_position ? `Position ${account.rotation_position} of ${account.required_members}` : 'Position assigned after allocation'}</p></div>}<div className="mt-4"><div className="flex justify-between text-xs"><span>Contribution progress</span><span>{progress.toFixed(0)}%</span></div><div className="mt-1 h-2 overflow-hidden rounded-full bg-light-surface-container-high dark:bg-dark-surface-container-high"><div className="h-full rounded-full bg-emerald-600" style={{ width: `${progress}%` }} /></div></div><div className="mt-4 flex flex-wrap gap-2"><button type="button" onClick={onOpen} className="rounded border border-light-outline px-3 py-2 text-sm dark:border-dark-outline">View Details</button>{account.can_make_contribution && <button type="button" onClick={onContribute} className="fs-btn-primary rounded px-3 py-2 text-sm">Make Contribution</button>}</div></article>;
};

const ScheduleTable: React.FC<{ account: ThriftAccount; schedule: ThriftAccountDetail['schedule']; rotationSchedule: ThriftAccountDetail['rotation_schedule'] }> = ({ account, schedule, rotationSchedule }) => {
  const rows = account.thrift_type === 'rotational' ? rotationSchedule : schedule;
  if (!rows.length) return <EmptyState title="Schedule not available" body="A schedule will appear when the applicable thrift lifecycle stage has been created." />;
  return <div className="overflow-x-auto rounded-xl border border-light-outline dark:border-dark-outline"><table className="w-full min-w-[680px] text-left text-sm"><thead className="bg-light-surface-container-low text-light-on-surface-variant dark:bg-dark-surface-container-low dark:text-dark-on-surface-variant"><tr><th className="px-4 py-3">Period</th><th className="px-4 py-3">Due date</th><th className="px-4 py-3">Amount</th><th className="px-4 py-3">Payout date</th><th className="px-4 py-3">Status</th></tr></thead><tbody>{rows.map((item, index) => <tr key={item.id} className={`border-t border-light-outline dark:border-dark-outline ${item.is_my_payout ? 'bg-emerald-50 dark:bg-emerald-950/30' : ''}`}><td className="px-4 py-3">{item.rotation_number ?? item.period_number ?? index + 1}{item.is_my_payout ? ' · Your payout' : ''}</td><td className="px-4 py-3">{dateLabel(item.due_date ?? item.expected_date)}</td><td className="px-4 py-3">{naira(item.expected_per_member ?? item.expected_amount ?? account.contribution_amount)}</td><td className="px-4 py-3">{dateLabel(item.payout_date)}</td><td className="px-4 py-3"><StatusBadge status={item.payout_status ?? item.status} /></td></tr>)}</tbody></table></div>;
};

const ContributionTable: React.FC<{ contributions: ThriftAccountDetail['contributions']; emptyText?: string }> = ({ contributions, emptyText = 'No verified contributions yet. Recorded and verified payments will appear here.' }) => !contributions.length ? <EmptyState title="No contributions yet" body={emptyText} /> : <div className="overflow-x-auto rounded-xl border border-light-outline dark:border-dark-outline"><table className="w-full min-w-[650px] text-left text-sm"><thead className="bg-light-surface-container-low text-light-on-surface-variant dark:bg-dark-surface-container-low dark:text-dark-on-surface-variant"><tr><th className="px-4 py-3">Reference</th><th className="px-4 py-3">Date</th><th className="px-4 py-3">Method</th><th className="px-4 py-3">Amount</th><th className="px-4 py-3">Status</th></tr></thead><tbody>{contributions.map((item) => <tr key={item.id} className="border-t border-light-outline dark:border-dark-outline"><td className="px-4 py-3">{item.reference}</td><td className="px-4 py-3">{dateLabel(item.payment_date)}</td><td className="px-4 py-3">{titleCase(item.payment_method)}</td><td className="px-4 py-3">{naira(item.amount)}</td><td className="px-4 py-3"><StatusBadge status={item.verification_status} /></td></tr>)}</tbody></table></div>;

const PayoutTable: React.FC<{ payouts: ThriftAccountDetail['payouts']; emptyText?: string }> = ({ payouts, emptyText = 'No payout records are available yet.' }) => !payouts.length ? <EmptyState title="No payouts yet" body={emptyText} /> : <div className="overflow-x-auto rounded-xl border border-light-outline dark:border-dark-outline"><table className="w-full min-w-[650px] text-left text-sm"><thead className="bg-light-surface-container-low text-light-on-surface-variant dark:bg-dark-surface-container-low dark:text-dark-on-surface-variant"><tr><th className="px-4 py-3">Reference</th><th className="px-4 py-3">Gross</th><th className="px-4 py-3">Charges</th><th className="px-4 py-3">Net</th><th className="px-4 py-3">Status</th></tr></thead><tbody>{payouts.map((item) => <tr key={item.id} className="border-t border-light-outline dark:border-dark-outline"><td className="px-4 py-3">{item.reference}</td><td className="px-4 py-3">{naira(item.gross_amount)}</td><td className="px-4 py-3">{naira(item.service_charge)}</td><td className="px-4 py-3">{naira(item.net_amount)}</td><td className="px-4 py-3"><StatusBadge status={item.status} /></td></tr>)}</tbody></table></div>;
