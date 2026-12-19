import React from 'react';
import { useApp } from '../context/AppContext';
import { STITCH_IMAGES } from '../data/finserveData';
import { ResilientImage } from '../components/ResilientImage';

export const WelcomeScreenPage: React.FC = () => {
  const { navigate, theme, toggleTheme, activeThemeConfig, pushToast } = useApp();

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-light-background dark:bg-dark-background text-light-on-background dark:text-dark-on-background">
      {/* Left Brand & Illustration Panel (Desktop Split-Screen) */}
      <section className="hidden lg:flex lg:col-span-6 fs-brand-panel border-r p-gutter-xl flex-col justify-between relative overflow-hidden">
        <button
          type="button"
          onClick={() => navigate('home')}
          className="flex items-center gap-gutter-sm z-10 text-left"
        >
          <div className="w-10 h-10 rounded bg-white text-deep-emerald dark:bg-[var(--color-primary)] dark:text-[var(--color-primary-foreground)] flex items-center justify-center font-headline font-bold text-title-lg">
            <span>{(activeThemeConfig.branding.brandName || 'F')[0]}</span>
          </div>
          <div className="flex flex-col">
            <span className="font-headline text-title-lg text-[var(--color-brand-panel-text)] leading-none">
              {activeThemeConfig.branding.brandName}
            </span>
            <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
              {activeThemeConfig.branding.tagline}
            </span>
          </div>
        </button>

        <div className="my-auto py-gutter-xl flex flex-col gap-gutter-lg z-10 max-w-lg mx-auto">
          <div className="rounded-md overflow-hidden border border-[var(--color-brand-panel-border)] bg-[var(--color-brand-panel-elevated)]">
            <ResilientImage
              src={STITCH_IMAGES.welcomeIllustration}
              alt="Atbridge Loan digital finance cards and financial growth illustration"
              className="w-full h-72 object-cover"
              fallbackTitle="Atbridge Loan"
              fallbackIcon="credit_card"
            />
          </div>

          {/* Floating Trust Summary Card */}
          <div className="rounded-md bg-[var(--color-brand-panel-elevated)] border border-[var(--color-brand-panel-border)] p-gutter-lg flex items-center justify-between gap-gutter-md">
            <div className="flex items-center gap-gutter-md">
              <div className="w-10 h-10 rounded bg-[var(--color-brand-panel)] border border-[var(--color-brand-panel-border)] text-premium-gold flex items-center justify-center shrink-0">
                <span className="material-symbols-outlined text-[22px]" aria-hidden="true">
                  verified_user
                </span>
              </div>
              <div>
                <p className="font-title text-title-md text-[var(--color-brand-panel-text)]">
                  CBN-Aligned Microfinance &amp; Thrift
                </p>
                <p className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                  Savings, Ajo/Esusu, Loans &amp; Property Financing
                </p>
              </div>
            </div>
            <span className="font-mono text-mono-sm text-premium-gold shrink-0">
              256-BIT SSL
            </span>
          </div>
        </div>

        <footer className="flex items-center justify-between text-[var(--color-brand-panel-muted)] z-10">
          <span className="font-label text-label-sm">
            Powered by Atbridge Loan
          </span>
          <span className="font-label text-label-sm">NDIC Insured Partner Institutions</span>
        </footer>
      </section>

      {/* Right Content & Actions Panel */}
      <main className="lg:col-span-6 bg-light-surface dark:bg-dark-surface flex flex-col justify-between p-gutter-lg md:p-gutter-xl">
        {/* Top Bar */}
        <header className="flex items-center justify-between gap-gutter-md">
          <button
            type="button"
            onClick={() => navigate('home')}
            className="flex lg:hidden items-center gap-gutter-sm"
          >
            <div className="w-9 h-9 rounded bg-[var(--color-primary)] text-[var(--color-primary-foreground)] flex items-center justify-center font-headline font-bold text-title-md">
              <span>{(activeThemeConfig.branding.brandName || 'F')[0]}</span>
            </div>
            <span className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
              {activeThemeConfig.branding.brandName}
            </span>
          </button>
          <div className="hidden lg:flex items-center gap-3">
            <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Customer Portal
            </span>
            <button
              type="button"
              onClick={() => navigate('home')}
              className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container hover:underline"
            >
              Public Website
            </button>
          </div>

          <div className="flex items-center gap-gutter-sm">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Switch light or dark theme"
              className="inline-flex items-center justify-center w-10 h-10 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant transition-colors"
            >
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                {theme === 'dark' ? 'light_mode' : 'dark_mode'}
              </span>
            </button>
            <button
              type="button"
              onClick={() =>
                pushToast('Support Desk: support@atbridge.local • +234 800 ATBRIDGE', 'info')
              }
              className="inline-flex items-center gap-1.5 px-3 py-2 rounded text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-label text-label-sm transition-colors"
            >
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                help
              </span>
              <span>Help &amp; Support</span>
            </button>
          </div>
        </header>

        {/* Center Welcome Block */}
        <div className="my-auto py-gutter-xl max-w-md w-full mx-auto flex flex-col gap-gutter-lg">
          {/* Mobile Compact Visual */}
          <div className="lg:hidden rounded-md overflow-hidden border fs-brand-panel">
            <ResilientImage
              src={STITCH_IMAGES.welcomeIllustration}
              alt="Atbridge Loan digital finance illustration"
              className="w-full h-44 object-cover"
              fallbackTitle="Atbridge Loan"
              fallbackIcon="credit_card"
            />
          </div>

          <div className="flex flex-col gap-gutter-md">
            <div className="inline-flex items-center gap-2 self-start px-3 py-1 rounded-sm bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container">
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                account_balance
              </span>
              <span className="font-label text-label-sm">
                Digital Banking &amp; Cooperative Finance
              </span>
            </div>

            <h1 className="font-display text-display-lg-mobile md:text-display-lg text-light-on-surface dark:text-dark-on-surface text-balance">
              Your financial journey starts here.
            </h1>

            <p className="font-body text-body-lg text-light-on-surface-variant dark:text-dark-on-surface-variant text-pretty">
              Open a verified account in minutes. Manage your daily savings, Ajo/Esusu thrift
              contributions, personal loans, and property financing in Naira with full
              transparency.
            </p>
          </div>

          {/* Primary Action Stack */}
          <div className="flex flex-col gap-gutter-sm pt-gutter-xs">
            <button
              type="button"
              onClick={() => navigate('register')}
              className="w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg hover:opacity-95 transition-opacity"
            >
              <span>Create an Account</span>
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                arrow_forward
              </span>
            </button>

            <button
              type="button"
              onClick={() => navigate('login')}
              className="w-full inline-flex items-center justify-center gap-gutter-sm px-gutter-lg py-3 rounded border border-light-outline dark:border-dark-outline bg-light-surface dark:bg-dark-surface text-light-on-surface dark:text-dark-on-surface font-label text-label-lg hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant transition-colors"
            >
              <span>Sign In</span>
            </button>
          </div>

          {/* Feature Highlights */}
          <div className="grid grid-cols-3 gap-gutter-sm pt-gutter-md border-t border-light-outline dark:border-dark-outline">
            <div className="flex flex-col gap-1">
              <span
                className="material-symbols-outlined text-[20px] text-light-primary dark:text-dark-on-primary-container"
                aria-hidden="true"
              >
                savings
              </span>
              <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                Target Savings
              </span>
            </div>
            <div className="flex flex-col gap-1">
              <span
                className="material-symbols-outlined text-[20px] text-light-primary dark:text-dark-on-primary-container"
                aria-hidden="true"
              >
                groups
              </span>
              <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                Thrift (Ajo/Esusu)
              </span>
            </div>
            <div className="flex flex-col gap-1">
              <span
                className="material-symbols-outlined text-[20px] text-light-primary dark:text-dark-on-primary-container"
                aria-hidden="true"
              >
                real_estate_agent
              </span>
              <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                Property &amp; Loans
              </span>
            </div>
          </div>
        </div>

        {/* Footer Links */}
        <footer className="flex flex-wrap items-center justify-between gap-gutter-md pt-gutter-md border-t border-light-outline dark:border-dark-outline">
          <div className="flex items-center gap-gutter-md">
            <button
              type="button"
              onClick={() => navigate('home', { anchor: 'why-atbridge' })}
              className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant hover:text-light-primary dark:hover:text-dark-on-primary-container"
            >
              Privacy Policy
            </button>
            <button
              type="button"
              onClick={() => navigate('home', { anchor: 'insights' })}
              className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant hover:text-light-primary dark:hover:text-dark-on-primary-container"
            >
              Terms and Conditions
            </button>
          </div>
          <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            © 2026 Atbridge Loan
          </span>
        </footer>
      </main>
    </div>
  );
};

