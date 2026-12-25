import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import { PublicLayout } from '../components/PublicLayout';
import { fetchPublicProducts, LoanProduct } from '../lib/api';

const money = (value: string) => `₦${Number(value).toLocaleString('en-NG', { maximumFractionDigits: 0 })}`;

export const LoansOverviewPage: React.FC = () => {
  const { navigate } = useApp();
  const [products, setProducts] = useState<LoanProduct[]>([]);
  const [status, setStatus] = useState<'loading' | 'ready' | 'error'>('loading');

  useEffect(() => {
    fetchPublicProducts().then((items) => { setProducts(items); setStatus('ready'); }).catch(() => setStatus('error'));
  }, []);

  return (
    <PublicLayout activeRoute="loans" compactFooter marketingNav>
      <section className="fs-brand-panel border-b">
        <div className="max-w-7xl mx-auto px-gutter-lg py-gutter-xl flex flex-col gap-gutter-md">
          <nav aria-label="Breadcrumb" className="flex items-center gap-2 font-label text-label-sm text-[var(--color-brand-panel-muted)]">
            <button type="button" onClick={() => navigate('home')} className="hover:underline">Home</button>
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">chevron_right</span>
            <span className="text-[var(--color-brand-panel-text)]">Loans</span>
          </nav>
          <h1 className="font-display text-display-lg-mobile md:text-display-lg text-[var(--color-brand-panel-text)] max-w-2xl">Financial support when you need it.</h1>
          <p className="font-body text-body-lg text-[var(--color-brand-panel-muted)] max-w-prose">Responsible credit subject to eligibility assessment, transparent charges, and clear repayment schedules.</p>
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-gutter-lg py-section">
        {status === 'loading' && <p className="font-body text-body-md">Loading available loan products…</p>}
        {status === 'error' && <div className="rounded-md border border-error/40 bg-error-95 p-gutter-lg">Loan products are temporarily unavailable. Please try again later.</div>}
        {status === 'ready' && products.length === 0 && <div className="rounded-md border border-light-outline dark:border-dark-outline p-gutter-lg">There are no published loan products available right now.</div>}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg items-stretch">
          {products.map((product) => (
            <article key={product.id} className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md">
              <div className="flex flex-col gap-gutter-sm">
                <span className="self-start px-2.5 py-0.5 rounded-sm bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-label text-label-sm">Published product</span>
                <h2 className="font-headline text-headline-md text-light-on-surface dark:text-dark-on-surface">{product.name}</h2>
                <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">{product.description}</p>
                <div className="grid grid-cols-2 gap-gutter-sm pt-2">
                  <div><span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Amount range</span><p className="font-title text-title-md tabular-nums">{money(product.min_amount)} – {money(product.max_amount)}</p></div>
                  <div><span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Term</span><p className="font-title text-title-md">{product.term_months} months</p></div>
                </div>
                <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{product.annual_rate}% {product.interest_method} interest · {product.repayment_frequency} repayment</p>
              </div>
              <div className="flex flex-wrap gap-2 pt-gutter-sm">
                <button type="button" onClick={() => navigate('register')} className="flex-1 py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary text-center font-label text-label-lg">Apply now</button>
                <button type="button" onClick={() => navigate('calculators', { calculatorTab: 'loan' })} className="px-4 py-2.5 rounded border border-light-outline dark:border-dark-outline font-label text-label-lg">Calculator</button>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="max-w-7xl mx-auto px-gutter-lg pb-section">
        <div className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
          <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">Responsible borrowing notice</h2>
          <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">All applications are subject to identity verification, credit assessment, and institutional approval. Applicable interest rates and fees are disclosed before offer acceptance.</p>
        </div>
      </section>
    </PublicLayout>
  );
};
