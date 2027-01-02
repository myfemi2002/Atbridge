import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { adminCustomerDocumentUrl, captureCustomerIdentityDocument, createCustomerIdentityCaptureSession, fetchCustomerKyc, getOnboarding, resubmitCustomerKyc, uploadCustomerDocument, KycReviewDetail, OnboardingProgress } from '../lib/api';
import { IdentityCameraCapture } from '../components/IdentityCameraCapture';

const statusLabel = (value: string) => value.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
const statusClass = (value: string) => ({
  verified: 'bg-emerald-100 text-emerald-800',
  rejected: 'bg-red-100 text-red-700',
  additional_information: 'bg-blue-100 text-blue-800',
  reverification_required: 'bg-orange-100 text-orange-800',
}[value] ?? 'bg-amber-100 text-amber-800');

const Card: React.FC<React.PropsWithChildren<{ className?: string }>> = ({ children, className = '' }) => <section className={`fs-card border p-4 ${className}`}>{children}</section>;

export const CustomerKycPage: React.FC = () => {
  const { navigate, pushToast } = useApp();
  const [detail, setDetail] = useState<KycReviewDetail | null>(null);
  const [onboarding, setOnboarding] = useState<OnboardingProgress | null>(null);
  const [message, setMessage] = useState('');
  const [documentType, setDocumentType] = useState('government_id');
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true); setError('');
    try {
      const [result, onboardingState] = await Promise.all([fetchCustomerKyc(), getOnboarding()]);
      setOnboarding(onboardingState.progress);
      if ('review' in result && result.review === null) setDetail(null);
      else setDetail(result as KycReviewDetail);
    } catch (err) { setError(err instanceof Error ? err.message : 'Unable to load your KYC status.'); }
    finally { setLoading(false); }
  };
  useEffect(() => { void load(); }, []);

  const upload = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!file) return;
    setBusy(true);
    try { await uploadCustomerDocument(file, documentType); setFile(null); pushToast('Document uploaded for review.'); await load(); }
    catch (err) { setError(err instanceof Error ? err.message : 'Document upload failed.'); }
    finally { setBusy(false); }
  };

  const captureIdentity = async (captured: File) => {
    setBusy(true);
    try {
      const session = await createCustomerIdentityCaptureSession(documentType, 'front');
      await captureCustomerIdentityDocument(session.session_token, captured);
      pushToast('Identity document captured for review.'); await load();
    } catch (err) { setError(err instanceof Error ? err.message : 'Camera capture failed.'); }
    finally { setBusy(false); }
  };

  const resubmit = async () => {
    setBusy(true);
    try { setDetail(await resubmitCustomerKyc(message)); setMessage(''); pushToast('Your KYC information was resubmitted.'); }
    catch (err) { setError(err instanceof Error ? err.message : 'Resubmission failed.'); }
    finally { setBusy(false); }
  };

  if (loading) return <Card><p className="text-sm text-slate-500">Loading KYC verification…</p></Card>;
  if (error && !detail) return <Card><p className="text-sm text-red-700">{error}</p><button type="button" onClick={() => void load()} className="mt-3 rounded border px-3 py-2 text-sm">Try again</button></Card>;
  if (!detail) {
    const readyToSubmit = onboarding?.onboarding_status === 'ready_to_submit';
    return <Card>
      <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <p className="text-sm font-semibold text-emerald-800">Account verification</p>
          <h1 className="mt-1 font-headline text-headline-md">{readyToSubmit ? 'Your information is ready for submission' : 'Complete your onboarding'}</h1>
          <p className="mt-2 text-sm text-slate-600">{readyToSubmit ? 'Review and submit your saved information so our team can begin verification.' : 'Your KYC review will appear here after onboarding is submitted. Complete the remaining registration steps to continue.'}</p>
        </div>
        {onboarding && <span className="shrink-0 rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-800">{onboarding.completion_percent}% complete</span>}
      </div>
      {onboarding && <>
        <div className="mt-4 h-2 overflow-hidden rounded-full bg-slate-100"><div className="h-full rounded-full bg-emerald-700" style={{ width: `${onboarding.completion_percent}%` }} /></div>
        <p className="mt-2 text-xs text-slate-500">Next step: {onboarding.incomplete_steps[0]?.label ?? 'Review and submission'}</p>
        {onboarding.missing_requirements.length > 0 && <p className="mt-1 text-xs text-slate-500">Missing: {onboarding.missing_requirements.slice(0, 4).join(', ')}</p>}
      </>}
      <button type="button" onClick={() => navigate('register')} className="mt-5 rounded bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-900">{readyToSubmit ? 'Review & Submit' : 'Continue Onboarding'} <span aria-hidden="true">→</span></button>
    </Card>;
  }

  const canResubmit = ['additional_information', 'rejected', 'reverification_required'].includes(detail.status);
  return <div className="flex flex-col gap-4">
    <div><p className="text-sm font-semibold text-emerald-800">Account verification</p><h1 className="mt-1 font-headline text-headline-md">KYC Verification</h1><p className="mt-1 text-sm text-slate-500">Review your verification progress and provide any requested information securely.</p></div>
    {error && <p className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
    <Card><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-title text-title-lg">{detail.customer.name}</h2><p className="text-sm text-slate-500">{detail.customer.reference || 'Customer reference pending'} · {detail.category || 'Category not set'}</p><p className="text-sm text-slate-500">Branch: {detail.branch || 'Unassigned'}</p></div><span className={`rounded-full px-3 py-1 text-xs font-semibold ${statusClass(detail.status)}`}>{statusLabel(detail.status)}</span></div><div className="mt-4"><div className="mb-1 flex justify-between text-xs"><span>Verification progress</span><strong>{detail.progress.percent}%</strong></div><div className="h-2 rounded-full bg-slate-100"><div className="h-2 rounded-full bg-emerald-700" style={{ width: `${detail.progress.percent}%` }} /></div><p className="mt-1 text-xs text-slate-500">{detail.progress.completed} of {detail.progress.required} required checks completed</p></div></Card>
    {detail.requested_information && <Card className="border-blue-200 bg-blue-50"><h2 className="font-title text-title-md text-blue-900">Additional information required</h2><p className="mt-2 whitespace-pre-wrap text-sm text-blue-900">{detail.requested_information}</p>{canResubmit && <div className="mt-3"><textarea value={message} onChange={(event) => setMessage(event.target.value)} className="w-full rounded border bg-white px-3 py-2 text-sm" placeholder="Optional note for the reviewer" /><button type="button" disabled={busy} onClick={() => void resubmit()} className="mt-2 rounded bg-emerald-800 px-3 py-2 text-sm font-semibold text-white disabled:opacity-50">Resubmit for review</button></div>}</Card>}
    <div className="grid gap-4 lg:grid-cols-2"><Card><h2 className="font-title text-title-lg">Verification checklist</h2><div className="mt-3 divide-y">{detail.checks.map((check) => <div key={check.id} className="flex items-center justify-between gap-3 py-3"><div><p className="text-sm font-semibold">{check.label}</p><p className="text-xs text-slate-500">{check.mandatory ? 'Required' : 'Optional'} · {check.verification_method?.replace(/_/g, ' ')}</p></div><span className={`rounded-full px-2 py-1 text-xs ${statusClass(check.status)}`}>{statusLabel(check.status)}</span></div>)}</div></Card><Card><h2 className="font-title text-title-lg">Supporting documents</h2><div className="mt-3 divide-y">{detail.documents.length ? detail.documents.map((document) => <div key={document.id} className="flex items-center justify-between gap-3 py-3"><div className="min-w-0"><p className="truncate text-sm font-semibold">{document.original_name}</p><p className="text-xs text-slate-500">{document.document_type} · {document.document_side || 'single'} · Version {document.version || 1} · {statusLabel(document.status)}</p></div><a href={adminCustomerDocumentUrl(document.id)} target="_blank" rel="noreferrer" className="shrink-0 text-xs font-semibold text-emerald-800 hover:underline">Open</a></div>) : <p className="py-3 text-sm text-slate-500">No documents submitted yet.</p>}</div><div className="mt-4 border-t pt-4"><h3 className="text-sm font-semibold">Replace a document</h3><div className="mt-2"><select value={documentType} onChange={(event) => { setDocumentType(event.target.value); setFile(null); }} className="w-full rounded border px-3 py-2 text-sm"><option value="government_id">Government ID</option><option value="proof_of_address">Proof of address</option><option value="staff_id">Staff ID</option><option value="payslip">Payslip</option><option value="employment_letter">Employment letter</option><option value="bank_statement">Bank statement</option></select></div>{documentType === 'government_id' ? <div className="mt-3"><IdentityCameraCapture label="Government ID replacement" disabled={busy} onCapture={captureIdentity} /></div> : <form onSubmit={(event) => void upload(event)} className="mt-3"><div className="grid min-w-0 gap-2 sm:grid-cols-[minmax(0,1fr)_auto]"><input type="file" required={!file} onChange={(event) => setFile(event.target.files?.[0] ?? null)} className="min-w-0 w-full rounded border px-3 py-2 text-sm" /><button disabled={busy || !file} className="w-full whitespace-nowrap rounded bg-emerald-800 px-3 py-2 text-sm font-semibold text-white disabled:opacity-50 sm:w-auto">Upload</button></div></form>}<p className="mt-1 text-xs text-slate-500">Identity replacements use camera capture. Previous versions remain preserved for audit.</p></div></Card></div>
    <Card><h2 className="font-title text-title-lg">Verification history</h2><div className="mt-3 divide-y">{detail.history?.length ? detail.history.map((item) => <div key={item.id} className="py-3"><p className="text-sm font-semibold">{statusLabel(item.action)}</p><p className="text-xs text-slate-500">{item.reason || 'No additional note'} · {new Date(item.created_at).toLocaleString('en-NG')}</p></div>) : <p className="text-sm text-slate-500">No history is available yet.</p>}</div></Card>
  </div>;
};
