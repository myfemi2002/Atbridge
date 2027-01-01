import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { PROPERTY_LISTINGS, formatNaira } from '../data/finserveData';
import { ResilientImage } from './ResilientImage';
import { CustomerSection } from '../types';
import { CustomerLoanApplicationView } from './CustomerLoanApplicationView';
import { Pagination } from './Pagination';

interface CustomerSubViewsProps {
  section: Exclude<CustomerSection, 'dashboard'>;
  onOpenModal: (type: 'fund' | 'withdraw' | 'send' | 'bills' | 'new-goal' | 'repay', goalId?: string) => void;
}

export const CustomerSubViews: React.FC<CustomerSubViewsProps> = ({ section, onOpenModal }) => {
  const {
    profile,
    balance,
    transactions,
    savingsGoals,
    thriftPlans,
    loans,
    beneficiaries,
    themePreference,
    setThemePreference,
    activeThemeConfig,
    contributeThrift,
    applyForLoan,
    applyPropertyFinancing,
    addBeneficiary,
    updateSecuritySettings,
    fundAccount,
    withdrawMoney,
    sendMoney,
    payBill,
    pushToast,
    setCustomerSection,
    navigate,
  } = useApp();

  // Transactions filter
  const [txSearch, setTxSearch] = useState('');
  const [txCat, setTxCat] = useState('All');
  const [txPage, setTxPage] = useState(1);
  const [savingsPage, setSavingsPage] = useState(1);
  const [thriftPage, setThriftPage] = useState(1);
  const [beneficiaryPage, setBeneficiaryPage] = useState(1);

  // Inline payment states
  const [fundAmt, setFundAmt] = useState('50000');
  const [fundMethod, setFundMethod] = useState('NIP Bank Transfer');
  const [withdrawAmt, setWithdrawAmt] = useState('25000');
  const [withdrawBank, setWithdrawBank] = useState('GTBank');
  const [withdrawAcct, setWithdrawAcct] = useState('0148291042');
  const [sendAmt, setSendAmt] = useState('15000');
  const [sendName, setSendName] = useState('Chinedu Okafor');
  const [sendBank, setSendBank] = useState('Zenith Bank');
  const [sendAcct, setSendAcct] = useState('2048192031');
  const [sendNote, setSendNote] = useState('Inventory settlement');
  const [billAmt, setBillAmt] = useState('5000');
  const [biller, setBiller] = useState('EKEDC Prepaid Electricity');
  const [billRef, setBillRef] = useState('45102938471');

  // Loan application state
  const [loanTitle, setLoanTitle] = useState('Inventory Expansion Facility');
  const [loanType, setLoanType] = useState<'Personal' | 'Business'>('Business');
  const [loanAmt, setLoanAmt] = useState('250000');
  const [loanMonths, setLoanMonths] = useState('6');

  // Beneficiary form
  const [newBenName, setNewBenName] = useState('');
  const [newBenBank, setNewBenBank] = useState('Access Bank');
  const [newBenAcct, setNewBenAcct] = useState('');

  // Support ticket
  const [supportMsg, setSupportMsg] = useState('');

  const filteredTx = useMemo(() => {
    return transactions.filter((t) => {
      const matchSearch =
        !txSearch.trim() ||
        t.title.toLowerCase().includes(txSearch.toLowerCase()) ||
        t.reference.toLowerCase().includes(txSearch.toLowerCase()) ||
        t.counterparty.toLowerCase().includes(txSearch.toLowerCase());
      const matchCat = txCat === 'All' || t.category === txCat;
      return matchSearch && matchCat;
    });
  }, [transactions, txSearch, txCat]);
  const txPageSize = 10;
  const txPageCount = Math.max(1, Math.ceil(filteredTx.length / txPageSize));
  const visibleTx = filteredTx.slice((txPage - 1) * txPageSize, txPage * txPageSize);
  const savingsPageSize = 6;
  const savingsPageCount = Math.max(1, Math.ceil(savingsGoals.length / savingsPageSize));
  const visibleSavingsGoals = savingsGoals.slice((savingsPage - 1) * savingsPageSize, savingsPage * savingsPageSize);
  const thriftPageSize = 6;
  const thriftPageCount = Math.max(1, Math.ceil(thriftPlans.length / thriftPageSize));
  const visibleThriftPlans = thriftPlans.slice((thriftPage - 1) * thriftPageSize, thriftPage * thriftPageSize);
  const beneficiaryPageSize = 8;
  const beneficiaryPageCount = Math.max(1, Math.ceil(beneficiaries.length / beneficiaryPageSize));
  const visibleBeneficiaries = beneficiaries.slice((beneficiaryPage - 1) * beneficiaryPageSize, beneficiaryPage * beneficiaryPageSize);
  useEffect(() => { if (savingsPage > savingsPageCount) setSavingsPage(savingsPageCount); }, [savingsPage, savingsPageCount]);
  useEffect(() => { if (thriftPage > thriftPageCount) setThriftPage(thriftPageCount); }, [thriftPage, thriftPageCount]);
  useEffect(() => { if (beneficiaryPage > beneficiaryPageCount) setBeneficiaryPage(beneficiaryPageCount); }, [beneficiaryPage, beneficiaryPageCount]);

  const downloadStatementCsv = () => {
    const headers = ['Reference,Title,Category,Amount(NGN),Timestamp,Status'];
    const rows = transactions.map(
      (t) =>
        `${t.reference},"${t.title.replace(/"/g, '""')}",${t.category},${t.amount},"${t.timestamp}",${t.status}`
    );
    const blob = new Blob([headers.concat(rows).join('\n')], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Atbridge_Loan_Statement_${profile.accountNumber}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    pushToast('Account statement downloaded as CSV.');
  };

  if (section === 'accounts') {
    return (
      <section className="flex flex-col gap-gutter-lg">
        <div className="flex flex-wrap items-center justify-between gap-gutter-md">
          <div>
            <h2 className="font-headline text-headline-md">My Accounts &amp; Profile</h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Verified Naira account details and regulatory KYC profile.
            </p>
          </div>
          <button
            type="button"
            onClick={() => onOpenModal('fund')}
            className="px-4 py-2 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
          >
            Fund Account
          </button>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
          <div className="lg:col-span-5 rounded-md fs-brand-panel border p-gutter-lg flex flex-col gap-gutter-md">
            <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
              {profile.accountType} · {profile.kycTier}
            </span>
            <p className="font-display text-display-lg tabular-nums">{formatNaira(balance)}</p>
            <div className="pt-gutter-md border-t border-[var(--color-brand-panel-border)] grid grid-cols-2 gap-gutter-sm">
              <div>
                <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                  Account Number
                </span>
                <p className="font-mono text-mono-md tabular-nums">{profile.accountNumber}</p>
              </div>
              <div>
                <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                  Institution
                </span>
                <p className="font-body text-body-md">{activeThemeConfig.branding.brandName} MFB</p>
              </div>
            </div>
          </div>

          <div className="lg:col-span-7 rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <div>
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Account Holder
              </span>
              <p className="font-title text-title-md">
                {profile.firstName} {profile.lastName}
              </p>
            </div>
            <div>
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Phone Number
              </span>
              <p className="font-mono text-mono-md tabular-nums">+234 {profile.phone}</p>
            </div>
            <div>
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                NIN Record
              </span>
              <p className="font-mono text-mono-md tabular-nums">{profile.nin}</p>
            </div>
            <div>
              <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Residential Address
              </span>
              <p className="font-body text-body-md">
                {[profile.address, profile.state].filter(Boolean).join(', ') || 'Not provided'}
              </p>
            </div>
          </div>
        </div>
      </section>
    );
  }

  if (section === 'transactions') {
    return (
      <section className="flex flex-col gap-gutter-lg">
        <div className="flex flex-wrap items-center justify-between gap-gutter-md">
          <div>
            <h2 className="font-headline text-headline-md">Transactions Ledger</h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Complete history of credits, savings deposits, thrift contributions, and repayments.
            </p>
          </div>
          <button
            type="button"
            onClick={downloadStatementCsv}
            className="inline-flex items-center gap-2 px-4 py-2 rounded border border-light-outline dark:border-dark-outline bg-light-surface dark:bg-dark-surface font-label text-label-lg"
          >
            <span className="material-symbols-outlined text-[18px]">download</span>
            <span>Export CSV</span>
          </button>
        </div>

        <div className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-md flex flex-wrap gap-gutter-sm">
          <input
            type="search"
            value={txSearch}
            onChange={(e) => { setTxSearch(e.target.value); setTxPage(1); }}
            placeholder="Search reference, title, or recipient..."
            className="flex-1 min-w-[220px] rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-body text-body-md"
          />
          <select
            aria-label="Filter by category"
            value={txCat}
            onChange={(e) => { setTxCat(e.target.value); setTxPage(1); }}
            className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-label text-label-sm"
          >
            <option value="All">All Categories</option>
            <option value="Funding">Funding</option>
            <option value="Savings">Savings</option>
            <option value="Thrift">Thrift</option>
            <option value="Loan">Loan</option>
            <option value="Transfer">Transfer</option>
            <option value="Bills">Bills</option>
            <option value="Withdrawal">Withdrawal</option>
          </select>
        </div>

        <div className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead className="bg-light-surface-variant dark:bg-dark-surface-variant border-b border-light-outline dark:border-dark-outline">
              <tr>
                <th className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Reference
                </th>
                <th className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Description
                </th>
                <th className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Date
                </th>
                <th className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant text-right">
                  Amount
                </th>
                <th className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  Status
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-light-outline dark:divide-dark-outline">
              {visibleTx.map((t) => (
                <tr key={t.id} className="fs-table-row transition-colors">
                  <td className="px-4 py-3 font-mono text-mono-sm tabular-nums">{t.reference}</td>
                  <td className="px-4 py-3 font-body text-body-md">{t.title}</td>
                  <td className="px-4 py-3 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {t.timestamp}
                  </td>
                  <td
                    className={`px-4 py-3 font-body text-body-md font-semibold text-right tabular-nums ${
                      t.amount > 0 ? 'text-light-primary dark:text-dark-on-primary-container' : ''
                    }`}
                  >
                    {t.amount > 0 ? `+${formatNaira(t.amount)}` : `−${formatNaira(t.amount)}`}
                  </td>
                  <td className="px-4 py-3">
                    <span
                      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-sm font-label text-label-sm ${
                        t.status === 'Successful'
                          ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container'
                          : t.status === 'Pending'
                          ? 'bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95'
                          : 'bg-error-95 dark:bg-error-30/30 text-error-30 dark:text-error-95'
                      }`}
                    >
                      <span className="material-symbols-outlined text-[13px]" aria-hidden="true">
                        {t.status === 'Successful'
                          ? 'check_circle'
                          : t.status === 'Pending'
                          ? 'schedule'
                          : 'cancel'}
                      </span>
                      {t.status}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination page={txPage} pageCount={txPageCount} total={filteredTx.length} pageSize={txPageSize} onPageChange={setTxPage} />
      </section>
    );
  }

  if (section === 'savings') {
    return (
      <section className="flex flex-col gap-gutter-lg">
        <div className="flex flex-wrap items-center justify-between gap-gutter-md">
          <div>
            <h2 className="font-headline text-headline-md">Savings Plans</h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Manage your Regular, Target, and Fixed Naira savings plans.
            </p>
          </div>
          <button
            type="button"
            onClick={() => onOpenModal('new-goal')}
            className="px-4 py-2 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
          >
            + Create Savings Plan
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
          {visibleSavingsGoals.map((goal) => {
            const pct = Math.min(100, Math.round((goal.saved / goal.target) * 100));
            return (
              <div
                key={goal.id}
                className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md"
              >
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
                      {goal.planType} Savings · {goal.rate}% p.a.
                    </span>
                    <h3 className="font-title text-title-lg mt-0.5">{goal.name}</h3>
                  </div>
                  <span className="font-mono text-mono-md text-light-primary dark:text-dark-on-primary-container tabular-nums">
                    {pct}%
                  </span>
                </div>
                <div className="w-full h-2 rounded-full bg-light-surface-variant dark:bg-dark-surface-variant overflow-hidden">
                  <div className="h-full bg-emerald-green rounded-full" style={{ width: `${pct}%` }} />
                </div>
                <div className="flex items-center justify-between text-label-sm font-label text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  <span className="tabular-nums">
                    {formatNaira(goal.saved, 0)} / {formatNaira(goal.target, 0)}
                  </span>
                  <span>
                      {goal.cadence} · Matures {goal.maturityDate}
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => onOpenModal('send', goal.id)}
                  className="py-2 rounded border border-light-outline dark:border-dark-outline font-label text-label-lg text-light-primary dark:text-dark-on-primary-container hover:bg-light-surface-variant dark:hover:bg-dark-surface-variant"
                >
                  Add Money
                </button>
              </div>
            );
          })}
        </div>
        <Pagination page={savingsPage} pageCount={savingsPageCount} total={savingsGoals.length} pageSize={savingsPageSize} onPageChange={setSavingsPage} />
      </section>
    );
  }

  if (section === 'thrift') {
    return (
      <section className="flex flex-col gap-gutter-lg">
        <div>
          <h2 className="font-headline text-headline-md">Thrift Contributions (Ajo / Esusu)</h2>
          <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Track your active contribution slots and pay upcoming schedules directly from your
            Naira balance.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
          {visibleThriftPlans.map((plan) => {
            const pct = Math.min(100, Math.round((plan.completedSlots / plan.totalSlots) * 100));
            return (
              <div
                key={plan.id}
                className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md"
              >
                <div className="flex items-start justify-between">
                  <div>
                    <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container">
                      {plan.cycle} Cycle
                    </span>
                    <h3 className="font-title text-title-lg mt-0.5">{plan.name}</h3>
                  </div>
                  <span className="px-2 py-0.5 rounded-sm bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container font-label text-label-sm">
                    {plan.status}
                  </span>
                </div>
                <div className="grid grid-cols-2 gap-gutter-sm py-2 border-y border-light-outline dark:border-dark-outline">
                  <div>
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Total Contributed
                    </span>
                    <p className="font-headline text-title-md tabular-nums">
                      {formatNaira(plan.totalContributed, 0)}
                    </p>
                  </div>
                  <div>
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Target Payout
                    </span>
                    <p className="font-headline text-title-md tabular-nums">
                      {formatNaira(plan.targetPayout, 0)}
                    </p>
                  </div>
                </div>
                <div className="flex flex-col gap-1">
                  <div className="flex justify-between font-label text-label-sm">
                    <span>Contribution Calendar</span>
                    <span className="tabular-nums">
                      {plan.completedSlots} / {plan.totalSlots} slots
                    </span>
                  </div>
                  <div className="w-full h-2 rounded-full bg-light-surface-variant dark:bg-dark-surface-variant overflow-hidden">
                    <div className="h-full bg-emerald-green rounded-full" style={{ width: `${pct}%` }} />
                  </div>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Next Due: {plan.nextDue} · {formatNaira(plan.contributionAmount, 0)}
                  </span>
                </div>
                <button
                  type="button"
                  disabled={plan.completedSlots >= plan.totalSlots}
                  onClick={() => contributeThrift(plan.id)}
                  className="py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg disabled:opacity-50"
                >
                  Pay Next Slot ({formatNaira(plan.contributionAmount, 0)})
                </button>
              </div>
            );
          })}
        </div>
        <Pagination page={thriftPage} pageCount={thriftPageCount} total={thriftPlans.length} pageSize={thriftPageSize} onPageChange={setThriftPage} />
      </section>
    );
  }

  if (section === 'loans') {
    return <CustomerLoanApplicationView />;
  }

  if (section === 'property') {
    return (
      <section className="flex flex-col gap-gutter-lg">
        <div className="flex flex-wrap items-center justify-between gap-gutter-md">
          <div>
            <h2 className="font-headline text-headline-md">Property Financing</h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Demonstration residential and commercial property acquisition plans.
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate('calculators', { calculatorTab: 'property' })}
            className="px-4 py-2 rounded border border-light-outline dark:border-dark-outline font-label text-label-lg"
          >
            Open Property Calculator
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg">
          {PROPERTY_LISTINGS.map((prop) => {
            const deposit = (prop.price * prop.depositPercent) / 100;
            return (
              <div
                key={prop.id}
                className="rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline overflow-hidden flex flex-col"
              >
                <ResilientImage
                  src={prop.imageUrl}
                  alt={prop.title}
                  className="w-full h-52 object-cover"
                  fallbackTitle={prop.title}
                  fallbackIcon="home_work"
                />
                <div className="p-gutter-lg flex flex-col gap-gutter-sm">
                  <h3 className="font-title text-title-lg">{prop.title}</h3>
                  <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {prop.location} · {prop.summary}
                  </p>
                  <div className="flex items-center justify-between py-2 border-y border-light-outline dark:border-dark-outline">
                    <span className="font-headline text-title-lg tabular-nums">
                      {formatNaira(prop.price, 0)}
                    </span>
                    <span className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container tabular-nums">
                      {prop.depositPercent}% Deposit: {formatNaira(deposit, 0)}
                    </span>
                  </div>
                  <button
                    type="button"
                    onClick={() => applyPropertyFinancing(prop.title, deposit)}
                    className="py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
                  >
                    Request Financing Schedule
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </section>
    );
  }

  if (section === 'fund') {
    return (
      <section className="max-w-xl rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md">
        <h2 className="font-headline text-headline-md">Fund Your Account</h2>
        <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
          Top up account {profile.accountNumber} instantly via NIP transfer or debit card.
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (fundAccount(Number(fundAmt) || 0, fundMethod)) {
              setCustomerSection('dashboard');
            }
          }}
          className="flex flex-col gap-gutter-md"
        >
          <label className="flex flex-col gap-1">
            <span className="font-label text-label-lg">Amount (₦)</span>
            <input
              type="number"
              min={500}
              value={fundAmt}
              onChange={(e) => setFundAmt(e.target.value)}
              className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2.5 font-mono text-mono-md tabular-nums"
            />
          </label>
          <label className="flex flex-col gap-1">
            <span className="font-label text-label-lg">Funding Channel</span>
            <select
              value={fundMethod}
              onChange={(e) => setFundMethod(e.target.value)}
              className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2.5 font-body text-body-md"
            >
              <option value="NIP Bank Transfer">NIP Bank Transfer</option>
              <option value="Verve / Mastercard">Debit Card (Verve / Mastercard)</option>
              <option value="USSD *737#">USSD Bank Code</option>
            </select>
          </label>
          <button
            type="submit"
            className="py-3 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
          >
            Confirm Funding
          </button>
        </form>
      </section>
    );
  }

  if (section === 'withdraw') {
    return (
      <section className="max-w-xl rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md">
        <h2 className="font-headline text-headline-md">Withdraw Money</h2>
        <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant tabular-nums">
          Available Balance: {formatNaira(balance)}
        </p>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (withdrawMoney(Number(withdrawAmt) || 0, withdrawBank, withdrawAcct)) {
              setCustomerSection('dashboard');
            }
          }}
          className="flex flex-col gap-gutter-md"
        >
          <label className="flex flex-col gap-1">
            <span className="font-label text-label-lg">Withdrawal Amount (₦)</span>
            <input
              type="number"
              min={500}
              value={withdrawAmt}
              onChange={(e) => setWithdrawAmt(e.target.value)}
              className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2.5 font-mono text-mono-md tabular-nums"
            />
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg">Destination Bank</span>
              <select
                value={withdrawBank}
                onChange={(e) => setWithdrawBank(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2.5 font-body text-body-md"
              >
                <option value="GTBank">GTBank</option>
                <option value="Zenith Bank">Zenith Bank</option>
                <option value="Access Bank">Access Bank</option>
                <option value="First Bank">First Bank</option>
              </select>
            </label>
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg">Account Number</span>
              <input
                type="text"
                maxLength={10}
                value={withdrawAcct}
                onChange={(e) => setWithdrawAcct(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2.5 font-mono text-mono-md tabular-nums"
              />
            </label>
          </div>
          <button
            type="submit"
            className="py-3 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
          >
            Submit Withdrawal
          </button>
        </form>
      </section>
    );
  }

  if (section === 'send') {
    return (
      <section className="max-w-xl rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md">
        <h2 className="font-headline text-headline-md">Send Money (NIP Transfer)</h2>
        <div className="flex flex-wrap gap-2">
          {beneficiaries.map((b) => (
            <button
              key={b.id}
              type="button"
              onClick={() => {
                setSendName(b.name);
                setSendBank(b.bank);
                setSendAcct(b.accountNumber);
              }}
              className="px-3 py-1.5 rounded border border-light-outline dark:border-dark-outline font-label text-label-sm hover:border-light-primary dark:hover:border-dark-primary"
            >
              {b.name} · {b.bank}
            </button>
          ))}
        </div>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (sendMoney(Number(sendAmt) || 0, sendName, sendBank, sendAcct, sendNote)) {
              setCustomerSection('dashboard');
            }
          }}
          className="flex flex-col gap-gutter-md"
        >
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg">Recipient Name</span>
              <input
                type="text"
                required
                value={sendName}
                onChange={(e) => setSendName(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-body text-body-md"
              />
            </label>
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg">Bank</span>
              <input
                type="text"
                required
                value={sendBank}
                onChange={(e) => setSendBank(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-body text-body-md"
              />
            </label>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg">Account Number</span>
              <input
                type="text"
                maxLength={10}
                required
                value={sendAcct}
                onChange={(e) => setSendAcct(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-mono text-mono-md tabular-nums"
              />
            </label>
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg">Amount (₦)</span>
              <input
                type="number"
                min={100}
                required
                value={sendAmt}
                onChange={(e) => setSendAmt(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-mono text-mono-md tabular-nums"
              />
            </label>
          </div>
          <label className="flex flex-col gap-1">
            <span className="font-label text-label-lg">Narration</span>
            <input
              type="text"
              value={sendNote}
              onChange={(e) => setSendNote(e.target.value)}
              className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-body text-body-md"
            />
          </label>
          <button
            type="submit"
            className="py-3 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
          >
            Send Money Now
          </button>
        </form>
      </section>
    );
  }

  if (section === 'bills') {
    return (
      <section className="max-w-xl rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md">
        <h2 className="font-headline text-headline-md">Bill Payments</h2>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (payBill(Number(billAmt) || 0, biller, billRef)) {
              setCustomerSection('dashboard');
            }
          }}
          className="flex flex-col gap-gutter-md"
        >
          <label className="flex flex-col gap-1">
            <span className="font-label text-label-lg">Biller Category</span>
            <select
              value={biller}
              onChange={(e) => setBiller(e.target.value)}
              className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2.5 font-body text-body-md"
            >
              <option value="EKEDC Prepaid Electricity">EKEDC Prepaid Electricity</option>
              <option value="MTN Airtime & Data">MTN Airtime &amp; Data</option>
              <option value="DSTV Compact Bouquet">DSTV Compact Bouquet</option>
              <option value="LAWMA Waste Utility">LAWMA Waste Utility</option>
            </select>
          </label>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-gutter-md">
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg">Meter / Smartcard / Phone</span>
              <input
                type="text"
                required
                value={billRef}
                onChange={(e) => setBillRef(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-mono text-mono-md tabular-nums"
              />
            </label>
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg">Amount (₦)</span>
              <input
                type="number"
                min={100}
                required
                value={billAmt}
                onChange={(e) => setBillAmt(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-mono text-mono-md tabular-nums"
              />
            </label>
          </div>
          <button
            type="submit"
            className="py-3 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
          >
            Pay Bill
          </button>
        </form>
      </section>
    );
  }

  if (section === 'beneficiaries') {
    return (
      <section className="flex flex-col gap-gutter-lg">
        <h2 className="font-headline text-headline-md">Saved Beneficiaries</h2>
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
          <div className="lg:col-span-7 rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline divide-y divide-light-outline dark:divide-dark-outline">
            {visibleBeneficiaries.map((b) => (
              <div key={b.id} className="p-gutter-md flex items-center justify-between gap-2">
                <div>
                  <p className="font-title text-title-md">{b.name}</p>
                  <p className="font-mono text-mono-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {b.bank} · {b.accountNumber}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setSendName(b.name);
                    setSendBank(b.bank);
                    setSendAcct(b.accountNumber);
                    setCustomerSection('send');
                  }}
                  className="px-3 py-1.5 rounded border border-light-outline dark:border-dark-outline font-label text-label-sm text-light-primary dark:text-dark-on-primary-container"
                >
                  Send Money
                </button>
              </div>
            ))}
          </div>
          <Pagination page={beneficiaryPage} pageCount={beneficiaryPageCount} total={beneficiaries.length} pageSize={beneficiaryPageSize} onPageChange={setBeneficiaryPage} className="lg:col-span-7" />
          <div className="lg:col-span-5 rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md">
            <h3 className="font-headline text-title-lg">Add Beneficiary</h3>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (!newBenName.trim() || !newBenAcct.trim()) return;
                addBeneficiary(newBenName.trim(), newBenBank, newBenAcct.trim());
                setNewBenName('');
                setNewBenAcct('');
              }}
              className="flex flex-col gap-gutter-sm"
            >
              <input
                type="text"
                required
                placeholder="Account Holder Name"
                value={newBenName}
                onChange={(e) => setNewBenName(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-body text-body-md"
              />
              <input
                type="text"
                required
                placeholder="Bank Name"
                value={newBenBank}
                onChange={(e) => setNewBenBank(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-body text-body-md"
              />
              <input
                type="text"
                required
                maxLength={10}
                placeholder="10-digit Account Number"
                value={newBenAcct}
                onChange={(e) => setNewBenAcct(e.target.value)}
                className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-mono text-mono-md tabular-nums"
              />
              <button
                type="submit"
                className="py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
              >
                Save Beneficiary
              </button>
            </form>
          </div>
        </div>
      </section>
    );
  }

  if (section === 'statements') {
    return (
      <section className="max-w-2xl rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md">
        <h2 className="font-headline text-headline-md">Official Account Statements</h2>
        <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
          Download verified transaction statements for account {profile.accountNumber} ({profile.firstName}{' '}
          {profile.lastName}).
        </p>
        <div className="rounded border border-light-outline dark:border-dark-outline p-gutter-md flex items-center justify-between">
          <div>
            <p className="font-title text-title-md">Q4 2026 Full Ledger Statement (CSV)</p>
            <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
              {transactions.length} recorded transactions · Generated Dec 09, 2026
            </p>
          </div>
          <button
            type="button"
            onClick={downloadStatementCsv}
            className="inline-flex items-center gap-2 px-4 py-2 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
          >
            <span className="material-symbols-outlined text-[18px]">download</span>
            <span>Download CSV</span>
          </button>
        </div>
      </section>
    );
  }

  if (section === 'security') {
    return (
      <section className="max-w-2xl rounded-md fs-card border p-gutter-lg flex flex-col gap-gutter-md">
        <h2 className="font-headline text-headline-md">Security &amp; Display Settings</h2>
        <div className="divide-y divide-light-outline dark:divide-dark-outline">
          <div className="py-3 flex flex-wrap items-center justify-between gap-4">
            <div>
              <p className="font-title text-title-md">Appearance Mode</p>
              <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Select your personal viewing mode (Light, Dark, or System Default).
              </p>
            </div>
            <div className="inline-flex rounded border border-light-outline dark:border-dark-outline p-0.5 bg-light-background dark:bg-dark-background">
              {(
                [
                  { id: 'light', label: 'Light' },
                  { id: 'dark', label: 'Dark' },
                  { id: 'system', label: 'System' },
                ] as const
              ).map((opt) => (
                <button
                  key={opt.id}
                  type="button"
                  onClick={() => setThemePreference(opt.id)}
                  className={`px-3 py-1.5 rounded-sm font-label text-label-sm transition-colors ${
                    themePreference === opt.id
                      ? 'fs-btn-primary font-semibold'
                      : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>
          <div className="py-3 flex items-center justify-between gap-4">
            <div>
              <p className="font-title text-title-md">Two-Factor Authentication (2FA)</p>
              <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Require security verification on unrecognized devices.
              </p>
            </div>
            <button
              type="button"
              onClick={() =>
                updateSecuritySettings({ twoFactorEnabled: !profile.twoFactorEnabled })
              }
              className={`px-3 py-1.5 rounded font-label text-label-sm inline-flex items-center gap-1 ${
                profile.twoFactorEnabled
                  ? 'bg-light-primary-container dark:bg-dark-primary-container text-light-on-primary-container dark:text-dark-on-primary-container'
                  : 'border border-light-outline dark:border-dark-outline'
              }`}
            >
              <span className="material-symbols-outlined text-[14px]" aria-hidden="true">
                {profile.twoFactorEnabled ? 'verified_user' : 'shield'}
              </span>
              {profile.twoFactorEnabled ? 'Enabled' : 'Disabled'}
            </button>
          </div>
          <div className="py-3 flex items-center justify-between gap-4">
            <div>
              <p className="font-title text-title-md">6-Digit Transaction PIN</p>
              <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Required for NIP transfers, bill payments, and withdrawals.
              </p>
            </div>
            <button
              type="button"
              onClick={() => updateSecuritySettings({ pinSet: true })}
              className="px-3 py-1.5 rounded border border-light-outline dark:border-dark-outline font-label text-label-sm"
            >
              {profile.pinSet ? 'Active (Rotate PIN)' : 'Set PIN'}
            </button>
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className="max-w-2xl rounded-md bg-light-surface dark:bg-dark-surface border border-light-outline dark:border-dark-outline p-gutter-lg flex flex-col gap-gutter-md">
      <h2 className="font-headline text-headline-md">Help &amp; Support</h2>
      <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
        Reach the Atbridge Technologies Limited operations desk at Atbridgetech@gmail.com or
        submit a ticket below.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          if (!supportMsg.trim()) return;
          pushToast('Support ticket logged (#FS-SUP-409). We will reply within 2 hours.');
          setSupportMsg('');
        }}
        className="flex flex-col gap-gutter-sm"
      >
        <textarea
          rows={4}
          required
          value={supportMsg}
          onChange={(e) => setSupportMsg(e.target.value)}
          placeholder="Describe your account, savings, loan, or transfer question..."
          className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background px-3 py-2 font-body text-body-md"
        />
        <button
          type="submit"
          className="self-start px-5 py-2.5 rounded bg-light-primary dark:bg-dark-primary text-light-on-primary dark:text-dark-on-primary font-label text-label-lg"
        >
          Submit Support Ticket
        </button>
      </form>
    </section>
  );
};

