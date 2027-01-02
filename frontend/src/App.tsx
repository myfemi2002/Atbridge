/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import React from 'react';
import { AppProvider, useApp } from './context/AppContext';
import { PublicHomePage } from './pages/PublicHomePage';
import { SavingsOverviewPage } from './pages/SavingsOverviewPage';
import { LoansOverviewPage } from './pages/LoansOverviewPage';
import { PropertyFinancingPage } from './pages/PropertyFinancingPage';
import { CalculatorsPage } from './pages/CalculatorsPage';
import { WelcomeScreenPage } from './pages/WelcomeScreenPage';
import { CustomerLoginPage } from './pages/CustomerLoginPage';
import { CustomerActivationPage } from './pages/CustomerActivationPage';
import { CustomerRegistrationPage } from './pages/CustomerRegistrationPage';
import { CustomerDashboardPage } from './pages/CustomerDashboardPage';
import { AdminDashboardPage } from './pages/AdminDashboardPage';
import { AboutPage, ContactPage, FaqPage, HowItWorksPage, ServicesPage } from './pages/CorporatePages';

const ToastOverlay: React.FC = () => {
  const { toasts, dismissToast } = useApp();
  if (toasts.length === 0) return null;

  return (
    <div
      aria-live="polite"
      className="fixed bottom-4 right-4 z-[60] flex flex-col gap-2 max-w-sm w-full pointer-events-none px-4 sm:px-0"
    >
      {toasts.map((t) => (
        <div
          key={t.id}
          className={`pointer-events-auto rounded-md border px-4 py-3 shadow-lg flex items-center justify-between gap-3 ${
            t.tone === 'warning'
              ? 'bg-gold-95 text-gold-30 border-warning dark:bg-dark-surface dark:text-warning dark:border-warning/60'
              : t.tone === 'info'
              ? 'fs-modal border'
              : 'fs-btn-primary border-transparent'
          }`}
        >
          <span className="inline-flex items-center gap-2 font-label text-label-sm">
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
              {t.tone === 'warning' ? 'warning' : t.tone === 'info' ? 'info' : 'check_circle'}
            </span>
            <span>{t.text}</span>
          </span>
          <button
            type="button"
            onClick={() => dismissToast(t.id)}
            aria-label="Dismiss notification"
            className="shrink-0 opacity-80 hover:opacity-100"
          >
            <span className="material-symbols-outlined text-[16px]">close</span>
          </button>
        </div>
      ))}
    </div>
  );
};

const AtbridgeRouter: React.FC = () => {
  const { route } = useApp();

  switch (route) {
    case 'home':
      return <PublicHomePage />;
    case 'about':
      return <AboutPage />;
    case 'services':
      return <ServicesPage />;
    case 'howItWorks':
      return <HowItWorksPage />;
    case 'faq':
      return <FaqPage />;
    case 'contact':
      return <ContactPage />;
    case 'savings':
      return <SavingsOverviewPage />;
    case 'loans':
      return <LoansOverviewPage />;
    case 'property':
      return <PropertyFinancingPage />;
    case 'calculators':
      return <CalculatorsPage />;
    case 'welcome':
      return <WelcomeScreenPage />;
    case 'login':
      return <CustomerLoginPage />;
    case 'adminLogin':
      return <CustomerLoginPage adminOnly />;
    case 'activate':
      return <CustomerActivationPage />;
    case 'register':
      return <CustomerRegistrationPage />;
    case 'dashboard':
      return <CustomerDashboardPage />;
    case 'admin':
      return <AdminDashboardPage />;
    default:
      return <PublicHomePage />;
  }
};

export default function App() {
  return (
    <AppProvider>
      <AtbridgeRouter />
      <ToastOverlay />
    </AppProvider>
  );
}
