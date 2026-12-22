import React, { useCallback, useEffect, useRef, useState } from 'react';
import { useApp } from '../context/AppContext';
import {
  adminCustomerDocumentUrl,
  adminKycReportExportUrl,
  assignAdminKycReviewer,
  createAdminKycRequirement,
  decideAdminKyc,
  fetchAdminKyc,
  fetchAdminKycReports,
  fetchAdminKycRequirements,
  fetchAdminKycReview,
  fetchAdminKycReviewers,
  requestAdminKycInformation,
  requestAdminKycReverification,
  reviewAdminKycCheck,
  reviewAdminKycDocument,
  updateAdminKycRequirement,
  type KycDashboardResponse,
  type KycSummary,
  type KycRequirement,
  type KycReviewDetail,
} from '../lib/api';

type Mode = 'kyc' | 'kyc-settings' | 'kyc-reports';
type Reviewer = { id: number; name: string; email: string; role: string };
export type AdminKycQueueState = {
  query: string;
  status: string;
  category: string;
  branch: string;
  reviewerId: string;
  dateFrom: string;
  dateTo: string;
  missingDocuments: boolean;
  verificationMethod: string;
  page: number;
};

export const DEFAULT_ADMIN_KYC_QUEUE_STATE: AdminKycQueueState = {
  query: '',
  status: 'all',
  category: 'all',
  branch: '',
  reviewerId: '',
  dateFrom: '',
  dateTo: '',
  missingDocuments: false,
  verificationMethod: 'all',
  page: 1,
};
type RequirementForm = {
  code: string;
  name: string;
  description: string;
  category_code: string;
  requirement_type: string;
  mandatory: boolean;
  accepted_document_types: string[];
  verification_method: string;
  status: string;
  applicable_product_ids: number[];
  evidence_requirements: string[];
  validity_days: number | null;
  reverification_days: number | null;
  effective_from: string | null;
  effective_to: string | null;
};

const statusLabel = (value: string) => value.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
const statusClass = (value: string) => ({
  verified: 'bg-emerald-100 text-emerald-800',
  rejected: 'bg-red-100 text-red-700',
  additional_information: 'bg-blue-100 text-blue-800',
  under_review: 'bg-violet-100 text-violet-800',
  reverification_required: 'bg-orange-100 text-orange-800',
}[value] ?? 'bg-amber-100 text-amber-800');

const Card: React.FC<React.PropsWithChildren<{ className?: string }>> = ({ children, className = '' }) => (
  <section className={`fs-card border p-4 ${className}`}>{children}</section>
);

const emptyRequirement = (): RequirementForm => ({
  code: '',
  name: '',
  description: '',
  category_code: 'all',
  requirement_type: 'information',
  mandatory: true,
  accepted_document_types: [],
  verification_method: 'manual_review',
  status: 'draft',
  applicable_product_ids: [],
  evidence_requirements: [],
  validity_days: null,
  reverification_days: null,
  effective_from: null,
  effective_to: null,
});

const AdminKycReview: React.FC<{ customerId: number }> = ({ customerId }) => {
  const { navigate, pushToast } = useApp();
  const [detail, setDetail] = useState<KycReviewDetail | null>(null);
  const [reviewers, setReviewers] = useState<Reviewer[]>([]);
  const [reviewerId, setReviewerId] = useState('');
  const [reason, setReason] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const [next, staff] = await Promise.all([
        fetchAdminKycReview(customerId),
        fetchAdminKycReviewers().catch(() => []),
      ]);
      setDetail(next);
      setReviewers(staff);
      setReviewerId(next.assigned_reviewer?.id ? String(next.assigned_reviewer.id) : '');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load this KYC review.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { void load(); }, [customerId]);

  const run = async (action: () => Promise<KycReviewDetail>, success: string) => {
    setSaving(true);
    setError('');
    try {
      setDetail(await action());
      window.dispatchEvent(new CustomEvent('atbridge:kyc-queue-refresh'));
      setReason('');
      pushToast(success);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'The KYC action could not be completed.');
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <Card><p className="text-sm text-slate-500">Loading KYC review...</p></Card>;
  if (!detail) return <Card><p className="text-sm text-red-700">{error || 'KYC review not found.'}</p></Card>;

  const required = detail.checks.filter((check) => check.mandatory !== false);
  const completed = required.filter((check) => ['completed', 'not_applicable'].includes(check.status)).length;
  const canApprove = required.length > 0 && completed === required.length;
  const profile = detail.profile;

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <button type="button" onClick={() => navigate('admin', { adminSection: 'kyc' })} className="text-sm text-emerald-800 hover:underline">
            Back to KYC Management
          </button>
          <h1 className="mt-2 font-headline text-headline-md">Review KYC</h1>
          <p className="text-sm text-slate-500">Review submitted information, evidence and the auditable verification decision.</p>
        </div>
        <span className={`rounded-full px-3 py-1 text-xs font-semibold ${statusClass(detail.status)}`}>{statusLabel(detail.status)}</span>
      </div>

      {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="flex h-12 w-12 items-center justify-center rounded-full bg-emerald-100 font-bold text-emerald-800">
              {detail.customer.name.split(' ').map((part) => part[0]).join('').slice(0, 2).toUpperCase()}
            </div>
            <div>
              <h2 className="font-title text-title-lg">{detail.customer.name}</h2>
              <p className="text-sm text-slate-500">{detail.customer.reference || 'Reference not available'} - {detail.customer.email}</p>
              <p className="text-xs text-slate-500">{detail.category || 'Category not set'} - {detail.branch || 'Unassigned branch'}</p>
            </div>
          </div>
          <button type="button" onClick={() => navigate('admin', { adminCustomerId: detail.customer.id })} className="rounded border px-3 py-2 text-xs font-semibold">
            View customer profile
          </button>
        </div>

        <div className="mt-4">
          <div className="mb-1 flex justify-between text-xs"><span>Verification progress</span><strong>{detail.progress.percent}%</strong></div>
          <div className="h-2 rounded-full bg-slate-100"><div className="h-2 rounded-full bg-emerald-700" style={{ width: `${detail.progress.percent}%` }} /></div>
          <p className="mt-1 text-xs text-slate-500">{detail.progress.completed} of {detail.progress.required} required checks completed</p>
        </div>

        <div className="mt-4 grid gap-3 text-sm sm:grid-cols-2 lg:grid-cols-4">
          <div><p className="text-xs text-slate-500">Identity</p><p>{String(profile.identity_type || 'Not supplied')} - {profile.nin_last4 ? `NIN ending ${profile.nin_last4}` : 'NIN not supplied'}</p></div>
          <div><p className="text-xs text-slate-500">BVN</p><p>{profile.bvn_last4 ? `Ending ${profile.bvn_last4}` : 'Not supplied'}</p></div>
          <div><p className="text-xs text-slate-500">Address</p><p>{String(profile.address || 'Not supplied')}</p></div>
          <div><p className="text-xs text-slate-500">Bank</p><p>{String(profile.bank_name || 'Not supplied')} - {profile.bank_account_last4 ? `ending ${profile.bank_account_last4}` : 'Account not supplied'}</p></div>
        </div>
      </Card>

      <div className="grid gap-4 lg:grid-cols-[minmax(0,1.4fr)_minmax(300px,.8fr)]">
        <Card>
          <h2 className="font-title text-title-lg">Verification checklist</h2>
          <div className="mt-3 divide-y">
            {detail.checks.map((check) => (
              <div key={check.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="text-sm font-semibold">{check.label}{check.mandatory !== false ? ' *' : ''}</p>
                  <p className="text-xs text-slate-500">{check.verification_method?.replace(/_/g, ' ')} - {check.evidence_note || 'No review note recorded yet.'}</p>
                </div>
                <select value={check.status} disabled={saving} onChange={(event) => void run(
                  () => reviewAdminKycCheck(customerId, check.id, { status: event.target.value, evidence_note: check.evidence_note || '' }),
                  'KYC check updated',
                )} className="rounded border px-2 py-1 text-xs">
                  <option value="pending">Pending</option>
                  <option value="under_review">Under review</option>
                  <option value="completed">Completed</option>
                  <option value="not_applicable">Not applicable</option>
                  <option value="rejected">Rejected</option>
                </select>
              </div>
            ))}
          </div>
        </Card>

        <Card>
          <h2 className="font-title text-title-lg">Review action</h2>
          <label className="mt-3 block text-xs font-semibold">
            Assigned reviewer
            <select value={reviewerId} disabled={saving} onChange={(event) => setReviewerId(event.target.value)} className="mt-1 w-full rounded border px-3 py-2 text-sm">
              <option value="">Unassigned</option>
              {reviewers.map((reviewer) => <option key={reviewer.id} value={reviewer.id}>{reviewer.name} - {reviewer.role}</option>)}
            </select>
          </label>
          <button type="button" disabled={saving} onClick={() => void run(() => assignAdminKycReviewer(customerId, reviewerId ? Number(reviewerId) : null), 'Reviewer assignment saved')} className="mt-2 rounded border px-3 py-2 text-xs font-semibold">
            Save assignment
          </button>
          <label className="mt-4 block text-xs font-semibold">
            Reason or review note
            <textarea value={reason} onChange={(event) => setReason(event.target.value)} className="mt-1 min-h-24 w-full rounded border px-3 py-2 text-sm" placeholder="Record the reason for a decision or information request..." />
          </label>
          <div className="mt-3 flex flex-wrap gap-2">
            <button type="button" disabled={saving || !reason.trim()} onClick={() => void run(() => requestAdminKycInformation(customerId, reason), 'Information request recorded')} className="rounded border border-blue-700 px-3 py-2 text-xs font-semibold text-blue-800">Request information</button>
            <button type="button" disabled={saving || !reason.trim()} onClick={() => void run(() => requestAdminKycReverification(customerId, reason), 'KYC reverification started')} className="rounded border border-orange-600 px-3 py-2 text-xs font-semibold text-orange-800">Start reverification</button>
            <button type="button" disabled={saving || !canApprove || !reason.trim()} onClick={() => void run(() => decideAdminKyc(customerId, 'verified', reason), 'KYC approved')} className="rounded bg-emerald-800 px-3 py-2 text-xs font-semibold text-white disabled:opacity-40">Approve KYC</button>
            <button type="button" disabled={saving || !reason.trim()} onClick={() => void run(() => decideAdminKyc(customerId, 'rejected', reason), 'KYC rejected')} className="rounded border border-red-600 px-3 py-2 text-xs font-semibold text-red-700">Reject</button>
          </div>
          {!canApprove && <p className="mt-2 text-xs text-amber-700">Complete all required checks before approving.</p>}
        </Card>
      </div>

      <Card>
        <h2 className="font-title text-title-lg">Supporting documents</h2>
        {detail.documents.length ? (
          <div className="mt-3 divide-y">
            {detail.documents.map((document) => (
              <div key={document.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="text-sm font-semibold">{document.original_name}</p>
                  <p className="text-xs text-slate-500">{document.document_type} - Version {document.version || 1} - {statusLabel(document.status)}</p>
                  {document.review_comment && <p className="text-xs text-red-700">{document.review_comment}</p>}
                </div>
                <div className="flex items-center gap-2">
                  <a href={adminCustomerDocumentUrl(document.id)} target="_blank" rel="noreferrer" className="text-xs font-semibold text-emerald-800 hover:underline">Preview</a>
                  <button type="button" disabled={saving} onClick={() => void run(async () => { await reviewAdminKycDocument(document.id, { status: 'reviewed' }); return fetchAdminKycReview(customerId); }, 'Document marked reviewed')} className="rounded border px-2 py-1 text-xs">Mark reviewed</button>
                  <button type="button" disabled={saving} onClick={() => void run(async () => { await reviewAdminKycDocument(document.id, { status: 'rejected', reason: reason || 'Document requires replacement.' }); return fetchAdminKycReview(customerId); }, 'Document rejected')} className="rounded border border-red-600 px-2 py-1 text-xs text-red-700">Reject</button>
                </div>
              </div>
            ))}
          </div>
        ) : <p className="mt-3 text-sm text-slate-500">No supporting documents have been submitted.</p>}
      </Card>

      <Card>
        <h2 className="font-title text-title-lg">Verification history</h2>
        <div className="mt-3 divide-y">
          {detail.history?.map((item) => <div key={item.id} className="py-2 text-sm"><strong>{statusLabel(item.action)}</strong><p className="text-xs text-slate-500">{item.reason || 'No note'} - {new Date(item.created_at).toLocaleString('en-NG')}</p></div>)}
          {!detail.history?.length && <p className="text-sm text-slate-500">No history available.</p>}
        </div>
      </Card>
    </div>
  );
};

const AdminKycSettings: React.FC = () => {
  const { pushToast } = useApp();
  const [requirements, setRequirements] = useState<KycRequirement[]>([]);
  const [form, setForm] = useState<RequirementForm>(emptyRequirement());
  const [editing, setEditing] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    try { setRequirements(await fetchAdminKycRequirements()); } finally { setLoading(false); }
  };
  useEffect(() => { void load(); }, []);

  const save = async () => {
    try {
      const payload = form as Parameters<typeof createAdminKycRequirement>[0];
      const result = editing ? await updateAdminKycRequirement(editing, payload) : await createAdminKycRequirement(payload);
      setRequirements((items) => editing ? items.map((item) => item.id === result.id ? result : item) : [...items, result]);
      setEditing(null);
      setForm(emptyRequirement());
      pushToast(editing ? 'KYC requirement updated.' : 'KYC requirement saved.');
    } catch (err) {
      pushToast(err instanceof Error ? err.message : 'Unable to save requirement.', 'warning');
    }
  };

  return (
    <div className="flex flex-col gap-4">
      <div><h1 className="font-headline text-headline-md">KYC Configuration</h1><p className="text-sm text-slate-500">Create versioned requirements by category. Published policies are snapshotted into each review.</p></div>
      <Card>
        <h2 className="font-title text-title-lg">{editing ? 'Edit requirement' : 'Add requirement'}</h2>
        <div className="mt-3 grid gap-3 md:grid-cols-2">
          <input placeholder="Requirement code" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value })} className="rounded border px-3 py-2 text-sm" />
          <input placeholder="Requirement name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="rounded border px-3 py-2 text-sm" />
          <input placeholder="Customer category (all, market_trader...)" value={form.category_code} onChange={(e) => setForm({ ...form, category_code: e.target.value })} className="rounded border px-3 py-2 text-sm" />
          <select value={form.requirement_type} onChange={(e) => setForm({ ...form, requirement_type: e.target.value })} className="rounded border px-3 py-2 text-sm"><option value="information">Information</option><option value="document">Supporting document</option><option value="verification">Independent verification</option></select>
          <select value={form.verification_method} onChange={(e) => setForm({ ...form, verification_method: e.target.value })} className="rounded border px-3 py-2 text-sm"><option value="manual_review">Manual review</option><option value="manual_verification">Manual verification</option><option value="external_api">External API (configured only)</option></select>
          <select value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })} className="rounded border px-3 py-2 text-sm"><option value="draft">Draft</option><option value="active">Publish active</option><option value="inactive">Inactive</option></select>
          <textarea placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="min-h-20 rounded border px-3 py-2 text-sm md:col-span-2" />
          <label className="inline-flex items-center gap-2 text-sm"><input type="checkbox" checked={form.mandatory} onChange={(e) => setForm({ ...form, mandatory: e.target.checked })} /> Mandatory check</label>
          <input type="number" min="1" placeholder="Validity days" value={form.validity_days ?? ''} onChange={(e) => setForm({ ...form, validity_days: e.target.value ? Number(e.target.value) : null })} className="rounded border px-3 py-2 text-sm" />
          <input placeholder="Accepted document types, comma separated" value={form.accepted_document_types.join(', ')} onChange={(e) => setForm({ ...form, accepted_document_types: e.target.value.split(',').map((item) => item.trim()).filter(Boolean) })} className="rounded border px-3 py-2 text-sm md:col-span-2" />
        </div>
        <div className="mt-3 flex gap-2"><button type="button" onClick={() => void save()} className="rounded bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">{editing ? 'Update requirement' : 'Save requirement'}</button>{editing && <button type="button" onClick={() => { setEditing(null); setForm(emptyRequirement()); }} className="rounded border px-4 py-2 text-sm">Cancel</button>}</div>
      </Card>
      <Card>
        <h2 className="font-title text-title-lg">Configured requirements</h2>
        {loading ? <p className="mt-3 text-sm text-slate-500">Loading requirements...</p> : <div className="mt-3 divide-y">
          {requirements.map((item) => <div key={item.id} className="flex flex-wrap items-center justify-between gap-3 py-3"><div><p className="text-sm font-semibold">{item.name} <span className="text-xs font-normal text-slate-500">v{item.version}</span></p><p className="text-xs text-slate-500">{item.code} - {item.category_code} - {item.verification_method} - {item.mandatory ? 'Mandatory' : 'Optional'}</p></div><div className="flex items-center gap-2"><span className={`rounded-full px-2 py-1 text-xs ${statusClass(item.status)}`}>{statusLabel(item.status)}</span><button type="button" onClick={() => { setEditing(item.id); setForm({ code: item.code, name: item.name, description: item.description, category_code: item.category_code, requirement_type: item.requirement_type, mandatory: item.mandatory, accepted_document_types: item.accepted_document_types, verification_method: item.verification_method, status: item.status, applicable_product_ids: item.applicable_product_ids || [], evidence_requirements: item.evidence_requirements || [], validity_days: item.validity_days || null, reverification_days: item.reverification_days || null, effective_from: item.effective_from || null, effective_to: item.effective_to || null }); }} className="rounded border px-2 py-1 text-xs">Edit / publish</button></div></div>)}
          {!requirements.length && <p className="py-3 text-sm text-slate-500">No configurable requirements have been added.</p>}
        </div>}
      </Card>
    </div>
  );
};

const AdminKycQueue: React.FC<{ initialState?: AdminKycQueueState; onStateChange?: (state: AdminKycQueueState) => void; onSummaryChange?: (summary: KycSummary) => void; globalBranch?: string }> = ({ initialState = DEFAULT_ADMIN_KYC_QUEUE_STATE, onStateChange, onSummaryChange, globalBranch }) => {
  const { navigate, pushToast } = useApp();
  const [data, setData] = useState<KycDashboardResponse | null>(null);
  const [queueState, setQueueState] = useState<AdminKycQueueState>(initialState);
  const [reviewers, setReviewers] = useState<Reviewer[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const requestId = useRef(0);
  const abortController = useRef<AbortController | null>(null);
  const pushToastRef = useRef(pushToast);
  pushToastRef.current = pushToast;
  const pageSize = 10;

  const updateQueueState = (patch: Partial<AdminKycQueueState>) => {
    setQueueState((current) => {
      const next = { ...current, ...patch };
      onStateChange?.(next);
      return next;
    });
  };

  const load = useCallback(async (state: AdminKycQueueState) => {
    const currentRequestId = ++requestId.current;
    abortController.current?.abort();
    const controller = new AbortController();
    abortController.current = controller;
    setLoading(true);
    setError('');
    try {
      const next = await fetchAdminKyc({ q: state.query.trim(), status: state.status, category: state.category, branch: globalBranch || state.branch.trim() || undefined, reviewer_id: state.reviewerId ? Number(state.reviewerId) : null, date_from: state.dateFrom || undefined, date_to: state.dateTo || undefined, missing_documents: state.missingDocuments, verification_method: state.verificationMethod, skip: (state.page - 1) * pageSize, limit: pageSize, signal: controller.signal });
      if (currentRequestId === requestId.current && !controller.signal.aborted) {
        setData(next);
        onSummaryChange?.(next.summary);
      }
    } catch (err) {
      if (controller.signal.aborted || currentRequestId !== requestId.current) return;
      const message = err instanceof Error ? err.message : 'Unable to load KYC queue.';
      setError(message);
      pushToastRef.current(message, 'warning');
    } finally {
      if (currentRequestId === requestId.current) setLoading(false);
    }
  }, [globalBranch, onSummaryChange]);

  useEffect(() => { void fetchAdminKycReviewers().then(setReviewers).catch(() => undefined); }, []);
  useEffect(() => {
    const timer = window.setTimeout(() => { void load(queueState); }, 400);
    return () => {
      window.clearTimeout(timer);
      abortController.current?.abort();
    };
  }, [load, queueState]);
  useEffect(() => () => abortController.current?.abort(), []);

  const summary = data?.summary ?? { total: 0, pending: 0, under_review: 0, verified: 0, additional_information: 0, rejected: 0, reverification_required: 0 };
  const pages = Math.max(1, Math.ceil((data?.total ?? 0) / pageSize));
  const clearFilters = () => updateQueueState(DEFAULT_ADMIN_KYC_QUEUE_STATE);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-start justify-between gap-3"><div><h1 className="font-headline text-headline-md">KYC Management</h1><p className="text-sm text-slate-500">Manage customer identity, supporting documents and verification requests.</p></div><div className="flex gap-2"><button type="button" onClick={() => void load(queueState)} className="rounded border px-3 py-2 text-sm">Refresh</button><button type="button" onClick={() => navigate('admin', { adminSection: 'kyc-settings' })} className="rounded bg-emerald-800 px-3 py-2 text-sm font-semibold text-white">Configuration</button><button type="button" onClick={() => navigate('admin', { adminSection: 'kyc-reports' })} className="rounded border px-3 py-2 text-sm">Reports</button></div></div>
      <div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7">{[['Total', summary.total, 'all'], ['Pending', summary.pending, 'pending'], ['Under review', summary.under_review, 'under_review'], ['Verified', summary.verified, 'verified'], ['Additional info', summary.additional_information, 'additional_information'], ['Rejected', summary.rejected, 'rejected'], ['Reverification', summary.reverification_required, 'reverification_required']].map(([label, value, filter]) => <button type="button" key={String(label)} onClick={() => updateQueueState({ status: String(filter), page: 1 })} className="fs-card border p-3 text-left hover:border-emerald-700"><p className="text-xs text-slate-500">{label}</p><p className="mt-1 text-xl font-bold">{value}</p></button>)}</div>
      <Card>
        <div className="flex flex-wrap gap-2">
          <label className="relative min-w-[240px] flex-1"><span className="sr-only">Search customers</span><span className="material-symbols-outlined pointer-events-none absolute left-3 top-2.5 text-[19px] text-slate-500" aria-hidden="true">search</span><input type="search" value={queueState.query} onChange={(e) => updateQueueState({ query: e.target.value, page: 1 })} placeholder="Search customer name, phone or reference..." className="w-full rounded border px-10 py-2 pr-9 text-sm" />{queueState.query && <button type="button" aria-label="Clear customer search" onClick={() => updateQueueState({ query: '', page: 1 })} className="absolute right-2 top-1.5 rounded p-1 text-slate-500 hover:bg-slate-100">×</button>}</label>
          <select value={queueState.category} onChange={(e) => updateQueueState({ category: e.target.value, page: 1 })} className="rounded border px-3 py-2 text-sm"><option value="all">All categories</option><option value="salaried">Salaried employee</option><option value="private_sector">Private sector</option><option value="market_trader">Market trader</option><option value="self_employed">Self-employed</option><option value="business_owner">Business owner</option><option value="corporate">Corporate customer</option></select>
          <select value={queueState.status} onChange={(e) => updateQueueState({ status: e.target.value, page: 1 })} className="rounded border px-3 py-2 text-sm"><option value="all">All statuses</option><option value="pending">Pending review</option><option value="under_review">Under review</option><option value="additional_information">Additional info</option><option value="verified">Verified</option><option value="rejected">Rejected</option><option value="reverification_required">Reverification required</option></select>
          <input value={queueState.branch} onChange={(e) => updateQueueState({ branch: e.target.value, page: 1 })} placeholder="Branch" className="w-32 rounded border px-3 py-2 text-sm" />
          <select value={queueState.reviewerId} onChange={(e) => updateQueueState({ reviewerId: e.target.value, page: 1 })} className="rounded border px-3 py-2 text-sm"><option value="">All reviewers</option>{reviewers.map((reviewer) => <option key={reviewer.id} value={reviewer.id}>{reviewer.name}</option>)}</select>
          <select value={queueState.verificationMethod} onChange={(e) => updateQueueState({ verificationMethod: e.target.value, page: 1 })} className="rounded border px-3 py-2 text-sm"><option value="all">All methods</option><option value="manual_review">Manual review</option><option value="manual_verification">Manual verification</option><option value="external_api">External API</option></select>
          <label className="inline-flex items-center gap-2 px-2 text-sm"><input type="checkbox" checked={queueState.missingDocuments} onChange={(e) => updateQueueState({ missingDocuments: e.target.checked, page: 1 })} /> Missing documents</label>
          <input type="date" value={queueState.dateFrom} onChange={(e) => updateQueueState({ dateFrom: e.target.value, page: 1 })} className="rounded border px-3 py-2 text-sm" />
          <input type="date" value={queueState.dateTo} onChange={(e) => updateQueueState({ dateTo: e.target.value, page: 1 })} className="rounded border px-3 py-2 text-sm" />
          <button type="button" onClick={clearFilters} className="rounded border px-3 py-2 text-sm">Reset filters</button>
        </div>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full min-w-[950px] text-left text-sm"><thead className="bg-emerald-50"><tr>{['Customer', 'Category', 'Branch', 'Documents', 'Progress', 'Status', 'Submitted', 'Action'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead>
            <tbody className="divide-y">{data?.items.map((row) => <tr key={row.id}><td className="px-3 py-3"><p className="font-semibold">{row.customer.name}</p><p className="text-xs text-slate-500">{row.customer.reference || row.customer.email}</p></td><td className="px-3 py-3">{row.category || 'Not set'}</td><td className="px-3 py-3">{row.branch || 'Unassigned'}</td><td className="px-3 py-3">{row.documents.filter((document) => ['reviewed', 'verified'].includes(document.status)).length}/{row.documents.length || '-'}</td><td className="px-3 py-3">{row.progress.completed}/{row.progress.required} - {row.progress.percent}%</td><td className="px-3 py-3"><span className={`rounded-full px-2 py-1 text-xs ${statusClass(row.status)}`}>{statusLabel(row.status)}</span></td><td className="px-3 py-3">{new Date(row.submitted_at).toLocaleDateString('en-NG')}</td><td className="px-3 py-3"><button type="button" onClick={() => navigate('admin', { adminSection: 'kyc', adminKycCustomerId: row.id })} className="font-semibold text-emerald-800 hover:underline">Review KYC</button></td></tr>)}</tbody>
          </table>
          {loading && <p className="py-6 text-center text-sm text-slate-500">Loading verification records...</p>}
          {error && <div className="flex items-center justify-center gap-3 py-8 text-sm text-red-700"><span>{error}</span><button type="button" onClick={() => void load(queueState)} className="rounded border border-red-700 px-3 py-1 font-semibold">Retry</button></div>}
          {!loading && !error && !data?.items.length && <p className="py-8 text-center text-sm text-slate-500">{queueState.query.trim() ? 'No matching customers found.' : 'No KYC submissions match the selected filters.'}</p>}
        </div>
        <div className="mt-4 flex items-center justify-between text-sm text-slate-500"><span>Showing {data?.items.length ?? 0} of {data?.total ?? 0}{queueState.query.trim() ? ' matching customers' : ''}</span><div className="flex gap-2"><button type="button" disabled={queueState.page <= 1} onClick={() => updateQueueState({ page: queueState.page - 1 })} className="rounded border px-3 py-1 disabled:opacity-40">Previous</button><span className="rounded bg-emerald-800 px-3 py-1 text-white">{queueState.page}/{pages}</span><button type="button" disabled={queueState.page >= pages} onClick={() => updateQueueState({ page: queueState.page + 1 })} className="rounded border px-3 py-1 disabled:opacity-40">Next</button></div></div>
      </Card>
    </div>
  );
};

const AdminKycReports: React.FC = () => {
  const { pushToast } = useApp();
  const [data, setData] = useState<Awaited<ReturnType<typeof fetchAdminKycReports>> | null>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => { void fetchAdminKycReports().then(setData).catch((err) => pushToast(err instanceof Error ? err.message : 'Unable to load KYC reports.', 'warning')).finally(() => setLoading(false)); }, []);
  const summary = data?.summary ?? { total: 0, pending: 0, under_review: 0, verified: 0, additional_information: 0, rejected: 0, reverification_required: 0 };

  return <div className="flex flex-col gap-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><h1 className="font-headline text-headline-md">KYC Reports</h1><p className="text-sm text-slate-500">Live counts from permission-protected KYC reviews. Standard exports exclude full identity numbers.</p></div>{!loading && <a href={adminKycReportExportUrl()} className="rounded bg-emerald-800 px-3 py-2 text-sm font-semibold text-white">Export CSV</a>}</div><div className="grid grid-cols-2 gap-3 md:grid-cols-4 xl:grid-cols-7">{Object.entries(summary).map(([label, value]) => <Card key={label}><p className="text-xs text-slate-500">{statusLabel(label)}</p><p className="mt-1 text-2xl font-bold">{value}</p></Card>)}</div><div className="grid gap-4 lg:grid-cols-2"><Card><h2 className="font-title text-title-lg">By customer category</h2><div className="mt-3 divide-y">{Object.entries(data?.by_category || {}).map(([label, value]) => <div key={label} className="flex justify-between py-2 text-sm"><span>{label}</span><strong>{value}</strong></div>)}{!loading && !Object.keys(data?.by_category || {}).length && <p className="py-3 text-sm text-slate-500">No category data available.</p>}</div></Card><Card><h2 className="font-title text-title-lg">By branch</h2><div className="mt-3 divide-y">{Object.entries(data?.by_branch || {}).map(([label, value]) => <div key={label} className="flex justify-between py-2 text-sm"><span>{label}</span><strong>{value}</strong></div>)}{!loading && !Object.keys(data?.by_branch || {}).length && <p className="py-3 text-sm text-slate-500">No branch data available.</p>}</div></Card></div></div>;
};

export const AdminKycPage: React.FC<{ customerId?: number | null; mode?: Mode; queueState?: AdminKycQueueState; onQueueStateChange?: (state: AdminKycQueueState) => void; onSummaryChange?: (summary: KycSummary) => void; globalBranch?: string }> = ({ customerId, mode = 'kyc', queueState, onQueueStateChange, onSummaryChange, globalBranch }) => {
  if (mode === 'kyc-settings') return <AdminKycSettings />;
  if (mode === 'kyc-reports') return <AdminKycReports />;
  return customerId ? <AdminKycReview customerId={customerId} /> : <AdminKycQueue initialState={queueState} onStateChange={onQueueStateChange} onSummaryChange={onSummaryChange} globalBranch={globalBranch} />;
};
