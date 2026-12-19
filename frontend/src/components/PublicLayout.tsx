import React, { useState } from 'react';
import { useRef } from 'react';
import { useApp } from '../context/AppContext';
import { AppRoute } from '../types';
import { usePublicShellAnimations } from '../lib/premiumMotion';

interface PublicLayoutProps {
  children: React.ReactNode;
  activeRoute: AppRoute;
  compactFooter?: boolean;
  marketingNav?: boolean;
}

export const PublicLayout: React.FC<PublicLayoutProps> = ({
  children,
  activeRoute,
  compactFooter = false,
  marketingNav = false,
}) => {
  const { navigate, theme, toggleTheme, activeThemeConfig } = useApp();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const shellRef = useRef<HTMLDivElement | null>(null);
  usePublicShellAnimations(shellRef, mobileMenuOpen);

  const brand = activeThemeConfig.branding;
  const logoRadiusClass =
    brand.logoShape === 'circle'
      ? 'rounded-full'
      : brand.logoShape === 'square'
      ? 'rounded-sm'
      : 'rounded';

  const navLinkClass = (isActive: boolean) =>
    isActive
      ? 'px-3 py-2 rounded bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-label text-label-sm whitespace-nowrap shrink-0'
      : 'px-3 py-2 rounded text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-label text-label-sm whitespace-nowrap shrink-0 transition-colors duration-state-change';

  const handleMobileNav = (route: AppRoute, anchor?: string) => {
    setMobileMenuOpen(false);
    navigate(route, { anchor });
  };

  return (
    <div ref={shellRef} className="min-h-screen flex flex-col bg-light-background dark:bg-dark-background text-light-on-background dark:text-dark-on-background">
      {/* Sticky Global Public Header */}
      <header data-public-header className="sticky top-0 z-40 fs-header border-b">
        <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg h-14 lg:h-16 flex items-center justify-between gap-gutter-md">
          {/* Left: Logo + Brand */}
          <button
            type="button"
            onClick={() => navigate('home')}
            className="flex items-center gap-gutter-sm shrink-0 text-left cursor-pointer"
          >
            <div
              className={`w-8 h-8 lg:w-9 lg:h-9 ${logoRadiusClass} fs-btn-primary flex items-center justify-center font-headline text-title-md`}
            >
              <span>{brand.logoInitial}</span>
            </div>
            <span className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface whitespace-nowrap">
              {brand.brandName}
            </span>
          </button>

          {/* Center: focused marketing navigation on the homepage */}
          {marketingNav && (
            <nav aria-label="Marketing Navigation" className="hidden lg:flex items-center gap-2">
              <button type="button" onClick={() => navigate('home')} className={navLinkClass(activeRoute === 'home')}>Home</button>
              <div className="relative group">
                <button type="button" onClick={() => navigate('loans')} className={`inline-flex items-center gap-1 ${navLinkClass(activeRoute === 'loans')}`}>
                  Loan Products
                  <span className="material-symbols-outlined text-[16px]" aria-hidden="true">expand_more</span>
                </button>
                <div className="public-dropdown absolute left-0 top-full pt-1 w-52 z-50">
                  <div className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-2 shadow-sm flex flex-col gap-0.5 text-left">
                    <button type="button" onClick={() => navigate('loans')} className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md">Available loans</button>
                    <button type="button" onClick={() => navigate('calculators', { calculatorTab: 'loan' })} className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md">Loan calculator</button>
                  </div>
                </div>
              </div>
              <button type="button" onClick={() => navigate('home', { anchor: 'how-it-works' })} className="px-3 py-2 rounded text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-label text-label-sm whitespace-nowrap">How It Works</button>
              <button type="button" onClick={() => navigate('home', { anchor: 'insights' })} className="px-3 py-2 rounded text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-label text-label-sm whitespace-nowrap">FAQs</button>
            </nav>
          )}

          {/* Center: full public navigation on inner pages */}
          <nav aria-label="Main Public Navigation" className={`${marketingNav ? 'hidden' : 'hidden lg:flex'} items-center gap-1`}>
            <button
              type="button"
              onClick={() => navigate('home')}
              className={navLinkClass(activeRoute === 'home')}
            >
              Home
            </button>

            <div className="relative group">
              <button
                type="button"
                onClick={() => navigate('home', { anchor: 'why-atbridge' })}
                className="inline-flex items-center gap-1 px-3 py-2 rounded text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-label text-label-sm whitespace-nowrap shrink-0"
              >
                <span>About Us</span>
                <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                  expand_more
                </span>
              </button>
              <div className="public-dropdown absolute left-0 top-full pt-1 w-52 z-50">
                <div className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-2 shadow-sm flex flex-col gap-0.5 text-left">
                  <button
                    type="button"
                    onClick={() => navigate('home', { anchor: 'why-atbridge' })}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    Company Overview
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('home', { anchor: 'how-it-works' })}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    How Atbridge Works
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('home', { anchor: 'why-atbridge' })}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    Why Choose Atbridge
                  </button>
                </div>
              </div>
            </div>

            <div className="relative group">
              <button
                type="button"
                onClick={() => navigate('savings')}
                className={`inline-flex items-center gap-1 ${navLinkClass(activeRoute === 'savings')}`}
              >
                <span>Savings</span>
                <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                  expand_more
                </span>
              </button>
              <div className="public-dropdown absolute left-0 top-full pt-1 w-52 z-50">
                <div className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-2 shadow-sm flex flex-col gap-0.5 text-left">
                  <button
                    type="button"
                    onClick={() => navigate('savings')}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    Savings Overview
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('savings', { anchor: 'regular' })}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    Regular &amp; Target Savings
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('savings', { anchor: 'fixed' })}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    Fixed Savings
                  </button>
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => navigate('home', { anchor: 'thrift' })}
              className="px-3 py-2 rounded text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-label text-label-sm whitespace-nowrap shrink-0"
            >
              Thrift
            </button>

            <div className="relative group">
              <button
                type="button"
                onClick={() => navigate('loans')}
                className={`inline-flex items-center gap-1 ${navLinkClass(activeRoute === 'loans')}`}
              >
                <span>Loans</span>
                <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                  expand_more
                </span>
              </button>
              <div className="public-dropdown absolute left-0 top-full pt-1 w-52 z-50">
                <div className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-2 shadow-sm flex flex-col gap-0.5 text-left">
                  <button
                    type="button"
                    onClick={() => navigate('loans')}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    Loan Overview
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('loans', { anchor: 'business' })}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    Personal &amp; Business Loans
                  </button>
                  <button
                    type="button"
                    onClick={() => navigate('calculators', { calculatorTab: 'loan' })}
                    className="px-3 py-2 rounded text-left text-light-on-surface dark:text-dark-on-surface hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-body text-body-md"
                  >
                    Loan Calculator
                  </button>
                </div>
              </div>
            </div>

            <button
              type="button"
              onClick={() => navigate('property')}
              className={navLinkClass(activeRoute === 'property')}
            >
              Property Financing
            </button>

            <button
              type="button"
              onClick={() => navigate('calculators')}
              className={navLinkClass(activeRoute === 'calculators')}
            >
              Calculators
            </button>

            <button
              type="button"
              onClick={() => navigate('home', { anchor: 'insights' })}
              className="px-3 py-2 rounded text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant font-label text-label-sm whitespace-nowrap shrink-0"
            >
              Resources
            </button>
          </nav>

          {/* Right: Theme Toggle, Sign In, Get Started + Mobile Menu */}
          <div className="flex items-center gap-gutter-sm shrink-0">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Switch light or dark theme"
              className="w-9 h-9 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface flex items-center justify-center hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant transition-colors"
            >
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                {theme === 'dark' ? 'light_mode' : 'dark_mode'}
              </span>
            </button>
            <button
              type="button"
              onClick={() => navigate('login')}
              className="hidden sm:inline-flex items-center justify-center px-3.5 py-2 rounded border border-light-outline dark:border-dark-outline text-light-on-surface dark:text-dark-on-surface font-label text-label-lg hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant whitespace-nowrap"
            >
              {marketingNav ? 'Login' : 'Sign In'}
            </button>
            <button
              type="button"
              onClick={() => navigate('register')}
              data-premium-hover
              className="hidden sm:inline-flex items-center justify-center px-4 py-2 rounded fs-btn-primary font-label text-label-lg whitespace-nowrap"
            >
              {marketingNav ? 'Apply for a loan' : 'Get Started'}
            </button>
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open menu"
              className="lg:hidden w-9 h-9 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface flex items-center justify-center"
            >
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                menu
              </span>
            </button>
          </div>
        </div>
      </header>

      {/* Slide-out Mobile Drawer */}
      {mobileMenuOpen && (
        <div data-mobile-drawer className="fixed inset-0 z-50 fs-sidebar p-gutter-lg flex flex-col justify-between overflow-y-auto lg:hidden">
          <div className="flex flex-col gap-gutter-md">
            <div className="flex items-center justify-between pb-gutter-sm border-b border-light-outline dark:border-dark-outline">
              <span className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Menu
              </span>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close menu"
                className="w-9 h-9 rounded border border-light-outline dark:border-dark-outline flex items-center justify-center text-light-on-surface dark:text-dark-on-surface"
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  close
                </span>
              </button>
            </div>
            <nav className="flex flex-col gap-2">
              <button
                type="button"
                onClick={() => handleMobileNav('home')}
                className={`px-3 py-2.5 rounded text-left font-label text-label-lg ${
                  activeRoute === 'home'
                    ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container'
                    : 'text-light-on-surface dark:text-dark-on-surface'
                }`}
              >
                Home
              </button>
              <button
                type="button"
                onClick={() => handleMobileNav('savings')}
                className={`px-3 py-2.5 rounded text-left font-body text-body-lg ${
                  activeRoute === 'savings'
                    ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-semibold'
                    : 'text-light-on-surface dark:text-dark-on-surface'
                }`}
              >
                Savings
              </button>
              <button
                type="button"
                onClick={() => handleMobileNav('loans')}
                className={`px-3 py-2.5 rounded text-left font-body text-body-lg ${
                  activeRoute === 'loans'
                    ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-semibold'
                    : 'text-light-on-surface dark:text-dark-on-surface'
                }`}
              >
                Loans
              </button>
              <button
                type="button"
                onClick={() => handleMobileNav('property')}
                className={`px-3 py-2.5 rounded text-left font-body text-body-lg ${
                  activeRoute === 'property'
                    ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-semibold'
                    : 'text-light-on-surface dark:text-dark-on-surface'
                }`}
              >
                Property Financing
              </button>
              <button
                type="button"
                onClick={() => handleMobileNav('calculators')}
                className={`px-3 py-2.5 rounded text-left font-body text-body-lg ${
                  activeRoute === 'calculators'
                    ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-semibold'
                    : 'text-light-on-surface dark:text-dark-on-surface'
                }`}
              >
                Calculators
              </button>
              <button
                type="button"
                onClick={() => handleMobileNav('welcome')}
                className="px-3 py-2.5 rounded text-left font-body text-body-lg text-light-on-surface dark:text-dark-on-surface"
              >
                Customer Welcome Portal
              </button>
              <button
                type="button"
                onClick={() => handleMobileNav('admin')}
                className="px-3 py-2.5 rounded text-left font-body text-body-lg text-light-on-surface dark:text-dark-on-surface"
              >
                Admin Enterprise Portal
              </button>
            </nav>
          </div>
          <div className="flex flex-col gap-2 pt-gutter-md border-t border-light-outline dark:border-dark-outline">
            <button
              type="button"
              onClick={() => handleMobileNav('login')}
              className="w-full py-2.5 rounded border border-light-outline dark:border-dark-outline text-center font-label text-label-lg text-light-on-surface dark:text-dark-on-surface"
            >
              Sign In
            </button>
            <button
              type="button"
              onClick={() => handleMobileNav('register')}
              className="w-full py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary text-center font-label text-label-lg"
            >
              Get Started
            </button>
          </div>
        </div>
      )}

      <main data-premium-home={activeRoute === 'home' ? 'true' : undefined} className="flex-1">{children}</main>

      {compactFooter ? (
        <footer className="fs-footer text-white dark:text-[var(--color-text-primary)] border-t border-white/15 dark:border-dark-outline">
          <div className="max-w-7xl mx-auto px-gutter-lg py-gutter-lg flex flex-wrap items-center justify-between gap-gutter-md">
            <span className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)]">
              © 2026 {brand.brandName} • Atbridge Loan.
            </span>
            <div className="flex flex-wrap items-center gap-gutter-md">
              <button
                type="button"
                onClick={() => navigate('home')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Home
              </button>
              <button
                type="button"
                onClick={() => navigate('savings')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Savings
              </button>
              <button
                type="button"
                onClick={() => navigate('loans')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Loans
              </button>
              <button
                type="button"
                onClick={() => navigate('property')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Property Financing
              </button>
              <button
                type="button"
                onClick={() => navigate('dashboard')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Customer Portal
              </button>
              <button
                type="button"
                onClick={() => navigate('adminLogin')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Admin Portal
              </button>
            </div>
          </div>
        </footer>
      ) : (
        <footer
          id="footer"
          className="fs-footer text-white dark:text-[var(--color-text-primary)] border-t border-white/15 dark:border-dark-outline"
        >
          <div className="max-w-7xl mx-auto px-gutter-lg py-section grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-gutter-lg">
            <div className="flex flex-col gap-gutter-sm">
              <span className="font-headline text-title-lg text-white dark:text-[var(--color-text-primary)]">
                {brand.brandName}
              </span>
              <p className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)]">
                {brand.tagline} Built by Atbridge Loan.
              </p>
            </div>
            <div className="flex flex-col items-start gap-2">
              <span className="font-label text-label-lg text-white dark:text-[var(--color-text-primary)]">
                Company
              </span>
              <button
                type="button"
                onClick={() => navigate('home', { anchor: 'why-atbridge' })}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                About Us
              </button>
              <button
                type="button"
                onClick={() => navigate('home', { anchor: 'how-it-works' })}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                How It Works
              </button>
            </div>
            <div className="flex flex-col items-start gap-2">
              <span className="font-label text-label-lg text-white dark:text-[var(--color-text-primary)]">
                Financial Products
              </span>
              <button
                type="button"
                onClick={() => navigate('savings')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Savings Plans
              </button>
              <button
                type="button"
                onClick={() => navigate('loans')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Personal &amp; Business Loans
              </button>
              <button
                type="button"
                onClick={() => navigate('property')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Property Financing
              </button>
            </div>
            <div className="flex flex-col items-start gap-2">
              <span className="font-label text-label-lg text-white dark:text-[var(--color-text-primary)]">
                Resources
              </span>
              <button
                type="button"
                onClick={() => navigate('calculators')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Calculators
              </button>
              <button
                type="button"
                onClick={() => navigate('home', { anchor: 'insights' })}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                FAQs
              </button>
            </div>
            <div className="flex flex-col items-start gap-2">
              <span className="font-label text-label-lg text-white dark:text-[var(--color-text-primary)]">
                Portal Access
              </span>
              <button
                type="button"
                onClick={() => navigate('welcome')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Welcome Screen
              </button>
              <button
                type="button"
                onClick={() => navigate('login')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Customer Sign In
              </button>
              <button
                type="button"
                onClick={() => navigate('register')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Create Account
              </button>
              <button
                type="button"
                onClick={() => navigate('dashboard')}
                className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
              >
                Customer Dashboard
              </button>
              <button
                type="button"
                onClick={() => navigate('adminLogin')}
                className="font-label text-label-sm text-premium-gold hover:underline"
              >
                Enterprise Admin Portal
              </button>
            </div>
          </div>
          <div className="border-t border-white/15 dark:border-dark-outline">
            <div className="max-w-7xl mx-auto px-gutter-lg py-gutter-md flex flex-wrap items-center justify-between gap-gutter-sm">
              <span className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)]">
                © 2026 {brand.brandName} • Atbridge Loan. Prototype demonstration.
              </span>
              <div className="flex items-center gap-gutter-md">
                <button
                  type="button"
                  onClick={() => navigate('home', { anchor: 'why-atbridge' })}
                  className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
                >
                  Privacy Policy
                </button>
                <button
                  type="button"
                  onClick={() => navigate('home', { anchor: 'insights' })}
                  className="font-label text-label-sm text-white/80 dark:text-[var(--color-text-secondary)] hover:text-white dark:hover:text-[var(--color-text-primary)]"
                >
                  Terms &amp; Conditions
                </button>
              </div>
            </div>
          </div>
        </footer>
      )}
    </div>
  );
};

