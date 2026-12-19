import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { formatNaira } from '../data/finserveData';
import {
  ApiError,
  AdminCustomerDetail,
  approveAdminApplication,
  CustomerLoanApplication,
  fetchAdminApplication,
  fetchAdminApplicationHistory,
  fetchAdminApplicationOfferLetterTemplates,
  fetchAdminApplicationCreditAssessment,
  fetchAdminCustomer,
  fetchAdminLoanProduct,
  fetchCurrentUser,
  LoanProduct,
  proposeAdminApplicationInterestAdjustment,
  rejectAdminApplication,
  requestAdminApplicationCorrection,
  submitAdminApplicationForApproval,
  adminCustomerDocumentUrl,
  CreditAssessment,
} from '../lib/api';

const Card: React.FC<{ children: React.ReactNode; className?: string }> = ({ children, className = '' }) => <section className={`rounded-xl border bg-white p-5 shadow-sm ${className}`}>{children}</section>;
const statusLabel = (value: string) => value.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
const money = (value: string | number | null | undefined) => formatNaira(Number(value ?? 0), 2);
const display = (value: unknown, fallback = 'Not provided') => value === null || value === undefined || value === '' ? fallback : String(value);
const dateText = (value?: string | null) => value ? new Date(value).toLocaleString('en-NG', { dateStyle: 'medium', timeStyle: 'short' }) : 'Not available';
const ApplicantField: React.FC<{ label: string; value: unknown; sensitive?: boolean }> = ({ label, value, sensitive = false }) => <div className="rounded-lg bg-slate-50 p-3"><p className="text-xs text-slate-500">{label}</p><p className="mt-1 break-words text-sm font-semibold">{sensitive && value ? `•••• ${value}` : display(value)}</p></div>;

const ApplicantInformation: React.FC<{ application: CustomerLoanApplication; detail: AdminCustomerDetail; tab: string; onTab: (tab: 'overview' | 'personal' | 'employment' | 'financial' | 'kyc' | 'documents' | 'kin' | 'loans') => void; onProfile: () => void }> = ({ application, detail, tab, onTab, onProfile }) => {
  const profile = detail.user.profile;
  const initials = `${detail.user.first_name[0] ?? ''}${detail.user.last_name[0] ?? ''}`.toUpperCase();
  const tabs = [['overview', 'Overview'], ['personal', 'Personal'], ['employment', 'Employment'], ['financial', 'Financial & Bank'], ['kyc', 'KYC & Verification'], ['documents', 'Documents'], ['kin', 'Kin & Guarantors'], ['loans', 'Loan History']] as const;
  return <Card className="p-5"><div className="flex flex-wrap items-center justify-between gap-3"><div className="flex items-center gap-3"><div className="flex h-14 w-14 items-center justify-center rounded-full bg-emerald-100 text-lg font-bold text-emerald-800">{initials}</div><div><h2 className="font-title text-title-lg">{detail.user.first_name} {detail.user.last_name}</h2><p className="text-sm text-slate-500">{display(profile?.customer_reference, `CUS-${detail.user.id}`)} · {detail.user.email}</p><p className="text-xs text-slate-500">{detail.user.phone || 'Phone not provided'} · Registered {dateText(detail.user.created_at)}</p></div></div><button type="button" onClick={onProfile} className="rounded-lg border border-emerald-700 px-3 py-2 text-xs font-semibold text-emerald-800">View Full Customer Profile</button></div><div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><ApplicantField label="Account status" value={detail.user.is_active ? 'Active' : 'Suspended'} /><ApplicantField label="KYC status" value={detail.summary.kyc_status || profile?.kyc_status} /><ApplicantField label="Onboarding completion" value={`${detail.onboarding.completion_percent}%`} /><ApplicantField label="Loan purpose" value={application.purpose} /></div><div className="mt-4 overflow-x-auto border-b"><div className="flex min-w-max gap-1" role="tablist" aria-label="Applicant information tabs">{tabs.map(([id, label]) => <button key={id} type="button" role="tab" aria-selected={tab === id} onClick={() => onTab(id)} className={`border-b-2 px-3 py-2 text-xs font-semibold ${tab === id ? 'border-emerald-700 text-emerald-800' : 'border-transparent text-slate-500'}`}>{label}</button>)}</div></div><div className="mt-4">{tab === 'overview' && <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3"><ApplicantField label="Customer reference" value={profile?.customer_reference || `CUS-${detail.user.id}`} /><ApplicantField label="Email address" value={detail.user.email} /><ApplicantField label="Phone number" value={detail.user.phone} /><ApplicantField label="Registration status" value={detail.onboarding.status} /><ApplicantField label="KYC status" value={profile?.kyc_status} /><ApplicantField label="Registration date" value={dateText(detail.user.created_at)} /></div>}{tab === 'personal' && <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3"><ApplicantField label="First name" value={detail.user.first_name} /><ApplicantField label="Last name" value={detail.user.last_name} /><ApplicantField label="Other names" value={profile?.other_names} /><ApplicantField label="Date of birth" value={profile?.date_of_birth} /><ApplicantField label="Gender" value={profile?.gender} /><ApplicantField label="Marital status" value={profile?.marital_status} /><ApplicantField label="Nationality" value={profile?.nationality} /><ApplicantField label="Residential address" value={profile?.address} /><ApplicantField label="State / LGA" value={[profile?.state, profile?.local_government].filter(Boolean).join(' / ')} /></div>}{tab === 'employment' && <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3"><ApplicantField label="Employment category" value={profile?.employment_category} /><ApplicantField label="Employer" value={profile?.employer || profile?.business_name} /><ApplicantField label="Employer address" value={profile?.business_address || profile?.state_of_employment} /><ApplicantField label="Job designation" value={profile?.job_designation} /><ApplicantField label="Staff ID" value={profile?.staff_id} /><ApplicantField label="Employment date" value={profile?.employment_date} /><ApplicantField label="Employment status" value={profile?.employment_status} /></div>}{tab === 'financial' && <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3"><ApplicantField label="Gross monthly income" value={profile?.gross_monthly_salary ? money(profile.gross_monthly_salary) : null} /><ApplicantField label="Net monthly income" value={profile?.net_monthly_salary ? money(profile.net_monthly_salary) : null} /><ApplicantField label="Other income" value={profile?.other_income ? money(profile.other_income) : null} /><ApplicantField label="Existing loan deductions" value={profile?.existing_loan_deductions ? money(profile.existing_loan_deductions) : null} /><ApplicantField label="Financial commitments" value={profile?.financial_commitments ? money(profile.financial_commitments) : null} /><ApplicantField label="Bank name" value={profile?.bank_name} /><ApplicantField label="Account holder" value={profile?.bank_account_holder_name} /><ApplicantField label="Account number" value={profile?.bank_account_last4} sensitive /><ApplicantField label="Verification" value="Not verified by an external provider" /></div>}{tab === 'kyc' && <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3"><ApplicantField label="Overall KYC status" value={profile?.kyc_status} /><ApplicantField label="NIN" value={profile?.nin_last4} sensitive /><ApplicantField label="BVN" value="Stored securely; full value is not displayed" /><ApplicantField label="Identity type" value={profile?.identity_type} /><ApplicantField label="Identity expiry" value={profile?.identity_expiry_date} /><ApplicantField label="Employment verification" value="Not verified by an external provider" /></div>}{tab === 'documents' && (detail.documents.length ? <div className="grid gap-2 sm:grid-cols-2">{detail.documents.map((document) => <div key={document.id} className="flex items-center justify-between gap-3 rounded-lg border p-3"><div><p className="text-sm font-semibold">{document.original_name}</p><p className="text-xs text-slate-500">{document.document_type} · {document.status} · {dateText(document.created_at)}</p></div><a href={adminCustomerDocumentUrl(document.id)} target="_blank" rel="noreferrer" className="shrink-0 text-xs font-semibold text-emerald-800 hover:underline">Preview</a></div>)}</div> : <p className="text-sm text-slate-500">No supporting documents are available.</p>)}{tab === 'kin' && <div className="grid gap-3 sm:grid-cols-2"><ApplicantField label="Next of kin" value={detail.next_of_kin?.full_name} /><ApplicantField label="Relationship" value={detail.next_of_kin?.relationship} /><ApplicantField label="Contact" value={detail.next_of_kin?.phone} /><ApplicantField label="Guarantors" value={detail.guarantors.length ? `${detail.guarantors.length} recorded` : null} /></div>}{tab === 'loans' && (detail.loans.length ? <div className="overflow-x-auto"><table className="w-full min-w-[560px] text-left text-sm"><thead className="bg-slate-50"><tr><th className="p-2">Loan</th><th className="p-2">Principal</th><th className="p-2">Outstanding</th><th className="p-2">Status</th></tr></thead><tbody className="divide-y">{detail.loans.map((loan) => <tr key={loan.id}><td className="p-2">{loan.reference}</td><td className="p-2">{money(loan.principal)}</td><td className="p-2">{money(Number(loan.principal_outstanding) + Number(loan.interest_outstanding))}</td><td className="p-2">{statusLabel(loan.status)}</td></tr>)}</tbody></table></div> : <p className="text-sm text-slate-500">No previous loan records are available.</p>)}</div></Card>;
};

export const AdminLoanApplicationDetailsPage: React.FC<{ applicationId: number }> = ({ applicationId }) => {
  const { navigate, pushToast } = useApp();
  const [application, setApplication] = useState<CustomerLoanApplication | null>(null);
  const [product, setProduct] = useState<LoanProduct | null>(null);
  const [applicantDetail, setApplicantDetail] = useState<AdminCustomerDetail | null>(null);
  const [applicantTab, setApplicantTab] = useState<'overview' | 'personal' | 'employment' | 'financial' | 'kyc' | 'documents' | 'kin' | 'loans'>('overview');
  const [history, setHistory] = useState<Array<{ id: number; to_status: string; reason: string; created_at: string; actor_name?: string | null }>>([]);
  const [rate, setRate] = useState('');
  const [savedRate, setSavedRate] = useState('');
  const [reason, setReason] = useState('');
  const [busy, setBusy] = useState(false);
  const [offerTemplates, setOfferTemplates] = useState<Array<{ id: number; name: string; version: number; is_default: boolean }>>([]);
  const [assessment, setAssessment] = useState<CreditAssessment | null>(null);
  const [assessmentOverrideOpen, setAssessmentOverrideOpen] = useState(false);
  const [assessmentOverrideReason, setAssessmentOverrideReason] = useState('');

  const load = async () => {
    try {
      const item = await fetchAdminApplication(applicationId);
      const [events, selectedProduct, customer, availableTemplates, currentAssessment] = await Promise.all([
        fetchAdminApplicationHistory(applicationId),
        fetchAdminLoanProduct(item.product_id),
        fetchAdminCustomer(item.applicant_id),
        fetchAdminApplicationOfferLetterTemplates(applicationId),
        fetchAdminApplicationCreditAssessment(applicationId),
      ]);
      const currentRate = item.approved_interest_rate ?? item.proposed_interest_rate ?? item.default_interest_rate ?? selectedProduct.annual_rate;
      setApplication(item);
      setProduct(selectedProduct);
      setApplicantDetail(customer);
      setHistory(events);
      setRate(String(currentRate));
      setSavedRate(String(currentRate));
      setOfferTemplates(availableTemplates);
      setAssessment(currentAssessment);
    } catch {
      pushToast('Unable to load the application review.', 'warning');
    }
  };

  useEffect(() => { void load(); }, [applicationId]);

  const adjusted = Number(rate || application?.default_interest_rate || product?.annual_rate || 0);
  const defaultRate = Number(application?.default_interest_rate || product?.annual_rate || 0);
  const principal = Number(application?.amount || 0);
  const estimatedInterest = useMemo(() => principal * (adjusted / 100), [adjusted, principal]);
  const defaultInterest = principal * (defaultRate / 100);
  const rateDirty = rate !== savedRate;
  const canAdjust = ['submitted', 'under_review', 'pending_approval', 'awaiting_approval'].includes(application?.status ?? '');

  const saveAdjustedRate = async () => {
    if (!reason.trim()) {
      pushToast('Enter a reason before saving the adjusted rate.', 'warning');
      return;
    }
    if (!Number.isFinite(adjusted) || adjusted < 0 || adjusted > 100) {
      pushToast('Enter an interest rate between 0 and 100 percent.', 'warning');
      return;
    }
    setBusy(true);
    try {
      const updated = await proposeAdminApplicationInterestAdjustment(applicationId, adjusted.toFixed(4), reason.trim());
      setApplication(updated);
      setSavedRate(String(adjusted));
      setReason('');
      pushToast('Individual loan interest rate updated successfully.');
      await load();
    } catch (error) {
      pushToast(error instanceof ApiError ? error.message : 'Unable to save the adjusted rate.', 'warning');
    } finally {
      setBusy(false);
    }
  };

  const run = async (action: 'submit' | 'approve' | 'reject' | 'correction') => {
    if (!reason.trim()) {
      pushToast('Enter a reason before changing the application.', 'warning');
      return;
    }
    if (action === 'submit' && rateDirty) {
      pushToast('Save or discard the adjusted rate before forwarding this application.', 'warning');
      return;
    }
    if (action === 'approve' && assessment && assessment.recommendation !== 'eligible' && !assessmentOverrideOpen) {
      setAssessmentOverrideOpen(true);
      return;
    }
    setBusy(true);
    try {
      const message = reason.trim();
      if (action === 'submit') await submitAdminApplicationForApproval(applicationId, message);
      if (action === 'approve') await approveAdminApplication(applicationId, message, Boolean(assessmentOverrideReason.trim()), assessmentOverrideReason.trim());
      if (action === 'reject') await rejectAdminApplication(applicationId, message);
      if (action === 'correction') await requestAdminApplicationCorrection(applicationId, message);
      setReason('');
      setAssessmentOverrideReason('');
      setAssessmentOverrideOpen(false);
      window.dispatchEvent(new CustomEvent('atbridge:approval-queue-refresh'));
      pushToast(action === 'submit' ? 'Loan application forwarded for approval successfully.' : 'Application workflow updated.');
      if (action === 'submit') {
        const currentUser = await fetchCurrentUser();
        const permissions = currentUser.permissions ?? [];
        navigate('admin', { adminSection: permissions.includes('*') || permissions.includes('loan_approvals.view') ? 'loan-approvals' : 'loan-applications' });
        return;
      }
      await load();
    } catch (error) {
      pushToast(error instanceof ApiError ? error.message : 'Unable to update the application.', 'warning');
    } finally {
      setBusy(false);
    }
  };

  if (!application || !product || !applicantDetail) return <div className="rounded-xl border bg-white p-8 text-sm text-slate-600">Loading application review…</div>;

  return <div className="flex flex-col gap-6">
    <div>
      <button type="button" onClick={() => navigate('admin', { adminSection: 'loan-applications' })} className="text-sm text-emerald-800 hover:underline">← Back to Loan Applications</button>
      <div className="mt-3 flex flex-wrap items-start justify-between gap-3"><div><h1 className="font-headline text-headline-lg">{application.reference}</h1><p className="mt-1 text-sm text-slate-600">Review the customer's application, terms and approval history.</p></div><span className="rounded-full bg-emerald-100 px-3 py-1 text-sm font-semibold text-emerald-800">{statusLabel(application.status)}</span></div>
    </div>

    <ApplicantInformation application={application} detail={applicantDetail} tab={applicantTab} onTab={setApplicantTab} onProfile={() => navigate('admin', { adminSection: 'customers', adminCustomerId: application.applicant_id })} />

    <div className="grid gap-4 lg:grid-cols-3">
      <Card className="lg:col-span-2">
        <h2 className="font-title text-title-lg">Loan terms</h2>
        <div className="mt-4 grid gap-4 sm:grid-cols-2"><div><p className="text-xs text-slate-500">Loan product</p><p className="font-semibold">{product.name}</p></div><div><p className="text-xs text-slate-500">Requested amount</p><p className="font-semibold">{money(application.amount)}</p></div><div><p className="text-xs text-slate-500">Default product interest</p><p className="font-semibold">{defaultRate}%</p></div><div><p className="text-xs text-slate-500">Duration</p><p className="font-semibold">{application.term_days ? `${application.term_days} days` : `${application.term_months} months`}</p></div><div><p className="text-xs text-slate-500">KYC status</p><p className="font-semibold">{applicantDetail.summary.kyc_status || 'Not available'}</p></div><div><p className="text-xs text-slate-500">Forwarded by</p><p className="font-semibold">{application.forwarded_by_name || 'Not recorded'}</p></div><div><p className="text-xs text-slate-500">Applied on</p><p className="font-semibold">{new Date(application.created_at).toLocaleString('en-NG')}</p></div></div>
        <div className="mt-5 rounded-lg border border-emerald-100 bg-emerald-50 p-4">
          <div className="flex flex-wrap items-center justify-between gap-3"><div><p className="text-sm font-semibold text-emerald-950">Individual interest adjustment</p><p className="text-xs text-emerald-800">This changes only this application, not the loan product.</p></div><strong className="text-2xl text-emerald-700">{adjusted.toFixed(2)}%</strong></div>
          <div className="mt-4 grid gap-3 sm:grid-cols-[1fr_150px] sm:items-center"><input aria-label="Adjusted interest rate slider" type="range" min="0" max="100" step="0.01" value={adjusted} onChange={(event) => setRate(event.target.value)} className="w-full accent-emerald-700" disabled={!canAdjust || busy} /><label className="text-xs font-semibold text-slate-700">Rate (%)<input aria-label="Adjusted interest rate" type="number" min="0" max="100" step="0.01" value={rate} onChange={(event) => setRate(event.target.value)} className="mt-1 w-full rounded-lg border bg-white px-3 py-2 text-sm" disabled={!canAdjust || busy} /></label></div>
          <div className="mt-3 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4"><div><p className="text-xs text-slate-500">Default interest</p><strong>{money(defaultInterest)}</strong></div><div><p className="text-xs text-slate-500">Adjusted interest</p><strong>{money(estimatedInterest)}</strong></div><div><p className="text-xs text-slate-500">Interest difference</p><strong>{money(estimatedInterest - defaultInterest)}</strong></div><div><p className="text-xs text-slate-500">Estimated total repayment</p><strong>{money(principal + estimatedInterest)}</strong></div></div>
          <p className="mt-3 text-xs text-emerald-900">Illustrative preview. The backend recalculates the final interest, repayment amount and schedule using the product's configured method and rate period.</p>
        </div>
      </Card>

      <Card><h2 className="font-title text-title-lg">Review action</h2>{assessment && <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3"><div className="flex items-center justify-between gap-2"><p className="text-xs font-semibold">Credit advisory</p><span className={`rounded-full px-2 py-1 text-xs font-semibold ${assessment.recommendation === 'eligible' ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}`}>{statusLabel(assessment.recommendation)}</span></div><p className="mt-2 text-xs text-slate-600">Score: {assessment.score ?? 'Unassessed'} · Risk: {statusLabel(assessment.risk_level)}</p>{assessment.result.missing_information?.length ? <p className="mt-2 text-xs text-amber-700">{assessment.result.missing_information.length} information item(s) require review.</p> : null}</div>}{['pending_approval', 'awaiting_approval'].includes(application.status) && <div className="mt-4 rounded-lg border border-emerald-100 bg-emerald-50 p-3"><p className="text-xs font-semibold text-emerald-950">Automatic offer-letter template</p>{offerTemplates.length ? <p className="mt-1 text-xs text-emerald-800">{offerTemplates.find((template) => template.is_default)?.name || (offerTemplates.length === 1 ? offerTemplates[0].name : 'A product default is required')} will be used automatically when this loan is approved.</p> : <p className="mt-1 text-xs text-red-700">Assign and publish a template for this loan product before issuing an offer.</p>}</div>}<textarea value={reason} onChange={(event) => setReason(event.target.value)} placeholder="Reason for rate adjustment or review decision" className="mt-4 min-h-24 w-full rounded-lg border fs-input p-3 text-sm" /><div className="mt-3 flex flex-wrap gap-2">{canAdjust && <button type="button" disabled={busy || !rateDirty} onClick={() => void saveAdjustedRate()} className="rounded-lg border border-emerald-700 px-3 py-2 text-xs font-semibold text-emerald-800 disabled:opacity-50">Save Adjusted Rate</button>}{application.status === 'submitted' && <button type="button" disabled={busy || rateDirty} onClick={() => void run('submit')} className="rounded-lg bg-emerald-800 px-3 py-2 text-xs font-semibold text-white disabled:opacity-50">Forward for Approval</button>}{['pending_approval', 'awaiting_approval'].includes(application.status) && <><button type="button" disabled={busy || !offerTemplates.length} onClick={() => void run('approve')} className="rounded-lg bg-emerald-800 px-3 py-2 text-xs font-semibold text-white disabled:opacity-50">Approve Loan</button><button type="button" disabled={busy} onClick={() => void run('reject')} className="rounded-lg border border-red-200 px-3 py-2 text-xs text-red-700">Reject Application</button></>}{['submitted', 'pending_approval', 'awaiting_approval', 'under_review', 'resubmitted'].includes(application.status) && <button type="button" disabled={busy} onClick={() => void run('correction')} className="rounded-lg border px-3 py-2 text-xs">Request Correction</button>}</div>{rateDirty && <p className="mt-3 text-xs text-amber-700">Save the adjusted rate before forwarding this application.</p>}</Card>
    </div>

    <Card><h2 className="font-title text-title-lg">Application history</h2><div className="mt-4 space-y-3">{history.length ? history.map((event) => <div key={event.id} className="border-l-2 border-emerald-700 pl-3"><p className="text-sm font-semibold">{statusLabel(event.to_status)}</p><p className="text-xs text-slate-500">{new Date(event.created_at).toLocaleString('en-NG')} · {event.actor_name || 'System/customer'} · {event.reason}</p></div>) : <p className="text-sm text-slate-500">No status history recorded.</p>}</div></Card>
    {assessmentOverrideOpen && <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"><div className="w-full max-w-lg rounded-xl bg-white p-6 shadow-xl"><h2 className="font-title text-title-lg">Review credit advisory before approval</h2><p className="mt-2 text-sm text-slate-600">The automated assessment is {statusLabel(assessment?.recommendation ?? 'unassessed')}. Approval can continue, but the approving officer must record why.</p><textarea value={assessmentOverrideReason} onChange={(event) => setAssessmentOverrideReason(event.target.value)} placeholder="Required override reason" className="mt-4 min-h-28 w-full rounded-lg border p-3 text-sm" /><div className="mt-4 flex justify-end gap-2"><button type="button" onClick={() => setAssessmentOverrideOpen(false)} className="rounded-lg border px-4 py-2 text-sm">Cancel</button><button type="button" disabled={busy || assessmentOverrideReason.trim().length < 3} onClick={() => void run('approve')} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">Confirm approval</button></div></div></div>}
  </div>;
};
