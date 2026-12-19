import React, { useEffect, useMemo, useState } from 'react';
import {
  ApiError,
  createCustomerApplicationDraft,
  fetchCustomerApplicationDrafts,
  fetchCustomerApplications,
  fetchPublicProducts,
  acceptLoanOffer,
  fetchLoanOffer,
  LoanOffer,
  LoanApplicationDraft,
  CustomerLoanApplication,
  LoanProduct,
  submitCustomerApplication,
} from '../lib/api';
import { formatNaira } from '../data/finserveData';
import { Pagination } from './Pagination';

const productMinDays = (product: LoanProduct | null) => product ? (product.min_term_days ?? (product.min_term_months ?? product.term_months) * 30) : 1;
const productMaxDays = (product: LoanProduct | null) => product ? (product.max_term_days ?? (product.max_term_months ?? product.term_months) * 30) : 3650;
const productDefaultDays = (product: LoanProduct | null) => product ? (product.term_days ?? productMinDays(product)) : 1;

export const CustomerLoanApplicationView: React.FC = () => {
  const [products, setProducts] = useState<LoanProduct[]>([]);
  const [applications, setApplications] = useState<CustomerLoanApplication[]>([]);
  const [drafts, setDrafts] = useState<LoanApplicationDraft[]>([]);
  const [productId, setProductId] = useState<number | null>(null);
  const [amount, setAmount] = useState('');
  const [term, setTerm] = useState('');
  const [purpose, setPurpose] = useState('');
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');
  const [message, setMessage] = useState('');
  const [offers, setOffers] = useState<Record<number, LoanOffer>>({});
  const [acceptedOfferId, setAcceptedOfferId] = useState<number | null>(null);
  const [confirmOfferId, setConfirmOfferId] = useState<number | null>(null);
  const [applicationPage, setApplicationPage] = useState(1);

  const selectedProduct = useMemo(() => products.find((product) => product.id === productId) ?? null, [products, productId]);
  const applicationsPageSize = 5;
  const applicationsPageCount = Math.max(1, Math.ceil(applications.length / applicationsPageSize));
  const visibleApplications = applications.slice((applicationPage - 1) * applicationsPageSize, applicationPage * applicationsPageSize);
  useEffect(() => { if (applicationPage > applicationsPageCount) setApplicationPage(applicationsPageCount); }, [applicationPage, applicationsPageCount]);

  useEffect(() => {
    Promise.all([fetchPublicProducts(), fetchCustomerApplications(), fetchCustomerApplicationDrafts()])
      .then(([availableProducts, customerApplications, customerDrafts]) => {
        setProducts(availableProducts);
        setApplications(customerApplications);
        setDrafts(customerDrafts);
        if (availableProducts[0]) {
          setProductId(availableProducts[0].id);
          setTerm(String(productDefaultDays(availableProducts[0])));
        }
        setStatus('ready');
      })
      .catch(() => setStatus('error'));
  }, []);

  useEffect(() => {
    const approved = applications.filter((application) => ['approved', 'offer_issued'].includes(application.status));
    if (!approved.length) return;
    Promise.all(approved.map(async (application) => [application.id, await fetchLoanOffer(application.id)] as const))
      .then((items) => setOffers(Object.fromEntries(items)))
      .catch(() => undefined);
  }, [applications]);

  const acceptOffer = async (applicationId: number) => {
    try {
      const offer = await acceptLoanOffer(applicationId);
      setOffers((current) => ({ ...current, [applicationId]: offer }));
      setAcceptedOfferId(applicationId);
      setConfirmOfferId(null);
      setApplications((current) => current.map((item) => item.id === applicationId ? { ...item, status: 'offer_accepted' } : item));
      setMessage('Offer accepted. Your application is now waiting for authorised disbursement.');
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : 'Unable to accept this offer.');
    }
  };

  const saveDraft = async () => {
    if (!productId) return;
    try {
      const draft = await createCustomerApplicationDraft(productId, { amount, term_days: term, term_months: Math.max(1, Math.ceil(Number(term) / 30)), purpose });
      setDrafts((current) => [draft, ...current]);
      setMessage('Draft saved securely. You can return to it later.');
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : 'Unable to save this draft.');
    }
  };

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!productId) return;
    try {
      const application = await submitCustomerApplication(productId, purpose, amount, term);
      setApplications((current) => [application, ...current]);
      setApplicationPage(1);
      setMessage(`Application ${application.reference} submitted successfully.`);
    } catch (error) {
      setMessage(error instanceof ApiError ? error.message : 'Unable to submit this application.');
    }
  };

  if (status === 'loading') return <section className="fs-card border p-gutter-lg">Loading available loan products…</section>;
  if (status === 'error') return <section className="fs-card border p-gutter-lg">Loan products or applications could not be loaded. Please try again.</section>;

  return (
    <section className="flex flex-col gap-gutter-lg">
      <div>
        <h2 className="font-headline text-headline-md">Loans &amp; Applications</h2>
        <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Choose an active product, save your progress, and submit when the information is complete.</p>
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
        <div className="lg:col-span-7 flex flex-col gap-gutter-md">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md">
            {products.map((product) => (
              <button key={product.id} type="button" onClick={() => { setProductId(product.id); setTerm(String(productDefaultDays(product))); }} className={`text-left rounded-md border p-gutter-lg ${product.id === productId ? 'border-[var(--color-primary)] bg-[var(--color-active-nav-bg)]' : 'bg-light-surface dark:bg-dark-surface border-light-outline dark:border-dark-outline'}`}>
                <span className="font-label text-label-sm">{product.status ?? 'Active'}</span>
                <h3 className="font-title text-title-lg mt-1">{product.name}</h3>
                <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant mt-1">{product.description || 'Responsible lending product.'}</p>
                <p className="font-label text-label-sm mt-3">{formatNaira(Number(product.min_amount), 0)} – {formatNaira(Number(product.max_amount), 0)} · {product.annual_rate}% {product.rate_period ?? 'annual'} · {productMinDays(product) === productMaxDays(product) ? `${productMinDays(product)} days` : `${productMinDays(product)}–${productMaxDays(product)} days`}</p>
              </button>
            ))}
          </div>
          <div className="fs-card border p-gutter-lg">
            <h3 className="font-title text-title-lg">My submitted applications</h3>
            {applications.length === 0 ? <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant mt-2">No submitted applications yet.</p> : <><div className="mt-3 flex flex-col gap-2">{visibleApplications.map((application) => <div key={application.id} className="flex flex-wrap items-center justify-between gap-2 border-b last:border-b-0 pb-2"><div><span className="font-mono text-mono-sm">{application.reference}</span><p className="font-label text-label-sm text-light-on-surface-variant">{application.term_days ? `${application.term_days} days` : `${application.term_months} months`} · {application.status}</p></div>{offers[application.id]?.status === 'issued' ? <button type="button" onClick={() => setConfirmOfferId(application.id)} className="rounded bg-light-primary px-3 py-1.5 font-label text-label-sm text-white">Review &amp; Accept Offer</button> : <span className="font-label text-label-sm">₦{Number(application.amount).toLocaleString()}</span>}</div>)}</div><Pagination page={applicationPage} pageCount={applicationsPageCount} total={applications.length} pageSize={applicationsPageSize} onPageChange={setApplicationPage} /></>}
          </div>
          {drafts.length > 0 && <div className="fs-card border p-gutter-lg"><h3 className="font-title text-title-lg">Saved drafts</h3><p className="font-body text-body-sm mt-1">{drafts.length} draft application{drafts.length === 1 ? '' : 's'} stored securely.</p></div>}
          {Object.keys(offers).length > 0 && <div className="fs-card border p-gutter-lg"><h3 className="font-title text-title-lg">Offer letters</h3><div className="mt-3 flex flex-col gap-3">{Object.entries(offers).map(([applicationId, offer]) => <div key={applicationId} className="rounded border p-3"><div className="flex flex-wrap items-center justify-between gap-2"><div><p className="font-title text-title-md">Approved loan offer</p><p className="font-label text-label-sm">Version {offer.version} · {offer.status}</p></div><button type="button" onClick={() => window.print()} className="rounded border px-3 py-1.5 font-label text-label-sm">Print / Save PDF</button></div><div className="mt-3 grid grid-cols-2 gap-3 font-label text-label-sm md:grid-cols-4"><span>Principal<br /><strong>{formatNaira(Number(offer.principal), 2)}</strong></span><span>Interest<br /><strong>{formatNaira(Number(offer.interest_amount), 2)}</strong></span><span>Total repayment<br /><strong>{formatNaira(Number(offer.total_repayable), 2)}</strong></span><span>Installment<br /><strong>{formatNaira(Number(offer.installment_amount), 2)}</strong></span></div>{offer.status === 'issued' && <button type="button" onClick={() => setConfirmOfferId(Number(applicationId))} className="mt-3 rounded bg-light-primary px-4 py-2 font-label text-label-sm text-white">Accept Offer</button>}{offer.status === 'accepted' && <p className="mt-3 text-sm font-semibold text-emerald-700">Offer accepted. Awaiting authorised disbursement.</p>}{acceptedOfferId === Number(applicationId) && <p className="mt-2 text-xs text-emerald-700">Your acceptance has been recorded securely.</p>}</div>)}</div></div>}
        </div>
        <form onSubmit={submit} className="lg:col-span-5 fs-card border p-gutter-lg flex flex-col gap-gutter-md">
          <div><h3 className="font-title text-title-lg">Start an application</h3><p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Final terms remain subject to review and approval.</p></div>
          <label className="flex flex-col gap-1"><span className="font-label text-label-sm">Loan product</span><select required value={productId ?? ''} onChange={(event) => { const id = Number(event.target.value); setProductId(id); const product = products.find((item) => item.id === id); if (product) setTerm(String(productDefaultDays(product))); }} className="rounded border fs-input px-3 py-2">{products.map((product) => <option key={product.id} value={product.id}>{product.name}</option>)}</select></label>
          <label className="flex flex-col gap-1"><span className="font-label text-label-sm">Purpose</span><input required value={purpose} onChange={(event) => setPurpose(event.target.value)} placeholder="What will the facility support?" className="rounded border fs-input px-3 py-2" /></label>
          <div className="grid grid-cols-2 gap-2"><label className="flex flex-col gap-1"><span className="font-label text-label-sm">Amount (₦)</span><input required type="number" min={selectedProduct?.min_amount ?? 1} max={selectedProduct?.max_amount ?? undefined} value={amount} onChange={(event) => setAmount(event.target.value)} className="rounded border fs-input px-3 py-2" /></label><label className="flex flex-col gap-1"><span className="font-label text-label-sm">Duration (days)</span><input required type="number" min={productMinDays(selectedProduct)} max={productMaxDays(selectedProduct)} value={term} onChange={(event) => setTerm(event.target.value)} className="rounded border fs-input px-3 py-2" /></label></div>
          {message && <p className="rounded border border-[var(--color-primary)] p-2 font-label text-label-sm">{message}</p>}
          <div className="grid grid-cols-2 gap-2"><button type="button" onClick={saveDraft} className="py-2.5 rounded border border-light-outline dark:border-dark-outline font-label text-label-md">Save draft</button><button type="submit" className="py-2.5 rounded fs-btn-primary font-label text-label-md">Submit application</button></div>
        </form>
      </div>
      {confirmOfferId !== null && <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4"><div role="dialog" aria-modal="true" className="w-full max-w-md rounded-xl bg-white p-6 shadow-2xl"><h3 className="font-title text-title-lg">Accept loan offer?</h3><p className="mt-2 text-sm text-slate-600">I have read and understood the loan terms and agree to the repayment obligations stated in this offer.</p><div className="mt-5 flex justify-end gap-2"><button type="button" onClick={() => setConfirmOfferId(null)} className="rounded-lg border px-4 py-2 text-sm">Cancel</button><button type="button" onClick={() => void acceptOffer(confirmOfferId)} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">Accept Offer</button></div></div></div>}
    </section>
  );
};
