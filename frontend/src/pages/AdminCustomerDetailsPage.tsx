import React, { FormEvent, useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { AdminCustomerDetail, adminCustomerDocumentUrl, ApiError, fetchAdminCustomer, updateAdminCustomer, suspendAdminCustomer, activateAdminCustomer, archiveAdminCustomer, restoreAdminCustomer, createAdminIdentityCaptureSession, captureAdminIdentityDocument, uploadAdminIdentityDocument } from '../lib/api';
import { formatNaira } from '../data/finserveData';
import { Pagination } from '../components/Pagination';
import { IdentityCameraCapture } from '../components/IdentityCameraCapture';

type DetailTab =
  | 'overview'
  | 'personal'
  | 'employment'
  | 'financial'
  | 'kyc'
  | 'documents'
  | 'kin'
  | 'guarantors'
  | 'applications'
  | 'loans'
  | 'transactions'
  | 'onboarding'
  | 'activity';

const TABS: Array<{ id: DetailTab; label: string; icon: string }> = [
  { id: 'overview', label: 'Overview', icon: 'dashboard' },
  { id: 'personal', label: 'Personal', icon: 'person' },
  { id: 'employment', label: 'Employment', icon: 'work' },
  { id: 'financial', label: 'Financial & Bank', icon: 'account_balance' },
  { id: 'kyc', label: 'KYC & Identity', icon: 'verified_user' },
  { id: 'documents', label: 'Documents', icon: 'folder' },
  { id: 'kin', label: 'Next of Kin', icon: 'family_restroom' },
  { id: 'guarantors', label: 'Guarantors', icon: 'groups' },
  { id: 'applications', label: 'Applications', icon: 'description' },
  { id: 'loans', label: 'Loans', icon: 'request_quote' },
  { id: 'transactions', label: 'Transactions', icon: 'swap_horiz' },
  { id: 'onboarding', label: 'Onboarding', icon: 'checklist' },
  { id: 'activity', label: 'Activity & Audit', icon: 'history' },
];

const display = (value: unknown, fallback = 'Not provided') => {
  if (value === null || value === undefined || value === '') return fallback;
  return String(value);
};

const maskLast4 = (value?: string | null) => (value ? `•••• ${value}` : 'Not provided');

const formatDate = (value?: string | null) => (value ? new Date(value).toLocaleString('en-NG', { dateStyle: 'medium', timeStyle: 'short' }) : 'Not available');

const Field: React.FC<{ label: string; value: unknown; sensitive?: boolean }> = ({ label, value, sensitive }) => (
  <div className="rounded border border-light-outline dark:border-dark-outline p-3">
    <dt className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{label}</dt>
    <dd className="mt-1 font-body text-body-md break-words">{sensitive ? maskLast4(value as string | null | undefined) : display(value)}</dd>
  </div>
);

const EmptyState: React.FC<{ text: string }> = ({ text }) => (
  <div className="rounded border border-dashed border-light-outline dark:border-dark-outline p-8 text-center text-light-on-surface-variant dark:text-dark-on-surface-variant">
    <span className="material-symbols-outlined text-3xl opacity-70">inbox</span>
    <p className="mt-2 font-body text-body-md">{text}</p>
  </div>
);

const paginateItems = <T,>(items: T[], page: number, pageSize: number) => ({
  items: items.slice((page - 1) * pageSize, page * pageSize),
  pageCount: Math.max(1, Math.ceil(items.length / pageSize)),
});

const AdminIdentityDocumentPanel: React.FC<{ customerId: number; onUploaded: () => void }> = ({ customerId, onUploaded }) => {
  const { pushToast } = useApp();
  const [documentType, setDocumentType] = useState('government_id');
  const [documentSide, setDocumentSide] = useState<'single' | 'front' | 'back' | 'biodata'>('front');
  const [busy, setBusy] = useState(false);

  const capture = async (file: File) => {
    setBusy(true);
    try {
      const session = await createAdminIdentityCaptureSession(customerId, documentType, documentSide);
      await captureAdminIdentityDocument(customerId, session.session_token, file);
      pushToast('Identity document captured and saved.');
      onUploaded();
    } catch (err) {
      pushToast(err instanceof ApiError ? err.message : 'Unable to capture the identity document.', 'warning');
    } finally { setBusy(false); }
  };

  const upload = async (file: File) => {
    setBusy(true);
    try {
      await uploadAdminIdentityDocument(customerId, file, documentType, documentSide);
      pushToast('Identity document uploaded and saved.');
      onUploaded();
    } catch (err) {
      pushToast(err instanceof ApiError ? err.message : 'Unable to upload the identity document.', 'warning');
    } finally { setBusy(false); }
  };

  return <div className="mb-5 rounded-lg border border-[var(--color-primary)]/30 bg-[var(--color-active-nav-bg)]/30 p-4">
    <div className="flex flex-wrap items-end gap-3">
      <label className="flex min-w-44 flex-1 flex-col gap-1 text-sm font-semibold"><span>Identity document</span><select value={documentType} onChange={(event) => setDocumentType(event.target.value)} className="rounded border fs-input px-3 py-2"><option value="government_id">Government ID</option><option value="passport">Passport</option><option value="drivers_license">Driver’s licence</option><option value="national_id">National ID</option></select></label>
      <label className="flex min-w-32 flex-1 flex-col gap-1 text-sm font-semibold"><span>Document side</span><select value={documentSide} onChange={(event) => setDocumentSide(event.target.value as typeof documentSide)} className="rounded border fs-input px-3 py-2"><option value="single">Single</option><option value="front">Front</option><option value="back">Back</option><option value="biodata">Biodata</option></select></label>
    </div>
    <div className="mt-3 grid gap-3 lg:grid-cols-2">
      <IdentityCameraCapture label="Admin camera capture" disabled={busy} onCapture={capture} />
      <label className="flex min-h-28 cursor-pointer flex-col items-center justify-center rounded border border-dashed p-4 text-center text-sm"><span className="material-symbols-outlined text-2xl">upload_file</span><span className="mt-1 font-semibold">Admin file upload</span><span className="mt-1 text-xs text-slate-500">Use only when your assigned permission allows it.</span><input type="file" accept="image/*,.pdf" disabled={busy} className="sr-only" onChange={(event) => { const file = event.target.files?.[0]; event.currentTarget.value = ''; if (file) void upload(file); }} /></label>
    </div>
  </div>;
};

export const AdminCustomerDetailsPage: React.FC<{ customerId: number; editMode: boolean; onBack: () => void; onEdit: () => void }> = ({ customerId, editMode, onBack, onEdit }) => {
  const { pushToast } = useApp();
  const [detail, setDetail] = useState<AdminCustomerDetail | null>(null);
  const [tab, setTab] = useState<DetailTab>(() => (sessionStorage.getItem(`atbridge-customer-tab-${customerId}`) as DetailTab) || 'overview');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [action, setAction] = useState<'suspend' | 'archive' | 'activate' | 'restore' | null>(null);
  const [reason, setReason] = useState('');
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState<Record<string, string>>({});
  const [detailPage, setDetailPage] = useState(1);

  const load = () => {
    setLoading(true);
    fetchAdminCustomer(customerId)
      .then((data) => {
        setDetail(data);
        const profile = data.user.profile ?? {};
        setForm({
          first_name: data.user.first_name,
          last_name: data.user.last_name,
          email: data.user.email,
          phone: data.user.phone ?? '',
          other_names: profile.other_names ?? '',
          address: profile.address ?? '',
          city: profile.city ?? '',
          state: profile.state ?? '',
          employer: profile.employer ?? '',
          job_designation: profile.job_designation ?? '',
          employment_status: profile.employment_status ?? '',
          bank_name: profile.bank_name ?? '',
          bank_account_holder_name: profile.bank_account_holder_name ?? '',
          bank_account_last4: profile.bank_account_last4 ?? '',
          reason: '',
        });
        setError('');
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : 'Unable to load this customer.'))
      .finally(() => setLoading(false));
  };

  useEffect(load, [customerId]);
  useEffect(() => {
    sessionStorage.setItem(`atbridge-customer-tab-${customerId}`, tab);
    setDetailPage(1);
  }, [customerId, tab]);

  const submitEdit = async (event: FormEvent) => {
    event.preventDefault();
    setSaving(true);
    try {
      await updateAdminCustomer(customerId, form);
      pushToast('Customer information saved successfully.');
      load();
    } catch (err) {
      pushToast(err instanceof ApiError ? err.message : 'Unable to save customer information.', 'warning');
    } finally {
      setSaving(false);
    }
  };

  const submitAction = async () => {
    if (reason.trim().length < 3) return;
    setSaving(true);
    try {
      if (action === 'suspend') await suspendAdminCustomer(customerId, reason);
      if (action === 'activate') await activateAdminCustomer(customerId, reason);
      if (action === 'archive') await archiveAdminCustomer(customerId, reason);
      if (action === 'restore') await restoreAdminCustomer(customerId, reason);
      pushToast(action === 'archive' ? 'Customer archived safely; financial history was preserved.' : 'Customer account status updated.');
      setAction(null);
      setReason('');
      load();
    } catch (err) {
      pushToast(err instanceof ApiError ? err.message : 'Unable to update customer status.', 'warning');
    } finally {
      setSaving(false);
    }
  };

  const profile = detail?.user.profile;
  const isArchived = profile?.onboarding_status === 'archived';
  const totalLoans = detail?.loans.length ?? 0;
  const recentActivity = useMemo(() => detail?.activity.slice(0, 5) ?? [], [detail]);

  if (loading) return <div className="fs-card border p-gutter-lg animate-pulse">Loading customer record…</div>;
  if (error || !detail) return <div className="fs-card border p-gutter-lg"><p className="text-[var(--color-danger)]">{error || 'Customer not found.'}</p><button type="button" onClick={onBack} className="mt-4 px-3 py-2 rounded fs-btn-secondary border">Back to Customers</button></div>;

  const updateField = (field: string, value: string) => setForm((current) => ({ ...current, [field]: value }));
  const summaryCards = [
    ['Active loans', detail.summary.active_loans],
    ['Outstanding balance', formatNaira(Number(detail.summary.outstanding_balance))],
    ['Total repaid', formatNaira(Number(detail.summary.total_repaid))],
    ['Profile completion', `${detail.summary.profile_completion}%`],
  ];
  const detailPageSize = 8;
  const documentsPage = paginateItems(detail.documents, detailPage, detailPageSize);
  const guarantorsPage = paginateItems(detail.guarantors, detailPage, detailPageSize);
  const applicationsPage = paginateItems(detail.applications, detailPage, detailPageSize);
  const loansPage = paginateItems(detail.loans, detailPage, detailPageSize);
  const transactionsPage = paginateItems(detail.transactions, detailPage, detailPageSize);
  const activityPage = paginateItems(detail.activity, detailPage, detailPageSize);

  return (
    <section className="flex flex-col gap-gutter-lg">
      <div className="flex flex-wrap items-center justify-between gap-gutter-md">
        <button type="button" onClick={onBack} className="inline-flex items-center gap-1 font-label text-label-sm text-[var(--color-link)] hover:underline">
          <span className="material-symbols-outlined text-[16px]">arrow_back</span> Back to Customers
        </button>
        <div className="flex flex-wrap items-center gap-2">
          {!editMode && <button type="button" onClick={onEdit} className="inline-flex items-center gap-1.5 px-3 py-2 rounded fs-btn-secondary border font-label text-label-sm"><span className="material-symbols-outlined text-[16px]">edit</span>Edit Customer</button>}
          {isArchived ? (
            <button type="button" onClick={() => setAction('restore')} className="px-3 py-2 rounded fs-btn-primary font-label text-label-sm">Restore Customer</button>
          ) : detail.user.is_active ? (
            <><button type="button" onClick={() => setAction('suspend')} className="px-3 py-2 rounded border font-label text-label-sm text-[var(--color-warning)]">Suspend</button><button type="button" onClick={() => setAction('archive')} className="px-3 py-2 rounded border font-label text-label-sm text-[var(--color-danger)]">Archive</button></>
          ) : <button type="button" onClick={() => setAction('activate')} className="px-3 py-2 rounded fs-btn-primary font-label text-label-sm">Activate</button>}
        </div>
      </div>

      <header className="fs-card border p-gutter-lg flex flex-wrap items-center justify-between gap-gutter-lg">
        <div className="flex items-center gap-gutter-md">
          <div className="w-16 h-16 rounded-full bg-[var(--color-active-nav-bg)] text-[var(--color-primary)] flex items-center justify-center font-headline text-headline-md font-bold">{detail.user.first_name[0]}{detail.user.last_name[0]}</div>
          <div>
            <h1 className="font-headline text-headline-md">{detail.user.first_name} {detail.user.last_name}</h1>
            <p className="font-mono text-mono-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{display(profile?.customer_reference, `CUS-${detail.user.id}`)}</p>
            <p className="mt-1 font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">{detail.user.email} · {display(detail.user.phone)}</p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2 font-label text-label-sm">
          <span className={`px-2.5 py-1 rounded-full ${detail.user.is_active ? 'bg-emerald-500/15 text-[var(--color-success)]' : 'bg-amber-500/15 text-[var(--color-warning)]'}`}>{isArchived ? 'Archived' : detail.user.is_active ? 'Active' : 'Suspended'}</span>
          <span className="px-2.5 py-1 rounded-full bg-blue-500/10 text-[var(--color-info)]">KYC: {display(detail.summary.kyc_status)}</span>
        </div>
      </header>

      <section className="grid grid-cols-2 lg:grid-cols-4 gap-gutter-md">
        {summaryCards.map(([label, value]) => <article key={label} className="fs-card border p-gutter-md"><p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{label}</p><p className="mt-2 font-headline text-title-lg tabular-nums">{value}</p></article>)}
      </section>

      {editMode ? (
        <form onSubmit={submitEdit} className="fs-card border p-gutter-lg flex flex-col gap-gutter-lg">
          <div><h2 className="font-headline text-title-lg">Edit customer information</h2><p className="mt-1 text-light-on-surface-variant dark:text-dark-on-surface-variant text-body-md">Protected references, balances, passwords, loan decisions and transaction history cannot be changed here.</p></div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">
            {['first_name', 'last_name', 'email', 'phone', 'other_names', 'address', 'city', 'state', 'employer', 'job_designation', 'employment_status', 'bank_name', 'bank_account_holder_name', 'bank_account_last4'].map((field) => <label key={field} className="font-label text-label-sm"><span className="block mb-1 capitalize">{field.replaceAll('_', ' ')}</span><input value={form[field] ?? ''} onChange={(event) => updateField(field, event.target.value)} className="w-full rounded border fs-input px-3 py-2" maxLength={field === 'bank_account_last4' ? 4 : undefined} /></label>)}
          </div>
          <label className="font-label text-label-sm"><span className="block mb-1">Reason for administrative change</span><textarea required minLength={3} value={form.reason ?? ''} onChange={(event) => updateField('reason', event.target.value)} className="w-full rounded border fs-input px-3 py-2" rows={3} /></label>
          <div className="flex justify-end gap-2"><button type="button" onClick={onBack} className="px-4 py-2 rounded fs-btn-secondary border">Cancel</button><button disabled={saving} type="submit" className="px-4 py-2 rounded fs-btn-primary">{saving ? 'Saving…' : 'Save Changes'}</button></div>
        </form>
      ) : (
        <>
          <div className="overflow-x-auto border-b border-light-outline dark:border-dark-outline"><div className="flex min-w-max gap-1" role="tablist" aria-label="Customer details tabs">{TABS.map((item) => <button key={item.id} type="button" role="tab" aria-selected={tab === item.id} onClick={() => setTab(item.id)} className={`inline-flex items-center gap-1.5 px-3 py-2.5 font-label text-label-sm border-b-2 ${tab === item.id ? 'border-[var(--color-primary)] text-[var(--color-primary)]' : 'border-transparent text-light-on-surface-variant dark:text-dark-on-surface-variant'}`}><span className="material-symbols-outlined text-[16px]">{item.icon}</span>{item.label}</button>)}</div></div>
          <div className="fs-card border p-gutter-lg">
            {tab === 'overview' && <div className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg"><dl className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md"><Field label="Customer reference" value={profile?.customer_reference ?? `CUS-${detail.user.id}`} /><Field label="Registration date" value={formatDate(detail.user.created_at)} /><Field label="Onboarding status" value={detail.onboarding.status} /><Field label="Profile completion" value={`${detail.onboarding.completion_percent}%`} /><Field label="Email" value={detail.user.email} /><Field label="Phone" value={detail.user.phone} /></dl><div><h2 className="font-headline text-title-lg">Recent activity</h2>{recentActivity.length ? <div className="mt-3 space-y-3">{recentActivity.map((item) => <div key={item.id} className="border-l-2 border-[var(--color-primary)] pl-3"><p className="font-body text-body-md">{item.action}</p><p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{formatDate(item.created_at)}</p></div>)}</div> : <p className="mt-3 text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">No recorded activity yet.</p>}</div></div>}
            {tab === 'personal' && <dl className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md"><Field label="First name" value={detail.user.first_name} /><Field label="Last name" value={detail.user.last_name} /><Field label="Other names" value={profile?.other_names} /><Field label="Date of birth" value={profile?.date_of_birth} /><Field label="Gender" value={profile?.gender} /><Field label="Marital status" value={profile?.marital_status} /><Field label="Nationality" value={profile?.nationality} /><Field label="Residential address" value={profile?.address} /><Field label="State" value={profile?.state} /><Field label="LGA" value={profile?.local_government} /><Field label="City/town" value={profile?.city} /></dl>}
            {tab === 'employment' && <dl className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md"><Field label="Employment category" value={profile?.employment_category} /><Field label="Employer" value={profile?.employer} /><Field label="Designation" value={profile?.job_designation} /><Field label="Department" value={profile?.department} /><Field label="Staff ID" value={profile?.staff_id} /><Field label="Employment date" value={profile?.employment_date} /><Field label="Employment status" value={profile?.employment_status} /><Field label="Employer address" value={profile?.business_address ?? profile?.state_of_employment} /></dl>}
            {tab === 'financial' && <dl className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md"><Field label="Gross monthly income" value={profile?.gross_monthly_salary ? formatNaira(Number(profile.gross_monthly_salary)) : null} /><Field label="Net monthly income" value={profile?.net_monthly_salary ? formatNaira(Number(profile.net_monthly_salary)) : null} /><Field label="Other income" value={profile?.other_income ? formatNaira(Number(profile.other_income)) : null} /><Field label="Existing loan deductions" value={profile?.existing_loan_deductions ? formatNaira(Number(profile.existing_loan_deductions)) : null} /><Field label="Bank name" value={profile?.bank_name} /><Field label="Account number" value={profile?.bank_account_last4} sensitive /><Field label="Account holder" value={profile?.bank_account_holder_name} /><Field label="Verification" value="Not verified by an external provider" /></dl>}
            {tab === 'kyc' && <dl className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md"><Field label="KYC status" value={profile?.kyc_status} /><Field label="NIN" value={profile?.nin_last4} sensitive /><Field label="BVN" value="Stored securely; full value is not displayed" /><Field label="Identification type" value={profile?.identity_type} /><Field label="Identity expiry" value={profile?.identity_expiry_date} /><Field label="Verification history" value="See Activity & Audit" /></dl>}
            {tab === 'documents' && <><AdminIdentityDocumentPanel customerId={customerId} onUploaded={load} />{detail.documents.length ? <><div className="overflow-x-auto"><table className="w-full text-left"><thead className="fs-table-header"><tr><th className="p-3">Document</th><th className="p-3">Type / side</th><th className="p-3">Source</th><th className="p-3">Uploaded</th><th className="p-3">Status</th><th className="p-3">Action</th></tr></thead><tbody className="divide-y divide-light-outline dark:divide-dark-outline">{documentsPage.items.map((document) => <tr key={document.id}><td className="p-3">{document.original_name}</td><td className="p-3">{document.document_type} / {document.document_side || 'single'}</td><td className="p-3">{document.submission_source || 'LEGACY_UNKNOWN'}</td><td className="p-3">{formatDate(document.created_at)}</td><td className="p-3">{document.status}</td><td className="p-3"><a href={adminCustomerDocumentUrl(document.id)} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-[var(--color-link)] hover:underline"><span className="material-symbols-outlined text-[16px]">open_in_new</span>Preview / Download</a></td></tr>)}</tbody></table></div><Pagination page={detailPage} pageCount={documentsPage.pageCount} total={detail.documents.length} pageSize={detailPageSize} onPageChange={setDetailPage} /></> : <EmptyState text="No supporting documents have been uploaded." />}</>}
            {tab === 'kin' && (detail.next_of_kin ? <dl className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">{Object.entries(detail.next_of_kin).map(([key, value]) => <Field key={key} label={key.replaceAll('_', ' ')} value={value} />)}</dl> : <EmptyState text="No next-of-kin record is available." />)}
            {tab === 'guarantors' && (detail.guarantors.length ? <><div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">{guarantorsPage.items.map((item, index) => <div key={String(item.id ?? index)} className="rounded border p-4"><h3 className="font-title text-title-md">{display(item.full_name)}</h3><p className="mt-1 text-body-md">{display(item.relationship)} · {display(item.phone)}</p><p className="mt-2 text-body-md">Verification: {display(item.verification_status)}</p></div>)}</div><Pagination page={detailPage} pageCount={guarantorsPage.pageCount} total={detail.guarantors.length} pageSize={detailPageSize} onPageChange={setDetailPage} /></> : <EmptyState text="No guarantor records are available." />)}
            {tab === 'applications' && (detail.applications.length ? <><div className="overflow-x-auto"><table className="w-full text-left"><thead className="fs-table-header"><tr><th className="p-3">Reference</th><th className="p-3">Amount</th><th className="p-3">Term</th><th className="p-3">Status</th><th className="p-3">Date</th></tr></thead><tbody className="divide-y divide-light-outline dark:divide-dark-outline">{applicationsPage.items.map((item) => <tr key={item.id}><td className="p-3 font-mono text-mono-sm">{item.reference}</td><td className="p-3">{formatNaira(Number(item.amount))}</td><td className="p-3">{item.term_months} months</td><td className="p-3">{item.status}</td><td className="p-3">{formatDate(item.created_at)}</td></tr>)}</tbody></table></div><Pagination page={detailPage} pageCount={applicationsPage.pageCount} total={detail.applications.length} pageSize={detailPageSize} onPageChange={setDetailPage} /></> : <EmptyState text="No loan applications are recorded." />)}
            {tab === 'loans' && (detail.loans.length ? <><div className="overflow-x-auto"><table className="w-full text-left"><thead className="fs-table-header"><tr><th className="p-3">Loan</th><th className="p-3">Principal</th><th className="p-3">Outstanding</th><th className="p-3">Term</th><th className="p-3">Status</th></tr></thead><tbody className="divide-y divide-light-outline dark:divide-dark-outline">{loansPage.items.map((item) => <tr key={item.id}><td className="p-3 font-mono text-mono-sm">{item.reference}</td><td className="p-3">{formatNaira(Number(item.principal))}</td><td className="p-3">{formatNaira(Number(item.principal_outstanding) + Number(item.interest_outstanding))}</td><td className="p-3">{item.term_months} months</td><td className="p-3">{item.status}</td></tr>)}</tbody></table></div><Pagination page={detailPage} pageCount={loansPage.pageCount} total={detail.loans.length} pageSize={detailPageSize} onPageChange={setDetailPage} /></> : <EmptyState text="No active or previous loans are recorded." />)}
            {tab === 'transactions' && (detail.transactions.length ? <><div className="overflow-x-auto"><table className="w-full text-left"><thead className="fs-table-header"><tr><th className="p-3">Reference</th><th className="p-3">Type</th><th className="p-3">Loan</th><th className="p-3">Amount</th><th className="p-3">Date</th></tr></thead><tbody className="divide-y divide-light-outline dark:divide-dark-outline">{transactionsPage.items.map((item) => <tr key={item.reference}><td className="p-3 font-mono text-mono-sm">{item.reference}</td><td className="p-3">{item.type}</td><td className="p-3">{display(item.loan_reference)}</td><td className="p-3">{formatNaira(Number(item.amount))}</td><td className="p-3">{formatDate(item.date)}</td></tr>)}</tbody></table></div><Pagination page={detailPage} pageCount={transactionsPage.pageCount} total={detail.transactions.length} pageSize={detailPageSize} onPageChange={setDetailPage} /></> : <EmptyState text="No loan disbursement or repayment transactions are recorded." />)}
            {tab === 'onboarding' && <dl className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md"><Field label="Current step" value={`${detail.onboarding.current_step} of 7`} /><Field label="Completion" value={`${detail.onboarding.completion_percent}%`} /><Field label="Status" value={detail.onboarding.status} /><Field label="Submitted at" value={formatDate(detail.onboarding.submitted_at)} /><Field label="Submission reference" value={detail.submission?.reference} /><Field label="Correction note" value={detail.onboarding.correction_note} /></dl>}
            {tab === 'activity' && (detail.activity.length ? <><div className="space-y-3">{activityPage.items.map((item) => <article key={item.id} className="rounded border p-3"><div className="flex flex-wrap justify-between gap-2"><strong className="font-title text-title-md">{item.action}</strong><span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{formatDate(item.created_at)}</span></div><p className="mt-1 text-body-md">{item.details || 'No additional details recorded.'}</p><p className="mt-1 font-label text-label-sm">Outcome: {item.outcome}</p></article>)}</div><Pagination page={detailPage} pageCount={activityPage.pageCount} total={detail.activity.length} pageSize={detailPageSize} onPageChange={setDetailPage} /></> : <EmptyState text="No audit activity is recorded for this customer." />)}
          </div>
        </>
      )}

      {action && <div className="fixed inset-0 z-[70] bg-slate-950/45 flex items-center justify-center p-4"><div role="dialog" aria-modal="true" className="fs-modal border rounded-lg shadow-xl w-full max-w-md p-gutter-lg"><h2 className="font-headline text-title-lg">{action === 'archive' ? 'Archive customer' : `${action[0].toUpperCase()}${action.slice(1)} customer`}</h2><p className="mt-2 text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">{action === 'archive' ? detail.deletion_eligibility.reason : 'This action will be recorded in the audit history and protected financial records will remain unchanged.'}</p><label className="block mt-4 font-label text-label-sm"><span className="block mb-1">Reason</span><textarea autoFocus value={reason} onChange={(event) => setReason(event.target.value)} className="w-full rounded border fs-input px-3 py-2" rows={3} minLength={3} /></label><div className="mt-4 flex justify-end gap-2"><button type="button" onClick={() => setAction(null)} className="px-3 py-2 rounded fs-btn-secondary border">Cancel</button><button disabled={saving || reason.trim().length < 3} type="button" onClick={submitAction} className="px-3 py-2 rounded fs-btn-primary">{saving ? 'Saving…' : 'Confirm'}</button></div></div></div>}
    </section>
  );
};
