import React, { useEffect, useState } from 'react';
import {
  approveAdminPropertyApplication, completeAdminPropertyHandover, createAdminProperty,
  createAdminPropertyDocument, fetchAdminProperties, fetchAdminPropertyApplications,
  fetchAdminPropertyDashboard, fetchAdminPropertyPayments, fetchAdminPropertyPurchases,
  finaliseAdminPropertySale, issueAdminPropertyDocument, publishAdminProperty,
  PropertyDashboard, PropertyPurchase, PropertyRecord, uploadAdminPropertyMedia,
  verifyAdminProperty, verifyAdminPropertyPayment,
} from '../lib/api';
import { formatNaira } from '../data/finserveData';

const emptyMetrics: PropertyDashboard = { total_properties: 0, available: 0, reserved: 0, payment_in_progress: 0, fully_paid: 0, sold: 0, total_payments_received: '0', outstanding_payments: '0', pending_verification: 0 };

type Application = { id: number; reference: string; property_id: number; customer_id: number; purchase_model: string; proposed_price: string; initial_deposit: string; status: string };
type Payment = { id: number; reference: string; purchase_id: number; amount: string; status: string };

export const AdminPropertyPage: React.FC = () => {
  const [metrics, setMetrics] = useState(emptyMetrics);
  const [properties, setProperties] = useState<PropertyRecord[]>([]);
  const [applications, setApplications] = useState<Application[]>([]);
  const [purchases, setPurchases] = useState<PropertyPurchase[]>([]);
  const [payments, setPayments] = useState<Payment[]>([]);
  const [title, setTitle] = useState(''); const [price, setPrice] = useState(''); const [location, setLocation] = useState('');
  const [busy, setBusy] = useState(false); const [message, setMessage] = useState('');

  const load = async () => {
    const [m, p, a, pu, pa] = await Promise.all([fetchAdminPropertyDashboard(), fetchAdminProperties(), fetchAdminPropertyApplications(), fetchAdminPropertyPurchases(), fetchAdminPropertyPayments()]);
    setMetrics(m); setProperties(p); setApplications(a); setPurchases(pu); setPayments(pa);
  };
  useEffect(() => { void load(); }, []);
  const action = async (work: Promise<unknown>, success: string) => { await work; setMessage(success); await load(); };
  const uploadMedia = async (propertyId: number, files: FileList | null) => {
    if (!files?.length) return;
    setBusy(true);
    try {
      for (const file of Array.from(files)) await uploadAdminPropertyMedia(propertyId, file, { category: 'other', media_type: file.type.startsWith('video/') ? 'video' : 'image', title: file.name });
      setMessage(`${files.length} media file${files.length === 1 ? '' : 's'} uploaded.`); await load();
    } finally { setBusy(false); }
  };
  const completeSale = async (purchase: PropertyPurchase) => {
    if (purchase.status !== 'fully_paid') return;
    let document = purchase.documents?.[0];
    if (!document) document = await createAdminPropertyDocument(purchase.id, { name: 'Purchase Agreement', document_type: 'purchase_agreement' });
    if (document.status !== 'issued') await issueAdminPropertyDocument(document.id);
    await completeAdminPropertyHandover(purchase.id, { payment_complete: true, documents_issued: true, customer_acknowledged: true }, 'Handover completed by authorised property officer.');
    await finaliseAdminPropertySale(purchase.id); setMessage('Documents issued, handover completed and sale finalised.'); await load();
  };
  const card = (label: string, value: string | number) => <div className="rounded border border-light-outline dark:border-dark-outline fs-elevated p-gutter-md"><span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{label}</span><p className="font-headline text-title-lg tabular-nums mt-1">{value}</p></div>;

  return <section className="flex flex-col gap-gutter-lg">
    <div className="flex flex-wrap items-center justify-between gap-3"><div><p className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">PROPERTY MANAGEMENT</p><h1 className="font-headline text-headline-md">Property Management</h1><p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Listings, applications, media, payments, documents and sale completion.</p></div><span className="rounded-full bg-light-primary-container dark:bg-dark-primary-container px-3 py-1 font-label text-label-sm">Live records</span></div>
    {message && <div role="status" className="rounded border p-3 bg-light-primary-container dark:bg-dark-primary-container">{message}</div>}
    <div className="grid grid-cols-2 gap-gutter-md md:grid-cols-5">{card('Total Properties', metrics.total_properties)}{card('Available', metrics.available)}{card('Reserved', metrics.reserved)}{card('Active Purchases', metrics.active_purchases ?? metrics.payment_in_progress)}{card('Pending Verification', metrics.pending_verification)}</div>
    <div className="grid grid-cols-1 gap-gutter-lg lg:grid-cols-[1fr_2fr]">
      <form className="fs-card flex flex-col gap-3 border p-gutter-lg" onSubmit={async (event) => { event.preventDefault(); setBusy(true); try { await createAdminProperty({ title, price, location, category: 'residential', duration_months: 12, deposit_percent: 20 }); setTitle(''); setPrice(''); setLocation(''); setMessage('Property created as a draft. Verify it before publication.'); await load(); } finally { setBusy(false); } }}><h2 className="font-title text-title-lg">Add property listing</h2><input aria-label="Property title" required value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Property title" className="rounded border bg-transparent px-3 py-2" /><input aria-label="Property price" required type="number" min="1" value={price} onChange={(event) => setPrice(event.target.value)} placeholder="Price" className="rounded border bg-transparent px-3 py-2" /><input aria-label="Property location" value={location} onChange={(event) => setLocation(event.target.value)} placeholder="Location" className="rounded border bg-transparent px-3 py-2" /><button disabled={busy} className="rounded fs-btn-primary py-2">{busy ? 'Saving…' : 'Create listing'}</button></form>
      <div className="fs-card border p-gutter-lg"><h2 className="mb-3 font-title text-title-lg">Property inventory</h2><div className="overflow-auto"><table className="w-full text-left"><thead><tr className="border-b"><th className="py-2">Property</th><th>Status</th><th>Price</th><th>Action</th></tr></thead><tbody>{properties.map((property) => <tr key={property.id} className="border-b"><td className="py-3"><p className="font-title">{property.title}</p><p className="text-sm opacity-70">{property.reference} · {property.location || 'Location pending'}</p></td><td><span className="rounded-full bg-light-primary-container px-2 py-1 text-xs dark:bg-dark-primary-container">{property.status}</span></td><td>{formatNaira(Number(property.price), 0)}</td><td className="flex flex-wrap gap-2 py-3">{property.status === 'draft' && <button type="button" onClick={() => void action(verifyAdminProperty(property.id), 'Property verified.')} className="rounded border px-2 py-1 text-xs">Verify</button>}{property.status === 'verified' && <button type="button" onClick={() => void action(publishAdminProperty(property.id), 'Property published.')} className="rounded fs-btn-primary px-2 py-1 text-xs">Publish</button>}<label className="cursor-pointer rounded border px-2 py-1 text-xs">Upload media<input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4" className="hidden" disabled={busy} onChange={(event) => { void uploadMedia(property.id, event.target.files); event.currentTarget.value = ''; }} /></label></td></tr>)}</tbody></table>{!properties.length && <p className="py-8 text-center opacity-70">No properties have been added yet.</p>}</div></div>
    </div>
    <div className="grid grid-cols-1 gap-gutter-lg lg:grid-cols-2"><div className="fs-card border p-gutter-lg"><h2 className="mb-3 font-title text-title-lg">Applications</h2>{applications.length ? applications.map((application) => <div key={application.id} className="flex justify-between gap-3 border-b py-3"><div><p className="font-title">{application.reference}</p><p className="text-sm opacity-70">Customer {application.customer_id} · {application.purchase_model} · {formatNaira(Number(application.proposed_price), 0)}</p></div>{application.status === 'submitted' && <button type="button" onClick={() => void action(approveAdminPropertyApplication(application.id), 'Application approved and property reserved.')} className="rounded fs-btn-primary px-2 py-1 text-xs">Approve &amp; reserve</button>}</div>) : <p className="opacity-70">No applications awaiting review.</p>}</div><div className="fs-card border p-gutter-lg"><h2 className="mb-3 font-title text-title-lg">Payment verification</h2>{payments.filter((payment) => payment.status === 'pending').length ? payments.filter((payment) => payment.status === 'pending').map((payment) => <div key={payment.id} className="flex justify-between gap-3 border-b py-3"><div><p className="font-title">{payment.reference}</p><p className="text-sm opacity-70">Purchase {payment.purchase_id} · {formatNaira(Number(payment.amount), 0)}</p></div><button type="button" onClick={() => void action(verifyAdminPropertyPayment(payment.id), 'Payment verified and purchase balance updated.')} className="rounded fs-btn-primary px-2 py-1 text-xs">Verify</button></div>) : <p className="opacity-70">No payments are awaiting verification.</p>}</div></div>
    <div className="fs-card border p-gutter-lg"><h2 className="font-title text-title-lg">Active purchases and sale completion</h2>{purchases.length ? purchases.map((purchase) => <div key={purchase.id} className="flex flex-wrap justify-between gap-3 border-b py-3 last:border-0"><div><p className="font-title">{purchase.property?.title || purchase.reference}</p><p className="text-sm opacity-70">{purchase.reference} · {purchase.status.replace(/_/g, ' ')} · {formatNaira(Number(purchase.verified_paid), 0)} customer verified · {formatNaira(Number(purchase.financing_funded || 0), 0)} financing funded</p></div><div>{purchase.status === 'fully_paid' && <button type="button" onClick={() => void completeSale(purchase)} className="rounded fs-btn-primary px-2 py-1 text-xs">Issue documents &amp; finalise</button>}{purchase.status === 'completed' && <span className="rounded-full bg-light-primary-container px-2 py-1 text-xs dark:bg-dark-primary-container">Sold out</span>}</div></div>) : <p className="opacity-70">Approved purchases will appear here.</p>}</div>
  </section>;
};
