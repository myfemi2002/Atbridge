import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import {
  ApiError,
  changeAdminLoanProductStatus,
  createAdminLoanProduct,
  fetchAdminLoanProduct,
  LoanProduct,
  updateAdminLoanProduct,
} from '../lib/api';
import { formatNaira } from '../data/finserveData';

type RatePeriod = 'term' | 'monthly' | 'annual';
type RepaymentFrequency = 'daily' | 'weekly' | 'monthly' | 'maturity';

interface SimpleProductForm {
  name: string;
  slug: string;
  description: string;
  minAmount: string;
  maxAmount: string;
  interestRate: string;
  ratePeriod: RatePeriod;
  durationDays: string;
  minDurationDays: string;
  maxDurationDays: string;
  repaymentFrequency: RepaymentFrequency;
  processingFee: string;
  processingFeeType: 'fixed' | 'percentage';
  interestMethod: 'flat' | 'reducing_balance';
  publicVisibility: boolean;
  advancedOpen: boolean;
  gracePeriod: string;
  latePenalty: string;
  minAge: string;
  minIncome: string;
  kycRequired: boolean;
  collateralRequired: boolean;
  guarantorRequired: boolean;
  guarantorCount: string;
  creditAssessmentRequired: boolean;
  approvalRole: string;
  makerChecker: boolean;
}

const defaultForm: SimpleProductForm = {
  name: '', slug: '', description: '', minAmount: '50000', maxAmount: '500000', interestRate: '10',
  ratePeriod: 'term', durationDays: '90', minDurationDays: '90', maxDurationDays: '90',
  repaymentFrequency: 'monthly', processingFee: '', processingFeeType: 'fixed', interestMethod: 'flat',
  publicVisibility: true, advancedOpen: false, gracePeriod: '0', latePenalty: '', minAge: '', minIncome: '',
  kycRequired: true, collateralRequired: false, guarantorRequired: false, guarantorCount: '1',
  creditAssessmentRequired: true, approvalRole: 'approving_officer', makerChecker: true,
};

const slugify = (value: string) => value.toLowerCase().trim().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '').slice(0, 110);
const asNumber = (value: string) => Number(value || 0);
const monthsForDays = (days: number) => Math.max(1, Math.ceil(days / 30));

const productToForm = (product: LoanProduct): SimpleProductForm => {
  const eligibility = product.eligibility ?? {};
  const security = product.security ?? {};
  const approval = product.approval ?? {};
  const processing = (product.fees ?? []).find((fee) => fee.name === 'Processing fee');
  const durationDays = Number(product.term_days ?? eligibility.duration_days ?? product.term_months * 30);
  return {
    ...defaultForm,
    name: product.name,
    slug: product.slug,
    description: product.description,
    minAmount: product.min_amount,
    maxAmount: product.max_amount,
    interestRate: product.annual_rate,
    ratePeriod: (product.rate_period === 'monthly' || product.rate_period === 'annual' ? product.rate_period : 'term'),
    durationDays: String(durationDays),
    minDurationDays: String(product.min_term_days ?? eligibility.min_duration_days ?? durationDays),
    maxDurationDays: String(product.max_term_days ?? eligibility.max_duration_days ?? durationDays),
    repaymentFrequency: ((product.repayment_frequencies?.[0] ?? product.repayment_frequency) as RepaymentFrequency),
    processingFee: String(processing?.amount ?? ''),
    processingFeeType: (processing?.type === 'percentage' ? 'percentage' : 'fixed'),
    interestMethod: product.interest_method === 'reducing_balance' ? 'reducing_balance' : 'flat',
    publicVisibility: product.is_published,
    gracePeriod: String(eligibility.grace_period_days ?? '0'),
    latePenalty: String((product.penalties?.[0] as { amount?: unknown } | undefined)?.amount ?? ''),
    minAge: String(eligibility.minimum_age ?? ''),
    minIncome: String(eligibility.minimum_income ?? ''),
    kycRequired: Boolean(eligibility.kyc_required ?? true),
    collateralRequired: Boolean(security.collateral_required),
    guarantorRequired: Boolean(security.guarantor_required),
    guarantorCount: String(security.guarantor_count ?? '1'),
    creditAssessmentRequired: Boolean(approval.credit_assessment_required ?? true),
    approvalRole: String(approval.approval_role ?? 'approving_officer'),
    makerChecker: Boolean(approval.maker_checker ?? true),
  };
};

const payloadFor = (form: SimpleProductForm) => {
  const durationDays = asNumber(form.durationDays);
  const minDays = asNumber(form.minDurationDays) || durationDays;
  const maxDays = asNumber(form.maxDurationDays) || durationDays;
  const fees = form.processingFee && asNumber(form.processingFee) > 0
    ? [{ name: 'Processing fee', amount: form.processingFee, type: form.processingFeeType }]
    : [];
  return {
    name: form.name.trim(),
    slug: form.slug.trim() || slugify(form.name),
    description: form.description.trim(),
    min_amount: form.minAmount,
    max_amount: form.maxAmount,
    annual_rate: form.interestRate,
    term_months: monthsForDays(durationDays),
    term_days: durationDays,
    repayment_frequency: form.repaymentFrequency,
    interest_method: form.interestMethod,
    is_published: false,
    configuration: {
      category: 'general',
      rate_period: form.ratePeriod,
      min_term_months: monthsForDays(minDays),
      max_term_months: monthsForDays(maxDays),
      repayment_frequencies: [form.repaymentFrequency],
      fees,
      penalties: form.latePenalty && asNumber(form.latePenalty) > 0 ? [{ name: 'Late repayment penalty', amount: form.latePenalty, type: 'percentage' }] : [],
      eligibility: {
        duration_days: durationDays,
        min_duration_days: minDays,
        max_duration_days: maxDays,
        grace_period_days: asNumber(form.gracePeriod),
        minimum_age: form.minAge || null,
        minimum_income: form.minIncome || null,
        kyc_required: form.kycRequired,
      },
      security: { collateral_required: form.collateralRequired, guarantor_required: form.guarantorRequired, guarantor_count: form.guarantorRequired ? asNumber(form.guarantorCount) : 0 },
      approval: { credit_assessment_required: form.creditAssessmentRequired, approval_role: form.approvalRole, maker_checker: form.makerChecker },
    },
  };
};

const Field: React.FC<{ label: string; value: string; onChange: (value: string) => void; type?: string; required?: boolean; placeholder?: string }> = ({ label, value, onChange, type = 'text', required, placeholder }) => (
  <label className="flex flex-col gap-1.5 text-sm">
    <span className="font-semibold">{label}{required && <span className="text-red-600"> *</span>}</span>
    <input required={required} type={type} value={value} placeholder={placeholder} onChange={(event) => onChange(event.target.value)} className="rounded-lg border fs-input px-3 py-2.5" />
  </label>
);

export const AdminLoanProductFormPage: React.FC<{ productId?: number; edit?: boolean }> = ({ productId, edit = false }) => {
  const { navigate, pushToast } = useApp();
  const [form, setForm] = useState(defaultForm);
  const [status, setStatus] = useState('draft');
  const [savedId, setSavedId] = useState<number | undefined>(productId);
  const [loading, setLoading] = useState(Boolean(productId));
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const update = (patch: Partial<SimpleProductForm>) => setForm((current) => ({ ...current, ...patch }));
  const generatedCode = useMemo(() => slugify(form.name), [form.name]);

  useEffect(() => {
    if (!productId) return;
    fetchAdminLoanProduct(productId).then((product) => {
      setForm(productToForm(product));
      setStatus(product.status ?? 'draft');
      setLoading(false);
    }).catch(() => { setError('Unable to load this loan product.'); setLoading(false); });
  }, [productId]);

  const validate = () => {
    const min = asNumber(form.minAmount); const max = asNumber(form.maxAmount); const days = asNumber(form.durationDays);
    if (!form.name.trim()) return 'Loan product name is required.';
    if (min <= 0 || max < min) return 'Enter valid minimum and maximum loan amounts.';
    if (days <= 0 || asNumber(form.maxDurationDays) < asNumber(form.minDurationDays)) return 'Enter a valid loan duration in days.';
    if (asNumber(form.interestRate) < 0 || asNumber(form.interestRate) > 100) return 'Interest rate must be between 0 and 100 percent.';
    return '';
  };

  const save = async (publish: boolean) => {
    const validation = validate();
    if (validation) { setError(validation); return; }
    setError(''); setSaving(true);
    try {
      const payload = payloadFor({ ...form, slug: form.slug || generatedCode });
      const product = savedId ? await updateAdminLoanProduct(savedId, payload) : await createAdminLoanProduct(payload);
      setSavedId(product.id);
      let latest = product;
      if (publish) {
        if (!savedId || status === 'draft') latest = await changeAdminLoanProductStatus(product.id, 'publish');
        if (form.publicVisibility && ['draft', 'published', 'inactive'].includes(status)) latest = await changeAdminLoanProductStatus(product.id, 'activate');
      }
      setStatus(latest.status ?? status);
      pushToast(publish ? (form.publicVisibility ? 'Loan product saved and made available to customers.' : 'Loan product published and kept unavailable until activated.') : 'Loan product draft saved to the database.');
      navigate('admin', { adminSection: 'loan-product-detail', adminLoanProductId: product.id });
    } catch (requestError) {
      setError(requestError instanceof ApiError ? requestError.message : 'Unable to save this loan product.');
    } finally { setSaving(false); }
  };

  if (loading) return <div className="rounded-xl border bg-white p-8 text-sm text-slate-600">Loading saved loan product…</div>;
  return (
    <form onSubmit={(event) => { event.preventDefault(); void save(false); }} className="mx-auto flex max-w-5xl flex-col gap-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <button type="button" onClick={() => navigate('admin', { adminSection: 'loan-products' })} className="text-sm text-emerald-800 hover:underline">← Back to Loan Products</button>
          <h1 className="mt-3 font-headline text-headline-lg">{edit ? 'Edit Loan Product' : 'Create Loan Product'}</h1>
          <p className="mt-1 text-sm text-slate-600">Set up a loan product that customers can apply for.</p>
        </div>
        <div className="flex gap-2">
          <button type="button" disabled={saving} onClick={() => void save(false)} className="rounded-lg border px-4 py-2.5 text-sm font-semibold">{saving ? 'Saving…' : 'Save Draft'}</button>
          <button type="button" disabled={saving} onClick={() => void save(true)} className="rounded-lg bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white">Save &amp; Publish</button>
        </div>
      </div>
      {error && <p className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">{error}</p>}

      <section className="rounded-xl border bg-white p-6 shadow-sm">
        <h2 className="font-title text-title-lg">Product information</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <Field label="Loan product name" value={form.name} required onChange={(value) => update({ name: value, slug: form.slug || slugify(value) })} placeholder="e.g. Personal Loan" />
          <Field label="Product code" value={form.slug || generatedCode} onChange={(value) => update({ slug: value })} placeholder="Generated from product name" />
          <label className="flex flex-col gap-1.5 text-sm md:col-span-2"><span className="font-semibold">Description</span><textarea value={form.description} onChange={(event) => update({ description: event.target.value })} placeholder="Briefly describe this loan product…" className="min-h-24 rounded-lg border fs-input px-3 py-2.5" /></label>
        </div>
      </section>

      <section className="rounded-xl border bg-white p-6 shadow-sm">
        <h2 className="font-title text-title-lg">Loan terms</h2>
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <Field label="Minimum loan amount (₦)" type="number" value={form.minAmount} required onChange={(value) => update({ minAmount: value })} />
          <Field label="Maximum loan amount (₦)" type="number" value={form.maxAmount} required onChange={(value) => update({ maxAmount: value })} />
          <Field label="Interest rate (%)" type="number" value={form.interestRate} required onChange={(value) => update({ interestRate: value })} />
          <label className="flex flex-col gap-1.5 text-sm"><span className="font-semibold">Interest rate applies to</span><select value={form.ratePeriod} onChange={(event) => update({ ratePeriod: event.target.value as RatePeriod })} className="rounded-lg border fs-input px-3 py-2.5"><option value="term">Full loan duration</option><option value="monthly">Monthly</option><option value="annual">Annual</option></select></label>
          <Field label="Loan duration (days)" type="number" value={form.durationDays} required onChange={(value) => update({ durationDays: value, minDurationDays: value, maxDurationDays: value })} placeholder="e.g. 90" />
          <label className="flex flex-col gap-1.5 text-sm"><span className="font-semibold">Repayment frequency</span><select value={form.repaymentFrequency} onChange={(event) => update({ repaymentFrequency: event.target.value as RepaymentFrequency })} className="rounded-lg border fs-input px-3 py-2.5"><option value="daily">Daily</option><option value="weekly">Weekly</option><option value="monthly">Monthly</option><option value="maturity">Full repayment at maturity</option></select></label>
          <Field label="Processing fee (₦) — optional" type="number" value={form.processingFee} onChange={(value) => update({ processingFee: value })} />
          <label className="flex flex-col gap-1.5 text-sm"><span className="font-semibold">Interest calculation method</span><select value={form.interestMethod} onChange={(event) => update({ interestMethod: event.target.value as SimpleProductForm['interestMethod'] })} className="rounded-lg border fs-input px-3 py-2.5"><option value="flat">Flat interest</option><option value="reducing_balance">Reducing balance</option></select></label>
        </div>
        <p className="mt-4 rounded-lg bg-emerald-50 px-4 py-3 text-sm text-emerald-900">The product rate is the default. Authorised officers can propose a different rate for an individual application during review without changing this product.</p>
      </section>

      <section className="rounded-xl border bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-title text-title-lg">Product availability</h2><p className="mt-1 text-sm text-slate-600">A published and active product appears in the customer loan application page.</p></div><label className="flex items-center gap-2 text-sm font-semibold"><input type="checkbox" checked={form.publicVisibility} onChange={(event) => update({ publicVisibility: event.target.checked })} /> Make available upon publication</label></div>
        <button type="button" onClick={() => update({ advancedOpen: !form.advancedOpen })} className="mt-5 flex w-full items-center justify-between border-t pt-4 text-left text-sm font-semibold"><span>Advanced settings</span><span className="material-symbols-outlined text-[18px]">{form.advancedOpen ? 'expand_less' : 'expand_more'}</span></button>
        {form.advancedOpen && <div className="mt-4 grid gap-4 md:grid-cols-2"><Field label="Grace period (days)" type="number" value={form.gracePeriod} onChange={(value) => update({ gracePeriod: value })} /><Field label="Late repayment penalty (%)" type="number" value={form.latePenalty} onChange={(value) => update({ latePenalty: value })} /><Field label="Minimum customer age" type="number" value={form.minAge} onChange={(value) => update({ minAge: value })} /><Field label="Minimum monthly income (₦)" type="number" value={form.minIncome} onChange={(value) => update({ minIncome: value })} /><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.kycRequired} onChange={(event) => update({ kycRequired: event.target.checked })} /> Require completed KYC</label><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.creditAssessmentRequired} onChange={(event) => update({ creditAssessmentRequired: event.target.checked })} /> Require credit assessment</label><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.collateralRequired} onChange={(event) => update({ collateralRequired: event.target.checked })} /> Collateral required</label><label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={form.guarantorRequired} onChange={(event) => update({ guarantorRequired: event.target.checked })} /> Guarantor required</label></div>}
      </section>

      <section className="rounded-xl border bg-slate-50 p-6"><h2 className="font-title text-title-lg">Quick review</h2><div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4"><div><p className="text-xs text-slate-500">Loan range</p><p className="font-semibold">{formatNaira(asNumber(form.minAmount), 0)} – {formatNaira(asNumber(form.maxAmount), 0)}</p></div><div><p className="text-xs text-slate-500">Default interest</p><p className="font-semibold">{form.interestRate || 0}% {form.ratePeriod}</p></div><div><p className="text-xs text-slate-500">Duration</p><p className="font-semibold">{form.durationDays || 0} days</p></div><div><p className="text-xs text-slate-500">Repayment</p><p className="font-semibold">{form.repaymentFrequency}</p></div></div></section>
      <div className="flex justify-end gap-2"><button type="submit" disabled={saving} className="rounded-lg border px-5 py-2.5 text-sm font-semibold">Save Draft</button><button type="button" disabled={saving} onClick={() => void save(true)} className="rounded-lg bg-emerald-800 px-5 py-2.5 text-sm font-semibold text-white">Save &amp; Publish</button></div>
    </form>
  );
};
