import React from 'react';
import { useApp } from '../context/AppContext';
import { PublicLayout } from '../components/PublicLayout';

export const SavingsOverviewPage: React.FC = () => {
  const { navigate } = useApp();

  return (
    <PublicLayout activeRoute="savings" compactFooter>
      {/* Compact Inner Hero */}
      <section className="fs-brand-panel border-b">
        <div className="max-w-7xl mx-auto px-gutter-lg py-gutter-xl flex flex-col gap-gutter-md">
          <nav
            aria-label="Breadcrumb"
            className="flex items-center gap-2 font-label text-label-sm text-[var(--color-brand-panel-muted)]"
          >
            <button type="button" onClick={() => navigate('home')} className="hover:underline">
              Home
            </button>
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
              chevron_right
            </span>
            <span className="text-[var(--color-brand-panel-text)]">Savings</span>
          </nav>
          <h1 className="font-display text-display-lg-mobile md:text-display-lg text-[var(--color-brand-panel-text)] max-w-2xl">
            Small savings today. Bigger opportunities tomorrow.
          </h1>
          <p className="font-body text-body-lg text-[var(--color-brand-panel-muted)] max-w-prose">
            Choose from flexible Regular Savings, goal-based Target Savings, or disciplined Fixed
            Savings tailored to your income rhythm.
          </p>
        </div>
      </section>

      {/* 3 Primary Savings Products */}
      <section className="max-w-7xl mx-auto px-gutter-lg py-section grid grid-cols-1 lg:grid-cols-3 gap-gutter-lg items-stretch">
        <article
          id="regular"
          className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md"
        >
          <div className="flex flex-col gap-gutter-sm">
            <span className="self-start px-2.5 py-0.5 rounded-sm bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-label text-label-sm">
              Flexible Access
            </span>
            <h2 className="font-headline text-headline-md text-light-on-surface dark:text-dark-on-surface">
              Regular Savings
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Save at your own pace with easy deposits and flexible withdrawals whenever you need
              funds.
            </p>
            <ul className="flex flex-col gap-1.5 pt-2 font-body text-body-md text-light-on-surface dark:text-dark-on-surface">
              <li>• Minimum deposit: ₦1,000</li>
              <li>• Annualised illustrative rate: 8% p.a.</li>
              <li>• Withdraw anytime without lock-in</li>
            </ul>
          </div>
          <div className="flex gap-2 pt-gutter-sm">
            <button
              type="button"
              onClick={() => navigate('register')}
              className="flex-1 py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary text-center font-label text-label-lg whitespace-nowrap"
            >
              Start Saving
            </button>
          </div>
        </article>

        <article
          id="target"
          className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md"
        >
          <div className="flex flex-col gap-gutter-sm">
            <span className="self-start px-2.5 py-0.5 rounded-sm bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-label text-label-sm">
              Goal-Based
            </span>
            <h2 className="font-headline text-headline-md text-light-on-surface dark:text-dark-on-surface">
              Target Savings
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Save towards School Fees, Emergency Fund, Business Capital, Rent, or Property
              Purchase.
            </p>
            <ul className="flex flex-col gap-1.5 pt-2 font-body text-body-md text-light-on-surface dark:text-dark-on-surface">
              <li>• Automated daily, weekly, or monthly top-ups</li>
              <li>• Annualised illustrative rate: 10% p.a.</li>
              <li>• Visual progress bar &amp; target date</li>
            </ul>
          </div>
          <div className="flex gap-2 pt-gutter-sm">
            <button
              type="button"
              onClick={() => navigate('register')}
              className="flex-1 py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary text-center font-label text-label-lg whitespace-nowrap"
            >
              Start Saving
            </button>
          </div>
        </article>

        <article
          id="fixed"
          className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col justify-between gap-gutter-md"
        >
          <div className="flex flex-col gap-gutter-sm">
            <span className="self-start px-2.5 py-0.5 rounded-sm bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95 font-label text-label-sm">
              Fixed Term
            </span>
            <h2 className="font-headline text-headline-md text-light-on-surface dark:text-dark-on-surface">
              Fixed Savings
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Lock lump-sum funds for 3, 6, or 12 months with transparent maturity conditions.
            </p>
            <ul className="flex flex-col gap-1.5 pt-2 font-body text-body-md text-light-on-surface dark:text-dark-on-surface">
              <li>• Minimum lock-in: ₦50,000</li>
              <li>• Approved rate disclosed before confirmation</li>
              <li>• Early withdrawal rules clearly stated</li>
            </ul>
          </div>
          <div className="flex gap-2 pt-gutter-sm">
            <button
              type="button"
              onClick={() => navigate('register')}
              className="flex-1 py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary text-center font-label text-label-lg whitespace-nowrap"
            >
              Start Fixed Savings
            </button>
          </div>
        </article>
      </section>

      {/* Comparison Table */}
      <section className="max-w-7xl mx-auto px-gutter-lg pb-section flex flex-col gap-gutter-md">
        <div className="flex items-center justify-between gap-4">
          <h2 className="font-headline text-headline-md text-light-on-background dark:text-dark-on-background">
            Compare Savings Plans
          </h2>
          <button
            type="button"
            onClick={() => navigate('calculators', { calculatorTab: 'savings' })}
            className="font-label text-label-lg text-light-primary dark:text-dark-on-primary-container hover:underline"
          >
            Open Savings Calculator
          </button>
        </div>
        <div className="w-full overflow-x-auto rounded-md border fs-card">
          <table className="w-full text-left border-collapse">
            <thead className="fs-table-header border-b">
              <tr>
                <th
                  scope="col"
                  className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant"
                >
                  Feature
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant"
                >
                  Regular Savings
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant"
                >
                  Target Savings
                </th>
                <th
                  scope="col"
                  className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant"
                >
                  Fixed Savings
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-light-outline dark:divide-dark-outline">
              <tr className="fs-table-row">
                <td className="px-4 py-3 font-body text-body-md">Minimum Contribution</td>
                <td className="px-4 py-3 font-body text-body-md tabular-nums">₦1,000</td>
                <td className="px-4 py-3 font-body text-body-md tabular-nums">₦2,500</td>
                <td className="px-4 py-3 font-body text-body-md tabular-nums">₦50,000</td>
              </tr>
              <tr className="fs-table-row">
                <td className="px-4 py-3 font-body text-body-md">Illustrative Rate (p.a.)</td>
                <td className="px-4 py-3 font-body text-body-md tabular-nums">8%</td>
                <td className="px-4 py-3 font-body text-body-md tabular-nums">10%</td>
                <td className="px-4 py-3 font-body text-body-md tabular-nums">12%</td>
              </tr>
              <tr className="fs-table-row">
                <td className="px-4 py-3 font-body text-body-md">Withdrawal Rules</td>
                <td className="px-4 py-3 font-body text-body-md">Anytime</td>
                <td className="px-4 py-3 font-body text-body-md">On target date</td>
                <td className="px-4 py-3 font-body text-body-md">At maturity</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </PublicLayout>
  );
};
