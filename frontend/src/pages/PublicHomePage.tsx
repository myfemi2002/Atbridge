import React, { useState } from 'react';
import { useEffect, useRef } from 'react';
import { useApp } from '../context/AppContext';
import { PROPERTY_LISTINGS, formatNaira } from '../data/finserveData';
import { PublicLayout } from '../components/PublicLayout';
import { ResilientImage } from '../components/ResilientImage';
import { fetchPublicProducts, LoanProduct, submitContactForm } from '../lib/api';
import { usePremiumHomeAnimations } from '../lib/premiumMotion';

export const PublicHomePage: React.FC = () => {
  const { navigate, balance, savingsGoals, loans, pushToast } = useApp();
  const [contactOpen, setContactOpen] = useState(false);
  const [contactForm, setContactForm] = useState({ name: '', phone: '', message: '' });
  const [loanProducts, setLoanProducts] = useState<LoanProduct[]>([]);
  const [loanProductsLoading, setLoanProductsLoading] = useState(true);
  const pageRef = useRef<HTMLDivElement | null>(null);
  usePremiumHomeAnimations(pageRef);

  useEffect(() => {
    let active = true;
    fetchPublicProducts()
      .then((products) => { if (active) setLoanProducts(products); })
      .catch(() => { if (active) setLoanProducts([]); })
      .finally(() => { if (active) setLoanProductsLoading(false); });
    return () => { active = false; };
  }, []);

  const totalSavings = savingsGoals.reduce((acc, g) => acc + g.saved, 0);
  const primaryLoan = loans[0];

  const handleContactSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!contactForm.name.trim() || !contactForm.message.trim()) return;
    try {
      await submitContactForm(contactForm);
      pushToast('Message sent to the Atbridge Loan team. An advisor will call you shortly.');
      setContactForm({ name: '', phone: '', message: '' });
      setContactOpen(false);
    } catch {
      pushToast('We could not submit your message. Please try again.', 'warning');
    }
  };

  return (
    <PublicLayout activeRoute="home" marketingNav>
      <div ref={pageRef}>
      {/* Section 1: Hero Section */}
      <section className="premium-home-hero bg-light-surface dark:bg-dark-surface border-b border-light-outline dark:border-dark-outline">
        <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-gutter-lg lg:py-20 grid grid-cols-1 lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-6 flex flex-col gap-gutter-md lg:gap-gutter-lg">
            <div data-animate="hero-badge" className="inline-flex items-center gap-2 self-start px-3 py-1 rounded-sm bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container">
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                verified_user
              </span>
              <span className="font-label text-label-sm">
                Built for Cooperatives, Microfinance &amp; Individuals
              </span>
            </div>

            <h1 data-animate="hero-heading" className="font-display text-display-lg-mobile md:text-display-lg text-light-on-surface dark:text-dark-on-surface text-balance max-w-xl">
              Financial support for your next step.
            </h1>

            <p data-animate="hero-description" className="font-body text-body-md md:text-body-lg text-light-on-surface-variant dark:text-dark-on-surface-variant max-w-prose text-pretty">
              Find a loan that fits your needs. Apply online, track your application and manage
              repayments in one place.
            </p>

            <div data-animate="hero-actions" className="flex flex-wrap items-center gap-gutter-md">
              <button
                type="button"
                onClick={() => navigate('register')}
                data-premium-hover
                className="inline-flex items-center gap-2 px-gutter-lg py-3 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg hover:opacity-95 whitespace-nowrap"
              >
                <span>Apply for a loan</span>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  arrow_forward
                </span>
              </button>
              <button
                type="button"
                onClick={() => navigate('loans')}
                data-premium-hover
                className="inline-flex items-center gap-2 px-gutter-lg py-3 rounded border border-light-outline dark:border-dark-outline bg-light-surface dark:bg-dark-surface text-light-on-surface dark:text-dark-on-surface font-label text-label-lg hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
              >
                <span>Explore loans</span>
              </button>
            </div>

            <div data-animate="hero-stats" className="grid grid-cols-3 gap-gutter-md pt-gutter-md border-t border-light-outline dark:border-dark-outline">
              <div>
                <p className="font-headline text-title-md text-light-on-surface dark:text-dark-on-surface">
                  Online
                </p>
                <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Apply from anywhere
                </span>
              </div>
              <div>
                <p className="font-headline text-title-md text-light-on-surface dark:text-dark-on-surface">
                  Clear
                </p>
                <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Terms before acceptance
                </span>
              </div>
              <div>
                <p className="font-headline text-title-md text-light-on-surface dark:text-dark-on-surface">
                  Secure
                </p>
                <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Customer portal
                </span>
              </div>
            </div>
          </div>

          {/* Right Hero Visual Composition */}
          <div className="lg:col-span-6 flex flex-col gap-gutter-md">
            <div data-animate="financial-panel" className="relative overflow-hidden rounded-2xl border border-light-outline dark:border-dark-outline bg-slate-100 dark:bg-dark-surface shadow-sm">
              <img
                src="/assets/atbridge-hero-entrepreneur.png"
                alt="Nigerian entrepreneur reviewing her finances on a laptop"
                className="h-72 w-full object-cover sm:h-96 lg:h-[480px]"
                loading="eager"
              />
              <div className="absolute left-4 top-6 w-56 rounded-xl bg-white/95 p-4 shadow-xl backdrop-blur-sm sm:left-8 sm:top-12">
                <div className="flex items-start gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700"><span className="material-symbols-outlined" aria-hidden="true">description</span></span>
                  <div><p className="font-title text-title-md text-slate-950">Loan application</p><p className="font-body text-body-sm text-slate-500">Track your progress</p></div>
                </div>
                <div className="mt-3 h-1.5 rounded-full bg-slate-200"><div className="h-full w-3/5 rounded-full bg-emerald-500" /></div>
              </div>
              <div className="absolute bottom-6 right-4 w-60 rounded-xl bg-white/95 p-4 shadow-xl backdrop-blur-sm sm:bottom-10 sm:right-8">
                <div className="flex items-start gap-3">
                  <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700"><span className="material-symbols-outlined" aria-hidden="true">calendar_month</span></span>
                  <div><p className="font-title text-title-md text-slate-950">Repayment schedule</p><p className="font-body text-body-sm text-slate-500">Plan with confidence</p></div>
                </div>
                <div className="mt-4 flex h-9 items-end gap-1.5" aria-hidden="true">{[10, 15, 20, 25, 32, 40].map((height) => <span key={height} className="flex-1 rounded-t bg-emerald-500" style={{ height: `${height}px` }} />)}</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Section 2: Live loan products */}
      <section id="loan-products" className="bg-slate-50/70 dark:bg-dark-background border-b border-light-outline dark:border-dark-outline">
        <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-section flex flex-col gap-gutter-lg">
          <div data-animate="public-section-heading" className="max-w-2xl">
            <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">LOAN PRODUCTS</span>
            <h2 className="font-headline text-headline-lg text-light-on-background dark:text-dark-on-background mt-1">Find the right loan for you</h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-2">
              Flexible loan options designed to support your personal goals, business growth and education needs.
            </p>
          </div>

          {loanProductsLoading ? (
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Loading available loan products…</p>
          ) : loanProducts.length ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-md items-stretch">
              {loanProducts.slice(0, 3).map((product) => {
                const minAmount = Number(product.min_amount || 0).toLocaleString('en-NG', { maximumFractionDigits: 0 });
                const maxAmount = Number(product.max_amount || 0).toLocaleString('en-NG', { maximumFractionDigits: 0 });
                const duration = product.min_term_days && product.max_term_days
                  ? `${product.min_term_days}–${product.max_term_days} days`
                  : `${product.term_months} ${product.term_months === 1 ? 'month' : 'months'}`;

                return (
                  <article key={product.id} data-animate="property-card" data-premium-hover className="rounded-2xl bg-white dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md shadow-sm">
                    <div className="flex items-start justify-between gap-3">
                      <span className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700 dark:bg-dark-primary-container dark:text-dark-on-primary-container">
                        <span className="material-symbols-outlined" aria-hidden="true">account_balance_wallet</span>
                      </span>
                      <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">Available</span>
                    </div>
                    <div>
                      <h3 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">{product.name}</h3>
                      <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant mt-1 min-h-10">{product.description || 'A flexible loan product for your next financial goal.'}</p>
                    </div>
                    <div className="border-t border-light-outline dark:border-dark-outline pt-3 grid grid-cols-2 gap-3 font-label text-label-sm">
                      <div><span className="block text-light-on-surface-variant dark:text-dark-on-surface-variant">Available amount</span><strong className="block text-light-on-surface dark:text-dark-on-surface mt-1">₦{minAmount} – ₦{maxAmount}</strong></div>
                      <div><span className="block text-light-on-surface-variant dark:text-dark-on-surface-variant">Interest rate</span><strong className="block text-light-on-surface dark:text-dark-on-surface mt-1">{product.annual_rate}% {product.rate_period || 'annual'}</strong></div>
                      <div><span className="block text-light-on-surface-variant dark:text-dark-on-surface-variant">Duration</span><strong className="block text-light-on-surface dark:text-dark-on-surface mt-1">{duration}</strong></div>
                      <div><span className="block text-light-on-surface-variant dark:text-dark-on-surface-variant">Repayment</span><strong className="block text-light-on-surface dark:text-dark-on-surface mt-1 capitalize">{product.repayment_frequency || 'Flexible'}</strong></div>
                    </div>
                    <button type="button" onClick={() => navigate('register')} data-premium-hover className="mt-auto inline-flex items-center justify-center gap-2 rounded-lg bg-light-primary dark:bg-dark-primary px-4 py-3 font-label text-label-lg text-light-on-primary dark:text-dark-on-primary">
                      Apply now <span className="material-symbols-outlined text-[18px]" aria-hidden="true">arrow_forward</span>
                    </button>
                  </article>
                );
              })}
            </div>
          ) : (
            <div className="rounded-2xl border border-dashed border-light-outline dark:border-dark-outline bg-white/70 dark:bg-dark-surface p-gutter-lg">
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Loan products will appear here as soon as they are published.</p>
            </div>
          )}
        </div>
      </section>

      {/* Section 3: Financial Services Overview */}
      <section
        id="services"
        className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-section flex flex-col gap-gutter-lg"
      >
        <div data-animate="services-heading" className="max-w-2xl">
          <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
            OUR SERVICES
          </span>
          <h2 className="font-headline text-headline-lg text-light-on-background dark:text-dark-on-background mt-1">
            Everything you need to grow financially.
          </h2>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-gutter-md items-stretch">
          <button
            type="button"
            onClick={() => navigate('savings')}
            data-animate="service-card"
            data-premium-hover
            className="text-left rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors duration-state-change"
          >
            <div className="flex flex-col gap-gutter-sm">
              <div className="w-10 h-10 rounded bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  savings
                </span>
              </div>
              <h3 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Personal Savings
              </h3>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Build disciplined reserves with Regular, Target, and Fixed Naira savings plans.
              </p>
            </div>
            <span className="inline-flex items-center gap-1 font-label text-label-lg text-light-primary dark:text-dark-on-primary-container">
              Learn More{' '}
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                arrow_forward
              </span>
            </span>
          </button>

          <button
            type="button"
            onClick={() => navigate('home', { anchor: 'thrift' })}
            data-animate="service-card"
            data-premium-hover
            className="text-left rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors duration-state-change"
          >
            <div className="flex flex-col gap-gutter-sm">
              <div className="w-10 h-10 rounded bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  groups
                </span>
              </div>
              <h3 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Thrift Contributions
              </h3>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Modern digital Ajo &amp; Esusu contributions with automated daily, weekly, or monthly
                schedules.
              </p>
            </div>
            <span className="inline-flex items-center gap-1 font-label text-label-lg text-light-primary dark:text-dark-on-primary-container">
              Learn More{' '}
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                arrow_forward
              </span>
            </span>
          </button>

          <button
            type="button"
            onClick={() => navigate('loans', { anchor: 'personal' })}
            data-animate="service-card"
            data-premium-hover
            className="text-left rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors duration-state-change"
          >
            <div className="flex flex-col gap-gutter-sm">
              <div className="w-10 h-10 rounded bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  request_quote
                </span>
              </div>
              <h3 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Personal Loans
              </h3>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Structured personal credit with transparent repayment schedules and clear terms.
              </p>
            </div>
            <span className="inline-flex items-center gap-1 font-label text-label-lg text-light-primary dark:text-dark-on-primary-container">
              Learn More{' '}
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                arrow_forward
              </span>
            </span>
          </button>

          <button
            type="button"
            onClick={() => navigate('loans', { anchor: 'business' })}
            data-animate="service-card"
            data-premium-hover
            className="text-left rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors duration-state-change"
          >
            <div className="flex flex-col gap-gutter-sm">
              <div className="w-10 h-10 rounded bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  storefront
                </span>
              </div>
              <h3 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Business Loans
              </h3>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Working capital and equipment financing designed for Nigerian SMEs and cooperatives.
              </p>
            </div>
            <span className="inline-flex items-center gap-1 font-label text-label-lg text-light-primary dark:text-dark-on-primary-container">
              Learn More{' '}
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                arrow_forward
              </span>
            </span>
          </button>

          <button
            type="button"
            onClick={() => navigate('property')}
            data-animate="service-card"
            data-premium-hover
            className="text-left rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors duration-state-change"
          >
            <div className="flex flex-col gap-gutter-sm">
              <div className="w-10 h-10 rounded bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  home_work
                </span>
              </div>
              <h3 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Property Financing
              </h3>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Structured instalment plans for residential and commercial property acquisition.
              </p>
            </div>
            <span className="inline-flex items-center gap-1 font-label text-label-lg text-light-primary dark:text-dark-on-primary-container">
              Learn More{' '}
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                arrow_forward
              </span>
            </span>
          </button>

          <button
            type="button"
            onClick={() => navigate('dashboard')}
            data-animate="service-card"
            data-premium-hover
            className="text-left rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors duration-state-change"
          >
            <div className="flex flex-col gap-gutter-sm">
              <div className="w-10 h-10 rounded bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container flex items-center justify-center">
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  account_balance
                </span>
              </div>
              <h3 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Digital Financial Accounts
              </h3>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Instant NIP transfers, bill payments, downloadable statements, and PIN-protected
                security.
              </p>
            </div>
            <span className="inline-flex items-center gap-1 font-label text-label-lg text-light-primary dark:text-dark-on-primary-container">
              Learn More{' '}
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                arrow_forward
              </span>
            </span>
          </button>
        </div>
      </section>

      {/* Section 3: Interactive Banking Experience */}
      <section className="bg-light-surface dark:bg-dark-surface border-y border-light-outline dark:border-dark-outline">
        <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-section grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl items-center">
          <div data-animate="dashboard-copy" className="lg:col-span-5 flex flex-col gap-gutter-md">
            <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
              UNIFIED DASHBOARD
            </span>
            <h2 className="font-headline text-headline-lg text-light-on-surface dark:text-dark-on-surface">
              Your finances, all in one place.
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Track your Naira account balance, savings milestones, Ajo/Esusu contribution calendar,
              and loan repayments in real time from web or mobile.
            </p>
            <div className="pt-gutter-xs flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => navigate('dashboard')}
                className="inline-flex items-center gap-2 px-gutter-lg py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg hover:opacity-95 whitespace-nowrap"
              >
                <span>Explore Atbridge Loan</span>
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  open_in_new
                </span>
              </button>
              <button
                type="button"
              onClick={() => navigate('adminLogin')}
                className="inline-flex items-center gap-2 px-gutter-md py-2.5 rounded border border-light-outline dark:border-dark-outline text-light-on-surface dark:text-dark-on-surface font-label text-label-lg hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
              >
                <span>Admin Portal</span>
              </button>
            </div>
          </div>

          <div data-animate="dashboard-panel" className="lg:col-span-7 rounded-md bg-light-background dark:bg-dark-background border border-light-outline dark:border-dark-outline p-gutter-lg grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <div className="rounded fs-brand-panel border p-gutter-md flex flex-col gap-2 sm:col-span-2">
              <div className="flex items-center justify-between">
                <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                  Demo Account • 0123456789
                </span>
                <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-sm bg-[var(--color-brand-panel-elevated)] border border-[var(--color-brand-panel-border)] text-premium-gold font-label text-label-sm">
                  <span className="material-symbols-outlined text-[12px]" aria-hidden="true">
                    check_circle
                  </span>
                  Active
                </span>
              </div>
              <p className="font-headline text-headline-lg text-[var(--color-brand-panel-text)] tabular-nums">
                {formatNaira(balance)}
              </p>
            </div>
            <div className="rounded fs-card border p-gutter-md">
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Savings Progress
              </span>
              <p className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface tabular-nums mt-1">
                {formatNaira(totalSavings)}
              </p>
              <div className="w-full h-1.5 rounded-full bg-light-surface-variant dark:bg-dark-surface-variant mt-2">
                <div className="h-full bg-[var(--color-primary)] rounded-full" style={{ width: '72%' }} />
              </div>
            </div>
            <div className="rounded bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md">
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Loan Repayment
              </span>
              <p className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface tabular-nums mt-1">
                {primaryLoan
                  ? `${formatNaira(primaryLoan.paidAmount, 0)} / ${formatNaira(primaryLoan.totalRepayable, 0)}`
                  : '₦50,000 / ₦150,000'}
              </p>
              <div className="w-full h-1.5 rounded-full bg-light-surface-variant dark:bg-dark-surface-variant mt-2">
                <div
                  className="h-full bg-info rounded-full"
                  style={{
                    width: primaryLoan
                      ? `${Math.min(100, Math.round((primaryLoan.paidAmount / primaryLoan.totalRepayable) * 100))}%`
                      : '33%',
                  }}
                />
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Section 4: How Atbridge Works */}
      <section
        id="how-it-works"
        className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-section flex flex-col gap-gutter-lg"
      >
        <div className="flex flex-wrap items-end justify-between gap-gutter-md">
          <div data-animate="how-heading">
            <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
              SIMPLE ONBOARDING
            </span>
            <h2 className="font-headline text-headline-lg text-light-on-background dark:text-dark-on-background mt-1">
              How Atbridge Loan works
            </h2>
          </div>
          <button
            type="button"
            onClick={() => navigate('register')}
            className="inline-flex items-center gap-2 px-gutter-md py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg whitespace-nowrap"
          >
            Create Your Account
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter-md items-stretch">
          <div data-animate="how-card" data-premium-hover className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
            <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container">
              Step 1
            </span>
            <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
              Create your account
            </h3>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Enter your personal details and +234 phone number in under two minutes.
            </p>
          </div>
          <div data-animate="how-card" data-premium-hover className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
            <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container">
              Step 2
            </span>
            <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
              Complete your profile
            </h3>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Add the information needed to understand your goals and assess your application.
            </p>
          </div>
          <div data-animate="how-card" data-premium-hover className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
            <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container">
              Step 3
            </span>
            <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
              Select a loan product
            </h3>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Compare available products, terms and repayment options before you apply.
            </p>
          </div>
          <div data-animate="how-card" data-premium-hover className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
            <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container">
              Step 4
            </span>
            <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
              Submit your application
            </h3>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Tell us what you need the facility for and send your completed application for review.
            </p>
          </div>
          <div data-animate="how-card" data-premium-hover className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
            <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container">Step 5</span>
            <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">Application review and approval</h3>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Our team reviews your application and communicates the outcome through your account.</p>
          </div>
          <div data-animate="how-card" data-premium-hover className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
            <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container">Step 6</span>
            <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">Review and accept your offer letter</h3>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Review the approved terms carefully, then accept your offer when you are ready.</p>
          </div>
          <div data-animate="how-card" data-premium-hover className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
            <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container">Step 7</span>
            <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">Receive funds after disbursement</h3>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Once required conditions are complete, approved funds are disbursed according to the offer.</p>
          </div>
          <div data-animate="how-card" data-premium-hover className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-2">
            <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container">Step 8</span>
            <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">Manage repayments</h3>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Track your repayment schedule and account activity from the customer portal.</p>
          </div>
        </div>
      </section>

      {/* Section: Thrift (Ajo / Esusu) & Why Atbridge Loan */}
      <section
        id="thrift"
        className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg pb-section grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg"
      >
        <div className="lg:col-span-6 rounded-md fs-brand-panel border p-gutter-xl flex flex-col justify-between gap-gutter-md">
          <div className="flex flex-col gap-2">
            <span className="font-label text-label-sm text-premium-gold">
              DIGITAL AJO &amp; ESUSU
            </span>
            <h2 className="font-headline text-headline-md text-[var(--color-brand-panel-text)]">
              Structured Thrift Contributions with Zero Guesswork
            </h2>
            <p className="font-body text-body-md text-[var(--color-brand-panel-muted)]">
              Automate daily, weekly, or monthly thrift slots with transparent payout calendars,
              cooperative ledger tracking, and instant NIP settlement upon cycle maturity.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              type="button"
              onClick={() => navigate('calculators', { calculatorTab: 'thrift' })}
              className="px-4 py-2.5 rounded bg-white text-deep-emerald dark:bg-[var(--color-primary)] dark:text-[var(--color-primary-foreground)] font-label text-label-lg hover:opacity-95"
            >
              Calculate Thrift Payout
            </button>
            <button
              type="button"
              onClick={() => navigate('dashboard', { customerSection: 'thrift' })}
              className="px-4 py-2.5 rounded border border-[var(--color-brand-panel-border)] text-[var(--color-brand-panel-text)] font-label text-label-lg hover:bg-[var(--color-brand-panel-elevated)]"
            >
              Open Thrift Calendar
            </button>
          </div>
        </div>

        <div
          id="why-atbridge"
          className="lg:col-span-6 rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-xl flex flex-col justify-between gap-gutter-md"
        >
          <div className="flex flex-col gap-2">
            <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
              WHY CHOOSE ATBRIDGE LOAN
            </span>
            <h2 className="font-headline text-headline-md text-light-on-surface dark:text-dark-on-surface">
              Built for Nigerian Cooperatives &amp; Microfinance
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Atbridge Loan pairs responsible KYC review
              with bank-grade transaction PIN protection and transparent Naira reporting.
            </p>
          </div>
          <div className="grid grid-cols-3 gap-gutter-sm pt-gutter-sm border-t border-light-outline dark:border-dark-outline">
            <div>
              <p className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface tabular-nums">
                256-Bit
              </p>
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Encrypted Sessions
              </span>
            </div>
            <div>
              <p className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface tabular-nums">
                6-Digit PIN
              </p>
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Transfer Security
              </span>
            </div>
            <div>
              <p className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface tabular-nums">
                6 Branches
              </p>
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Lagos &amp; Abuja
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* Section 8: Property Financing Showcase */}
      <section className="bg-light-surface dark:bg-dark-surface border-y border-light-outline dark:border-dark-outline">
        <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-section flex flex-col gap-gutter-lg">
          <div data-animate="public-section-heading" className="flex flex-wrap items-end justify-between gap-gutter-md">
            <div>
              <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
                DEMONSTRATION LISTINGS
              </span>
              <h2 className="font-headline text-headline-lg text-light-on-surface dark:text-dark-on-surface mt-1">
                Property Financing
              </h2>
            </div>
            <button
              type="button"
              onClick={() => navigate('property')}
              className="inline-flex items-center gap-2 px-4 py-2 rounded border border-light-outline dark:border-dark-outline font-label text-label-lg text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
            >
              Explore Properties
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
            {PROPERTY_LISTINGS.map((prop) => (
              <article
                key={prop.id}
                data-animate="property-card"
                data-premium-hover
                className="rounded-md bg-light-background dark:bg-dark-background border border-light-outline dark:border-dark-outline overflow-hidden flex flex-col"
              >
                <ResilientImage
                  src={prop.imageUrl}
                  alt={prop.title}
                  className="w-full h-56 object-cover"
                  fallbackTitle={prop.title}
                  fallbackIcon="home_work"
                />
                <div className="p-gutter-lg flex flex-col gap-gutter-sm">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="font-title text-title-lg text-light-on-surface dark:text-dark-on-surface">
                      {prop.id === 'prop-1'
                        ? 'Lekki Palmview Terrace (Demo)'
                        : 'Wuse II Commercial Plaza (Demo)'}
                    </h3>
                    <span
                      className={`px-2 py-0.5 rounded-sm font-label text-label-sm ${
                        prop.type === 'Residential'
                          ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container'
                          : 'bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95'
                      }`}
                    >
                      {prop.type}
                    </span>
                  </div>
                  <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {prop.location} • {prop.summary}
                  </p>
                  <div className="flex items-center justify-between pt-gutter-sm border-t border-light-outline dark:border-dark-outline">
                    <span className="font-headline text-headline-md text-light-on-surface dark:text-dark-on-surface tabular-nums">
                      {formatNaira(prop.price, 0)}
                    </span>
                    <button
                      type="button"
                      onClick={() => navigate('property')}
                      className="font-label text-label-lg text-light-primary dark:text-dark-on-primary-container hover:underline"
                    >
                      View Details
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </div>
      </section>

      {/* Section 10 & 12: Calculators Preview + FAQ Accordion */}
      <section
        id="insights"
        className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-section grid grid-cols-1 lg:grid-cols-12 gap-gutter-xl"
      >
        <div className="lg:col-span-5 flex flex-col gap-gutter-md">
          <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
            PLANNING TOOLS
          </span>
          <h2 className="font-headline text-headline-lg text-light-on-background dark:text-dark-on-background">
            Financial Calculators
          </h2>
          <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Estimate your savings maturity, loan repayments, thrift contributions, or property
            instalments before you apply.
          </p>
          <div className="grid grid-cols-2 gap-gutter-sm">
            <button
              type="button"
              onClick={() => navigate('calculators', { calculatorTab: 'savings' })}
              className="text-left rounded bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors"
            >
              <span className="font-label text-label-lg text-light-on-surface dark:text-dark-on-surface">
                Savings Calculator
              </span>
            </button>
            <button
              type="button"
              onClick={() => navigate('calculators', { calculatorTab: 'loan' })}
              className="text-left rounded bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors"
            >
              <span className="font-label text-label-lg text-light-on-surface dark:text-dark-on-surface">
                Loan Calculator
              </span>
            </button>
            <button
              type="button"
              onClick={() => navigate('calculators', { calculatorTab: 'thrift' })}
              className="text-left rounded bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors"
            >
              <span className="font-label text-label-lg text-light-on-surface dark:text-dark-on-surface">
                Thrift Calculator
              </span>
            </button>
            <button
              type="button"
              onClick={() => navigate('calculators', { calculatorTab: 'property' })}
              className="text-left rounded bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md hover:border-light-primary dark:hover:border-dark-primary transition-colors"
            >
              <span className="font-label text-label-lg text-light-on-surface dark:text-dark-on-surface">
                Property Calculator
              </span>
            </button>
          </div>
        </div>

        <div className="lg:col-span-7 flex flex-col gap-gutter-md">
          <h2 className="font-headline text-headline-lg text-light-on-background dark:text-dark-on-background">
            Frequently Asked Questions
          </h2>
          <div className="flex flex-col gap-gutter-sm">
            <details
              open
              className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md"
            >
              <summary className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface cursor-pointer">
                How do I create an Atbridge Loan account?
              </summary>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-2">
                Click Get Started, enter your legal name, gender, date of birth, and +234 phone
                number, then complete NIN and passport verification.
              </p>
            </details>
            <details className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md">
              <summary className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface cursor-pointer">
                How do Ajo and Esusu thrift contributions work?
              </summary>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-2">
                Choose a daily, weekly, or monthly contribution schedule and track every contribution
                on your digital calendar until payout maturity.
              </p>
            </details>
            <details className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md">
              <summary className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface cursor-pointer">
                How are my account and transactions protected?
              </summary>
              <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-2">
                Atbridge Loan uses password-based sign-in, secure session controls and clear KYC
                status updates. KYC verification is separate from account authentication.
              </p>
            </details>
          </div>
        </div>
      </section>

      {/* Section 14: Final CTA */}
      <section className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg pb-section">
        <div className="rounded-md fs-brand-panel border p-gutter-xl flex flex-col lg:flex-row items-start lg:items-center justify-between gap-gutter-lg">
          <div className="max-w-xl flex flex-col gap-2">
            <h2 className="font-headline text-headline-lg text-[var(--color-brand-panel-text)]">
              Take the next step towards your financial goals.
            </h2>
            <p className="font-body text-body-lg text-[var(--color-brand-panel-muted)]">
              Start your journey with Atbridge Loan today.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-gutter-md">
            <button
              type="button"
              onClick={() => navigate('register')}
              className="px-gutter-lg py-3 rounded bg-white text-deep-emerald dark:bg-[var(--color-primary)] dark:text-[var(--color-primary-foreground)] font-label text-label-lg hover:opacity-95 whitespace-nowrap"
            >
              Create Your Account
            </button>
            <button
              type="button"
              onClick={() => setContactOpen(true)}
              className="px-gutter-lg py-3 rounded border border-[var(--color-brand-panel-border)] text-[var(--color-brand-panel-text)] font-label text-label-lg hover:bg-[var(--color-brand-panel-elevated)] whitespace-nowrap"
            >
              Contact Our Team
            </button>
          </div>
        </div>
      </section>

      {/* Contact Our Team Modal */}
      {contactOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Contact Atbridge Loan Team"
          className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-gutter-md"
        >
          <div className="w-full max-w-md rounded-md fs-modal border p-gutter-lg flex flex-col gap-gutter-md shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Contact Our Team
              </h3>
              <button
                type="button"
                onClick={() => setContactOpen(false)}
                aria-label="Close contact dialog"
                className="w-8 h-8 rounded border border-light-outline dark:border-dark-outline flex items-center justify-center"
              >
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                  close
                </span>
              </button>
            </div>
            <form onSubmit={handleContactSubmit} className="flex flex-col gap-gutter-sm">
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-sm">Full Name</span>
                <input
                  type="text"
                  required
                  value={contactForm.name}
                  onChange={(e) => setContactForm((p) => ({ ...p, name: e.target.value }))}
                  placeholder="e.g. Adebayo Ogunleye"
                  className="rounded border fs-input px-3 py-2 font-body text-body-md"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-sm">Phone Number (+234)</span>
                <input
                  type="tel"
                  value={contactForm.phone}
                  onChange={(e) => setContactForm((p) => ({ ...p, phone: e.target.value }))}
                  placeholder="803 419 8820"
                  className="rounded border fs-input px-3 py-2 font-mono text-mono-md"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-sm">How can we help?</span>
                <textarea
                  rows={3}
                  required
                  value={contactForm.message}
                  onChange={(e) => setContactForm((p) => ({ ...p, message: e.target.value }))}
                  placeholder="Savings, cooperative thrift, loans, or property financing..."
                  className="rounded border fs-input px-3 py-2 font-body text-body-md"
                />
              </label>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setContactOpen(false)}
                  className="px-4 py-2 rounded border fs-btn-secondary font-label text-label-lg"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded fs-btn-primary font-label text-label-lg"
                >
                  Send Message
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
      </div>
    </PublicLayout>
  );
};

