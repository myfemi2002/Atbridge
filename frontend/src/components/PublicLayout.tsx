import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { AppRoute } from '../types';
import { usePublicShellAnimations } from '../lib/premiumMotion';
import { BrandLogo } from './BrandLogo';
import { corporateContent } from '../data/corporateContent';

interface PublicLayoutProps { children: React.ReactNode; activeRoute: AppRoute; compactFooter?: boolean; marketingNav?: boolean; }

const navigation = [
  { label: 'Home', route: 'home' as AppRoute },
  { label: 'About Us', route: 'about' as AppRoute },
  { label: 'Our Services', route: 'services' as AppRoute },
  { label: 'How It Works', route: 'howItWorks' as AppRoute },
  { label: 'FAQs', route: 'faq' as AppRoute },
  { label: 'Contact Us', route: 'contact' as AppRoute },
];

export const PublicLayout: React.FC<PublicLayoutProps> = ({ children, activeRoute }) => {
  const { navigate, theme, toggleTheme } = useApp();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const shellRef = React.useRef<HTMLDivElement | null>(null);
  usePublicShellAnimations(shellRef, mobileMenuOpen);
  const navLinkClass = (isActive: boolean) => `px-3 py-2 rounded-md font-label text-label-sm whitespace-nowrap transition-colors ${isActive ? 'bg-[var(--atbridge-lime-soft)] text-[var(--atbridge-navy)] dark:bg-[var(--color-active-nav-bg)] dark:text-[var(--color-active-nav-text)]' : 'text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant'}`;
  const handleMobileNav = (route: AppRoute) => { setMobileMenuOpen(false); navigate(route); };
  const year = new Date().getFullYear();

  return <div ref={shellRef} className="min-h-screen flex flex-col bg-light-background dark:bg-dark-background text-light-on-background dark:text-dark-on-background">
    <header data-public-header className="sticky top-0 z-40 bg-light-surface/95 dark:bg-dark-surface/95 backdrop-blur border-b border-light-outline dark:border-dark-outline">
      <div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg h-[72px] flex items-center justify-between gap-6">
        <button type="button" onClick={() => navigate('home')} className="shrink-0" aria-label={`${corporateContent.brand.name} home`}><BrandLogo compact darkSurface={theme === 'dark'} /></button>
        <nav aria-label="Main public navigation" className="hidden lg:flex items-center gap-1">{navigation.map((item) => <button key={item.route} type="button" onClick={() => navigate(item.route)} className={navLinkClass(activeRoute === item.route)}>{item.label}</button>)}</nav>
        <div className="flex items-center gap-2 shrink-0">
          <button type="button" onClick={toggleTheme} aria-label="Switch light or dark theme" className="w-10 h-10 rounded-md border border-light-outline dark:border-dark-outline flex items-center justify-center"><span className="material-symbols-outlined text-[19px]" aria-hidden="true">{theme === 'dark' ? 'light_mode' : 'dark_mode'}</span></button>
          <button type="button" onClick={() => navigate('login')} className="hidden sm:inline-flex items-center justify-center px-4 py-2.5 rounded-md border border-[var(--atbridge-navy)] text-[var(--atbridge-navy)] dark:border-[var(--color-border)] dark:text-[var(--color-text-primary)] font-label text-label-sm hover:bg-[var(--atbridge-blue-surface)] dark:hover:bg-[var(--color-menu-hover)]">Log in</button>
          <button type="button" onClick={() => navigate('register')} className="hidden sm:inline-flex items-center justify-center px-4 py-2.5 rounded-md bg-[var(--atbridge-navy)] dark:bg-[var(--color-primary)] text-white font-label text-label-sm hover:bg-[var(--atbridge-navy-hover)] dark:hover:bg-[var(--color-primary-hover)]">Apply for a Loan</button>
          <button type="button" onClick={() => setMobileMenuOpen(true)} aria-label="Open menu" className="lg:hidden w-10 h-10 rounded-md border border-light-outline dark:border-dark-outline flex items-center justify-center"><span className="material-symbols-outlined text-[21px]" aria-hidden="true">menu</span></button>
        </div>
      </div>
    </header>
    {mobileMenuOpen && <div className="fixed inset-0 z-50 bg-light-surface dark:bg-dark-surface p-5 flex flex-col justify-between lg:hidden"><div><div className="flex items-center justify-between pb-5 border-b border-light-outline dark:border-dark-outline"><BrandLogo compact darkSurface={theme === 'dark'} /><button type="button" onClick={() => setMobileMenuOpen(false)} aria-label="Close menu" className="w-10 h-10 rounded-md border border-light-outline dark:border-dark-outline flex items-center justify-center"><span className="material-symbols-outlined" aria-hidden="true">close</span></button></div><nav aria-label="Mobile public navigation" className="flex flex-col gap-2 pt-5">{navigation.map((item) => <button key={item.route} type="button" onClick={() => handleMobileNav(item.route)} className={`px-4 py-3 rounded-md text-left font-label text-label-lg ${activeRoute === item.route ? 'bg-[var(--atbridge-lime-soft)] text-[var(--atbridge-navy)] dark:bg-[var(--color-active-nav-bg)] dark:text-[var(--color-active-nav-text)]' : 'text-light-on-surface dark:text-dark-on-surface'}`}>{item.label}</button>)}</nav></div><div className="border-t border-light-outline dark:border-dark-outline pt-5 grid gap-3"><button type="button" onClick={() => handleMobileNav('login')} className="w-full py-3 rounded-md border border-[var(--atbridge-navy)] text-[var(--atbridge-navy)] dark:border-[var(--color-border)] dark:text-[var(--color-text-primary)] font-label text-label-lg">Log in</button><button type="button" onClick={() => handleMobileNav('register')} className="w-full py-3 rounded-md bg-[var(--atbridge-navy)] dark:bg-[var(--color-primary)] text-white font-label text-label-lg">Apply for a Loan</button></div></div>}
    <main data-premium-home={activeRoute === 'home' ? 'true' : undefined} className="flex-1 public-site">{children}</main>
    <footer id="footer" className="bg-[#102B68] text-white border-t border-white/10"><div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-14 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-10"><div className="sm:col-span-2 lg:col-span-1"><BrandLogo compact darkSurface /><p className="mt-5 text-sm leading-6 text-white/75">Providing fast, fair and transparent financial services through responsible lending and technology.</p><a href={`mailto:${corporateContent.brand.email}`} className="inline-block mt-4 text-sm text-[#C5F02B] hover:underline">{corporateContent.brand.email}</a></div><div className="flex flex-col items-start gap-3"><h2 className="text-sm font-semibold uppercase tracking-wide text-[#C5F02B]">Company</h2><button type="button" onClick={() => navigate('about')} className="text-sm text-white/80 hover:text-white">About Us</button><button type="button" onClick={() => navigate('howItWorks')} className="text-sm text-white/80 hover:text-white">How It Works</button><button type="button" onClick={() => navigate('faq')} className="text-sm text-white/80 hover:text-white">FAQs</button><button type="button" onClick={() => navigate('contact')} className="text-sm text-white/80 hover:text-white">Contact Us</button></div><div className="flex flex-col items-start gap-3"><h2 className="text-sm font-semibold uppercase tracking-wide text-[#C5F02B]">Services</h2><button type="button" onClick={() => navigate('loans')} className="text-sm text-white/80 hover:text-white">Personal Loans</button><button type="button" onClick={() => navigate('services')} className="text-sm text-white/80 hover:text-white">Proof of Funds</button><button type="button" onClick={() => navigate('services')} className="text-sm text-white/80 hover:text-white">Planned Expansion</button></div><div className="flex flex-col items-start gap-3"><h2 className="text-sm font-semibold uppercase tracking-wide text-[#C5F02B]">Customer support</h2><button type="button" onClick={() => navigate('login')} className="text-sm text-white/80 hover:text-white">Customer Login</button><button type="button" onClick={() => navigate('register')} className="text-sm text-white/80 hover:text-white">Create an Account</button><a href={`mailto:${corporateContent.brand.email}`} className="text-sm text-white/80 hover:text-white">Email support</a></div></div><div className="border-t border-white/10"><div className="max-w-7xl mx-auto px-gutter-md lg:px-gutter-lg py-5 flex flex-wrap gap-3 items-center justify-between text-xs text-white/65"><span>© {year} {corporateContent.brand.name}. All rights reserved.</span><span>Terms and policies are subject to approved company documentation.</span></div></div></footer>
  </div>;
};
