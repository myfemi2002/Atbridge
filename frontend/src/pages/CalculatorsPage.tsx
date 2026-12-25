import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { formatNaira } from '../data/finserveData';
import { PublicLayout } from '../components/PublicLayout';
import { CalculatorTab } from '../types';

export const CalculatorsPage: React.FC = () => {
  const { navigate, calculatorTab, setCalculatorTab } = useApp();

  // Savings state
  const [savInit, setSavInit] = useState(50000);
  const [savMonthly, setSavMonthly] = useState(25000);
  const [savMonths, setSavMonths] = useState(12);
  const [savRate, setSavRate] = useState(10);

  // Loan state
  const [loanAmt, setLoanAmt] = useState(500000);
  const [loanMonths, setLoanMonths] = useState(12);
  const [loanRate, setLoanRate] = useState(18);

  // Thrift state
  const [thriftSlotAmt, setThriftSlotAmt] = useState(5000);
  const [thriftFrequency, setThriftFrequency] = useState<'Daily' | 'Weekly' | 'Monthly'>('Weekly');
  const [thriftSlots, setThriftSlots] = useState(24);

  // Property state
  const [propPrice, setPropPrice] = useState(65000000);
  const [propDepositPct, setPropDepositPct] = useState(30);
  const [propMonths, setPropMonths] = useState(36);
  const [propRate, setPropRate] = useState(14);

  // Savings calculations
  const savContrib = savInit + savMonthly * Math.max(1, savMonths);
  const savInterest =
    (savInit + (savMonthly * Math.max(1, savMonths)) / 2) *
    (savRate / 100) *
    (Math.max(1, savMonths) / 12);
  const savTotal = savContrib + savInterest;

  // Loan calculations
  const safeLoanMonths = Math.max(1, loanMonths);
  const loanInterest = loanAmt * (loanRate / 100) * (safeLoanMonths / 12);
  const loanTotal = loanAmt + loanInterest;
  const loanMonthly = loanTotal / safeLoanMonths;

  // Thrift calculations
  const thriftTotal = thriftSlotAmt * Math.max(1, thriftSlots);
  const thriftBonus = thriftTotal * 0.04;

  // Property calculations
  const propDeposit = (propPrice * propDepositPct) / 100;
  const propFinanced = Math.max(0, propPrice - propDeposit);
  const safePropMonths = Math.max(1, propMonths);
  const propInterest = propFinanced * (propRate / 100) * (safePropMonths / 12);
  const propTotalPayable = propFinanced + propInterest;
  const propMonthlyInstalment = propTotalPayable / safePropMonths;

  const tabClass = (tab: CalculatorTab) =>
    calculatorTab === tab
      ? 'px-4 py-2 rounded fs-btn-primary font-label text-label-lg whitespace-nowrap'
      : 'px-4 py-2 rounded border fs-btn-secondary font-label text-label-lg whitespace-nowrap';

  return (
    <PublicLayout activeRoute="calculators" compactFooter marketingNav>
      <div className="max-w-7xl mx-auto px-gutter-lg py-section flex flex-col gap-gutter-xl">
        <div className="flex flex-col gap-2">
          <nav
            aria-label="Breadcrumb"
            className="flex items-center gap-2 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant"
          >
            <button type="button" onClick={() => navigate('home')} className="hover:underline">
              Home
            </button>
            <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
              chevron_right
            </span>
            <span>Financial Calculators</span>
          </nav>
          <h1 className="font-headline text-headline-lg text-light-on-background dark:text-dark-on-background">
            Financial Calculators Centre
          </h1>
          <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Interactive estimation tools for Savings, Loans, Thrift (Ajo/Esusu), and Property
            Financing. Results are estimates only and do not constitute an approved financial
            offer.
          </p>
        </div>

        {/* Calculator Tabs */}
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setCalculatorTab('savings')}
            className={tabClass('savings')}
          >
            Savings Calculator
          </button>
          <button
            type="button"
            onClick={() => setCalculatorTab('loan')}
            className={tabClass('loan')}
          >
            Loan Calculator
          </button>
          <button
            type="button"
            onClick={() => setCalculatorTab('thrift')}
            className={tabClass('thrift')}
          >
            Thrift Calculator
          </button>
          <button
            type="button"
            onClick={() => setCalculatorTab('property')}
            className={tabClass('property')}
          >
            Property Calculator
          </button>
        </div>

        {/* Savings Calculator */}
        {calculatorTab === 'savings' && (
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
            <div className="lg:col-span-6 fs-card border p-gutter-lg flex flex-col gap-gutter-md">
              <h2 className="font-headline text-title-lg">Savings Estimator</h2>
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-lg">Initial Savings Amount (₦)</span>
                <input
                  type="number"
                  min={0}
                  value={savInit}
                  onChange={(e) => setSavInit(Number(e.target.value) || 0)}
                  className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-lg">Monthly Contribution (₦)</span>
                <input
                  type="number"
                  min={0}
                  value={savMonthly}
                  onChange={(e) => setSavMonthly(Number(e.target.value) || 0)}
                  className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                />
              </label>
              <div className="grid grid-cols-2 gap-gutter-md">
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Duration (Months)</span>
                  <input
                    type="number"
                    min={1}
                    max={120}
                    value={savMonths}
                    onChange={(e) => setSavMonths(Number(e.target.value) || 1)}
                    className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Annual Rate (%)</span>
                  <input
                    type="number"
                    min={0}
                    max={50}
                    step="0.5"
                    value={savRate}
                    onChange={(e) => setSavRate(Number(e.target.value) || 0)}
                    className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                  />
                </label>
              </div>
            </div>

            <div className="lg:col-span-6 rounded-md fs-brand-panel border p-gutter-xl flex flex-col justify-between gap-gutter-lg">
              <div>
                <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                  Estimated Maturity Value
                </span>
                <p className="font-display text-display-lg text-[var(--color-brand-panel-text)] tabular-nums mt-1">
                  {formatNaira(savTotal)}
                </p>
              </div>
              <div className="grid grid-cols-2 gap-gutter-md pt-gutter-md border-t border-[var(--color-brand-panel-border)]">
                <div>
                  <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                    Total Contributions
                  </span>
                  <p className="font-headline text-title-lg text-[var(--color-brand-panel-text)] tabular-nums">
                    {formatNaira(savContrib)}
                  </p>
                </div>
                <div>
                  <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                    Estimated Interest
                  </span>
                  <p className="font-headline text-title-lg text-premium-gold tabular-nums">
                    {formatNaira(savInterest)}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => navigate('register')}
                className="w-full py-3 rounded bg-white text-deep-emerald dark:bg-[var(--color-primary)] dark:text-[var(--color-primary-foreground)] text-center font-label text-label-lg hover:opacity-95"
              >
                Start Saving Now
              </button>
            </div>
          </section>
        )}

        {/* Loan Calculator */}
        {calculatorTab === 'loan' && (
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
            <div className="lg:col-span-6 fs-card border p-gutter-lg flex flex-col gap-gutter-md">
              <h2 className="font-headline text-title-lg">Loan Repayment Estimator</h2>
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-lg">Loan Amount (₦)</span>
                <input
                  type="number"
                  min={10000}
                  value={loanAmt}
                  onChange={(e) => setLoanAmt(Number(e.target.value) || 0)}
                  className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                />
              </label>
              <div className="grid grid-cols-2 gap-gutter-md">
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Duration (Months)</span>
                  <input
                    type="number"
                    min={1}
                    max={60}
                    value={loanMonths}
                    onChange={(e) => setLoanMonths(Number(e.target.value) || 1)}
                    className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Annual Rate (%)</span>
                  <input
                    type="number"
                    min={1}
                    max={60}
                    step="0.5"
                    value={loanRate}
                    onChange={(e) => setLoanRate(Number(e.target.value) || 0)}
                    className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                  />
                </label>
              </div>
            </div>

            <div className="lg:col-span-6 rounded-md fs-brand-panel border p-gutter-xl flex flex-col justify-between gap-gutter-lg">
              <div>
                <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                  Estimated Monthly Repayment
                </span>
                <p className="font-display text-display-lg text-[var(--color-brand-panel-text)] tabular-nums mt-1">
                  {formatNaira(loanMonthly)}
                </p>
              </div>
              <div className="grid grid-cols-2 gap-gutter-md pt-gutter-md border-t border-[var(--color-brand-panel-border)]">
                <div>
                  <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                    Total Repayment
                  </span>
                  <p className="font-headline text-title-lg text-[var(--color-brand-panel-text)] tabular-nums">
                    {formatNaira(loanTotal)}
                  </p>
                </div>
                <div>
                  <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                    Estimated Interest
                  </span>
                  <p className="font-headline text-title-lg text-premium-gold tabular-nums">
                    {formatNaira(loanInterest)}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => navigate('register')}
                className="w-full py-3 rounded bg-white text-deep-emerald dark:bg-[var(--color-primary)] dark:text-[var(--color-primary-foreground)] text-center font-label text-label-lg hover:opacity-95"
              >
                Apply for Loan
              </button>
            </div>
          </section>
        )}

        {/* Thrift Calculator */}
        {calculatorTab === 'thrift' && (
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
            <div className="lg:col-span-6 fs-card border p-gutter-lg flex flex-col gap-gutter-md">
              <h2 className="font-headline text-title-lg">Thrift (Ajo / Esusu) Estimator</h2>
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-lg">Contribution Per Slot (₦)</span>
                <input
                  type="number"
                  min={500}
                  value={thriftSlotAmt}
                  onChange={(e) => setThriftSlotAmt(Number(e.target.value) || 0)}
                  className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                />
              </label>
              <div className="grid grid-cols-2 gap-gutter-md">
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Contribution Frequency</span>
                  <select
                    value={thriftFrequency}
                    onChange={(e) =>
                      setThriftFrequency(e.target.value as 'Daily' | 'Weekly' | 'Monthly')
                    }
                    className="rounded border fs-input font-body text-body-md px-3 py-2"
                  >
                    <option value="Daily">Daily</option>
                    <option value="Weekly">Weekly</option>
                    <option value="Monthly">Monthly</option>
                  </select>
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Number of Slots</span>
                  <input
                    type="number"
                    min={1}
                    max={365}
                    value={thriftSlots}
                    onChange={(e) => setThriftSlots(Number(e.target.value) || 1)}
                    className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                  />
                </label>
              </div>
            </div>

            <div className="lg:col-span-6 rounded-md fs-brand-panel border p-gutter-xl flex flex-col justify-between gap-gutter-lg">
              <div>
                <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                  Estimated Maturity Payout ({thriftFrequency})
                </span>
                <p className="font-display text-display-lg text-[var(--color-brand-panel-text)] tabular-nums mt-1">
                  {formatNaira(thriftTotal + thriftBonus)}
                </p>
              </div>
              <div className="grid grid-cols-2 gap-gutter-md pt-gutter-md border-t border-[var(--color-brand-panel-border)]">
                <div>
                  <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                    Total Thrift Saved
                  </span>
                  <p className="font-headline text-title-lg text-[var(--color-brand-panel-text)] tabular-nums">
                    {formatNaira(thriftTotal)}
                  </p>
                </div>
                <div>
                  <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                    Cooperative Bonus (4%)
                  </span>
                  <p className="font-headline text-title-lg text-premium-gold tabular-nums">
                    {formatNaira(thriftBonus)}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => navigate('dashboard', { customerSection: 'thrift' })}
                className="w-full py-3 rounded bg-white text-deep-emerald dark:bg-[var(--color-primary)] dark:text-[var(--color-primary-foreground)] text-center font-label text-label-lg hover:opacity-95"
              >
                Join a Thrift Circle
              </button>
            </div>
          </section>
        )}

        {/* Property Calculator */}
        {calculatorTab === 'property' && (
          <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
            <div className="lg:col-span-6 fs-card border p-gutter-lg flex flex-col gap-gutter-md">
              <h2 className="font-headline text-title-lg">Property Instalment Estimator</h2>
              <label className="flex flex-col gap-1">
                <span className="font-label text-label-lg">Property Price (₦)</span>
                <input
                  type="number"
                  min={1000000}
                  step={500000}
                  value={propPrice}
                  onChange={(e) => setPropPrice(Number(e.target.value) || 0)}
                  className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                />
              </label>
              <div className="grid grid-cols-3 gap-gutter-md">
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Deposit (%)</span>
                  <input
                    type="number"
                    min={10}
                    max={80}
                    value={propDepositPct}
                    onChange={(e) => setPropDepositPct(Number(e.target.value) || 0)}
                    className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Tenure (Months)</span>
                  <input
                    type="number"
                    min={6}
                    max={120}
                    value={propMonths}
                    onChange={(e) => setPropMonths(Number(e.target.value) || 1)}
                    className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-lg">Annual Rate (%)</span>
                  <input
                    type="number"
                    min={1}
                    max={30}
                    value={propRate}
                    onChange={(e) => setPropRate(Number(e.target.value) || 0)}
                    className="rounded border fs-input font-mono text-mono-md px-3 py-2 tabular-nums"
                  />
                </label>
              </div>
            </div>

            <div className="lg:col-span-6 rounded-md fs-brand-panel border p-gutter-xl flex flex-col justify-between gap-gutter-lg">
              <div>
                <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                  Estimated Monthly Instalment
                </span>
                <p className="font-display text-display-lg text-[var(--color-brand-panel-text)] tabular-nums mt-1">
                  {formatNaira(propMonthlyInstalment)}
                </p>
              </div>
              <div className="grid grid-cols-2 gap-gutter-md pt-gutter-md border-t border-[var(--color-brand-panel-border)]">
                <div>
                  <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                    Initial Deposit ({propDepositPct}%)
                  </span>
                  <p className="font-headline text-title-lg text-[var(--color-brand-panel-text)] tabular-nums">
                    {formatNaira(propDeposit, 0)}
                  </p>
                </div>
                <div>
                  <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                    Financed Balance
                  </span>
                  <p className="font-headline text-title-lg text-premium-gold tabular-nums">
                    {formatNaira(propFinanced, 0)}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => navigate('property')}
                className="w-full py-3 rounded bg-white text-deep-emerald dark:bg-[var(--color-primary)] dark:text-[var(--color-primary-foreground)] text-center font-label text-label-lg hover:opacity-95"
              >
                Explore Available Properties
              </button>
            </div>
          </section>
        )}
      </div>
    </PublicLayout>
  );
};
