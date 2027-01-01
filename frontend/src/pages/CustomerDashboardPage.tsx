import React, { useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { BrandLogo } from '../components/BrandLogo';
import { CustomerThriftPage } from './CustomerThriftPage';
import { useEffect } from 'react';
import { formatNaira } from '../data/finserveData';
import { ResilientImage } from '../components/ResilientImage';
import { CustomerSubViews } from '../components/CustomerSubViews';
import { CustomerLoanCentrePages } from './CustomerLoanCentrePages';
import { CustomerSection } from '../types';
import { CustomerKycPage } from './CustomerKycPage';
import { CustomerPropertyPage } from './CustomerPropertyPage';
import { CustomerCommunicationPage } from './CustomerCommunicationPage';
import { getOnboarding, logoutCustomer, OnboardingProgress } from '../lib/api';

const onboardingStageLabel = (progress: OnboardingProgress | null) => {
  if (!progress) return 'Account status unavailable';
  if (progress.kyc_status === 'verified') return 'KYC Verified';
  if (progress.kyc_status === 'additional_information') return 'Action Required';
  if (progress.kyc_status === 'reverification_required') return 'Reverification Required';
  if (progress.kyc_status === 'rejected') return 'KYC Rejected';
  if (progress.kyc_status === 'under_review') return 'KYC Under Review';
  if (progress.onboarding_status === 'submitted') return 'KYC Pending Review';
  if (progress.onboarding_status === 'ready_to_submit') return 'Ready to Submit';
  return 'Onboarding Incomplete';
};

const ACTIVITY_SERIES: Record<
  'Weekly' | 'Monthly' | 'Yearly',
  {
    labels: string[];
    received: number[];
    spent: number[];
    growthPoints: string;
    receivedLabel: string;
    spentLabel: string;
    growthLabel: string;
  }
> = {
  Weekly: {
    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'],
    received: [45, 70, 55, 90, 110, 80],
    spent: [30, 42, 38, 50, 62, 35],
    growthPoints: '88,142 183,134 278,125 373,110 468,96 563,82',
    receivedLabel: '₦185k',
    spentLabel: '₦78k',
    growthLabel: '+₦42k',
  },
  Monthly: {
    labels: ['Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
    received: [95, 115, 102, 128, 122, 140],
    spent: [60, 70, 75, 65, 78, 58],
    growthPoints: '88,132 183,118 278,105 373,88 468,72 563,54',
    receivedLabel: '₦640k',
    spentLabel: '₦310k',
    growthLabel: '+₦185k',
  },
  Yearly: {
    labels: ['2021', '2022', '2023', '2024', '2025', '2026'],
    received: [62, 78, 92, 110, 126, 145],
    spent: [45, 52, 60, 66, 72, 64],
    growthPoints: '88,148 183,130 278,112 373,92 468,68 563,40',
    receivedLabel: '₦4.8M',
    spentLabel: '₦2.1M',
    growthLabel: '+₦1.4M',
  },
};

const CUSTOMER_LOAN_NAV_ITEMS: Array<{
  section: CustomerSection;
  label: string;
  icon: string;
  moduleKey: string;
}> = [
  { section: 'loan-overview', label: 'Loan Centre', icon: 'space_dashboard', moduleKey: 'loan-management' },
  { section: 'loan-products', label: 'Available Products', icon: 'inventory_2', moduleKey: 'loan-products' },
  { section: 'loan-applications', label: 'My Applications', icon: 'description', moduleKey: 'loan-applications' },
  { section: 'offer-letters', label: 'Offer Letters', icon: 'mark_email_read', moduleKey: 'offer-letters' },
  { section: 'active-loans', label: 'Active Loans', icon: 'account_balance_wallet', moduleKey: 'active-loans' },
  { section: 'repayment-schedule', label: 'Repayment Schedule', icon: 'calendar_month', moduleKey: 'repayments' },
  { section: 'repayment-history', label: 'Repayment History', icon: 'history', moduleKey: 'repayments' },
  { section: 'loan-history', label: 'Loan History', icon: 'manage_search', moduleKey: 'repayments' },
  { section: 'settled-loans', label: 'Settled Loans', icon: 'task_alt', moduleKey: 'settled-loans' },
];

const CUSTOMER_NAV_ACTIVE_SECTIONS: Partial<Record<CustomerSection, CustomerSection[]>> = {
  'loan-products': ['loan-products', 'loan-product-detail'],
  'loan-applications': ['loan-applications', 'loan-application-detail'],
  'offer-letters': ['offer-letters', 'offer-detail'],
  'active-loans': ['active-loans', 'active-loan-detail'],
};

export const CustomerDashboardPage: React.FC = () => {
  const {
    navigate,
    customerSection,
    customerProductId,
    customerApplicationId,
    customerLoanId,
    setCustomerSection,
    theme,
    toggleTheme,
    activeThemeConfig,
    profile,
    balance,
    savingsGoals,
    thriftPlans,
    loans,
    transactions,
    notifications,
    markNotificationsRead,
    addToSavingsGoal,
    createSavingsGoal,
    makeLoanRepayment,
    fundAccount,
    pushToast,
    moduleAvailable,
  } = useApp();

  // Dashboard content follows the same portal module configuration as the
  // sidebar. When an administrator disables a customer module, its dashboard
  // cards and actions disappear as well instead of leaving dead links behind.
  const dashboardModules = {
    funding: moduleAvailable('customer-funding'),
    withdrawals: moduleAvailable('customer-withdrawals'),
    transfers: moduleAvailable('customer-transfers'),
    savings: moduleAvailable('savings-thrift'),
    loanProducts: moduleAvailable('loan-products'),
    bills: moduleAvailable('customer-bills'),
    transactions: moduleAvailable('customer-transactions'),
    thrift: moduleAvailable('thrift-management'),
    activeLoans: moduleAvailable('active-loans'),
    repayments: moduleAvailable('repayments'),
  };
  const showQuickActions = dashboardModules.funding || dashboardModules.withdrawals || dashboardModules.transfers || dashboardModules.savings || dashboardModules.loanProducts || dashboardModules.bills;
  const showSummary = dashboardModules.savings || dashboardModules.thrift || dashboardModules.activeLoans || dashboardModules.repayments;
  const showActivity = dashboardModules.transactions;
  const showRecentTransactions = dashboardModules.transactions;
  const showSavingsGoals = dashboardModules.savings;

  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [balanceHidden, setBalanceHidden] = useState(false);
  const [copiedAcct, setCopiedAcct] = useState(false);
  const [activityRange, setActivityRange] = useState<'Weekly' | 'Monthly' | 'Yearly'>('Monthly');
  const [notifOpen, setNotifOpen] = useState(false);
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const [onboardingProgress, setOnboardingProgress] = useState<OnboardingProgress | null>(null);
  const [onboardingReminderOpen, setOnboardingReminderOpen] = useState(false);
  const loanSections: CustomerSection[] = [
    'loan-overview',
    'loan-products',
    'loan-product-detail',
    'loan-apply',
    'loan-applications',
    'loan-application-detail',
    'offer-letters',
    'offer-detail',
    'active-loans',
    'active-loan-detail',
    'repayment-schedule',
    'repayment-history',
    'loan-history',
    'settled-loans',
  ];
  const isLoanSection = customerSection === 'loans' || loanSections.includes(customerSection);

  // Quick modal states
  const [modalType, setModalType] = useState<
    null | 'fund' | 'withdraw' | 'send' | 'bills' | 'new-goal' | 'repay' | 'topup-goal'
  >(null);
  const [activeGoalId, setActiveGoalId] = useState<string>('');
  const [activeLoanId, setActiveLoanId] = useState<string>('');
  const [modalAmount, setModalAmount] = useState('15000');
  const [newGoalName, setNewGoalName] = useState('Rent Reserve');
  const [newGoalType, setNewGoalType] = useState<'Regular' | 'Target' | 'Fixed'>('Target');
  const [newGoalTarget, setNewGoalTarget] = useState('400000');

  useEffect(() => {
    if (!profile.email) return undefined;
    let active = true;
    void getOnboarding().then((state) => {
      if (!active) return;
      const progress = state.progress;
      setOnboardingProgress(progress);
      const needsAction = !progress.onboarding_submitted && progress.onboarding_status !== 'completed';
      const reminderKey = `atbridge-onboarding-reminder:${profile.email.toLowerCase()}`;
      if (needsAction && typeof window !== 'undefined' && !window.sessionStorage.getItem(reminderKey)) {
        window.sessionStorage.setItem(reminderKey, '1');
        setOnboardingReminderOpen(true);
      }
    }).catch(() => undefined);
    return () => { active = false; };
  }, [profile.email]);

  useEffect(() => {
    const moduleBySection: Partial<Record<CustomerSection, string>> = {
      accounts: 'customer-accounts',
      transactions: 'customer-transactions',
      savings: 'savings-thrift',
      thrift: 'thrift-management',
      property: 'property-financing',
      fund: 'customer-funding',
      withdraw: 'customer-withdrawals',
      send: 'customer-transfers',
      bills: 'customer-bills',
      beneficiaries: 'customer-beneficiaries',
      statements: 'customer-statements',
      security: 'customer-security',
      support: 'customer-support',
      kyc: 'kyc',
      loans: 'loan-management',
      'loan-overview': 'loan-management',
      'loan-products': 'loan-products',
      'loan-product-detail': 'loan-products',
      'loan-apply': 'loan-applications',
      'loan-applications': 'loan-applications',
      'loan-application-detail': 'loan-applications',
      'offer-letters': 'offer-letters',
      'offer-detail': 'offer-letters',
      'active-loans': 'active-loans',
      'active-loan-detail': 'active-loans',
      'repayment-schedule': 'repayments',
      'repayment-history': 'repayments',
      'loan-history': 'repayments',
      'settled-loans': 'settled-loans',
    };
    const moduleKey = moduleBySection[customerSection];
    if (moduleKey && !moduleAvailable(moduleKey)) {
      pushToast('This customer module is currently unavailable.', 'warning');
      setCustomerSection('dashboard');
    }
  }, [customerSection, moduleAvailable, pushToast, setCustomerSection]);

  const unreadCount = notifications.filter((n) => !n.read).length;
  const totalSavings = savingsGoals.reduce((acc, g) => acc + g.saved, 0);
  const totalThrift = thriftPlans.reduce((acc, p) => acc + p.totalContributed, 0);
  const activeLoan = loans.find((l) => l.status === 'Active') ?? loans[0];
  const totalActiveLoans = loans
    .filter((l) => l.status === 'Active')
    .reduce((acc, l) => acc + l.principal, 0);

  const series = useMemo(() => {
    const staticSeries = ACTIVITY_SERIES[activityRange];
    const now = new Date();
    const labels: string[] = [];
    const received = Array(6).fill(0) as number[];
    const spent = Array(6).fill(0) as number[];
    const periods = Array.from({ length: 6 }, (_, index) => {
      const date = new Date(now);
      if (activityRange === 'Weekly') date.setDate(now.getDate() - (5 - index));
      if (activityRange === 'Monthly') date.setMonth(now.getMonth() - (5 - index), 1);
      if (activityRange === 'Yearly') date.setFullYear(now.getFullYear() - (5 - index), 0, 1);
      return date;
    });

    periods.forEach((date) => {
      labels.push(
        activityRange === 'Weekly'
          ? date.toLocaleDateString('en-NG', { weekday: 'short' })
          : activityRange === 'Monthly'
            ? date.toLocaleDateString('en-NG', { month: 'short' })
            : String(date.getFullYear()),
      );
    });

    transactions.forEach((transaction) => {
      const date = new Date(transaction.timestamp);
      const index = periods.findIndex((period) =>
        activityRange === 'Weekly'
          ? date.toDateString() === period.toDateString()
          : activityRange === 'Monthly'
            ? date.getFullYear() === period.getFullYear() && date.getMonth() === period.getMonth()
            : date.getFullYear() === period.getFullYear(),
      );
      if (index >= 0) {
        if (transaction.amount >= 0) received[index] += transaction.amount;
        else spent[index] += Math.abs(transaction.amount);
      }
    });

    const maxValue = Math.max(...received, ...spent, 1);
    const scale = 140 / maxValue;
    const growthPoints = received.map((_, index) => {
      const net = received.slice(0, index + 1).reduce((sum, value) => sum + value, 0) - spent.slice(0, index + 1).reduce((sum, value) => sum + value, 0);
      return `${88 + index * 95},${170 - Math.max(0, Math.min(140, net * scale))}`;
    }).join(' ');
    const receivedTotal = received.reduce((sum, value) => sum + value, 0);
    const spentTotal = spent.reduce((sum, value) => sum + value, 0);
    const netTotal = receivedTotal - spentTotal;
    return {
      ...staticSeries,
      labels,
      received: received.map((value) => Math.round(value * scale)),
      spent: spent.map((value) => Math.round(value * scale)),
      growthPoints,
      receivedLabel: formatNaira(receivedTotal, 0),
      spentLabel: formatNaira(spentTotal, 0),
      growthLabel: `${netTotal >= 0 ? '+' : '−'}${formatNaira(netTotal, 0)}`,
    };
  }, [activityRange, transactions]);

  const handleCopyAcct = () => {
    navigator.clipboard?.writeText(profile.accountNumber).catch(() => {});
    setCopiedAcct(true);
    pushToast('Account number copied to clipboard.', 'info');
    setTimeout(() => setCopiedAcct(false), 1500);
  };

  const openTopupGoal = (goalId: string) => {
    setActiveGoalId(goalId);
    setModalAmount('15000');
    setModalType('topup-goal');
  };

  const openRepayLoan = (loanId: string) => {
    setActiveLoanId(loanId);
    setModalAmount(String(activeLoan?.nextInstallment ?? 0));
    setModalType('repay');
  };

  const openLoanSection = (section: CustomerSection, ids: { product?: number | null; application?: number | null; loan?: number | null } = {}) => {
    navigate('dashboard', {
      customerSection: section,
      customerProductId: ids.product ?? null,
      customerApplicationId: ids.application ?? null,
      customerLoanId: ids.loan ?? null,
    });
  };

  const resumeOnboarding = () => {
    setOnboardingReminderOpen(false);
    navigate('register');
  };

  const handleLogout = async () => {
    try { await logoutCustomer(); } catch { /* Clear local navigation even if the server is unavailable. */ }
    if (typeof window !== 'undefined' && profile.email) {
      window.sessionStorage.removeItem(`atbridge-onboarding-reminder:${profile.email.toLowerCase()}`);
    }
    navigate('welcome');
  };

  const statusLabel = onboardingStageLabel(onboardingProgress);
  const statusTone = statusLabel === 'KYC Verified'
    ? 'bg-emerald-100 text-emerald-800'
    : statusLabel === 'KYC Rejected'
      ? 'bg-red-100 text-red-800'
      : statusLabel === 'KYC Under Review'
        ? 'bg-blue-100 text-blue-800'
        : 'bg-amber-100 text-amber-800';

  const customerNavModules: Partial<Record<CustomerSection, string>> = {
    accounts: 'customer-accounts',
    transactions: 'customer-transactions',
    savings: 'savings-thrift',
    thrift: 'thrift-management',
    loans: 'loan-management',
    'loan-overview': 'loan-management',
    'loan-products': 'loan-products',
    'loan-product-detail': 'loan-products',
    'loan-apply': 'loan-applications',
    'loan-applications': 'loan-applications',
    'loan-application-detail': 'loan-applications',
    'offer-letters': 'offer-letters',
    'offer-detail': 'offer-letters',
    'active-loans': 'active-loans',
    'active-loan-detail': 'active-loans',
    'repayment-schedule': 'repayments',
    'repayment-history': 'repayments',
    'loan-history': 'repayments',
    'settled-loans': 'settled-loans',
    property: 'property-financing',
    fund: 'customer-funding',
    withdraw: 'customer-withdrawals',
    send: 'customer-transfers',
    bills: 'customer-bills',
    beneficiaries: 'customer-beneficiaries',
    statements: 'customer-statements',
    kyc: 'kyc',
    security: 'customer-security',
    support: 'customer-support',
  };
  const visibleLoanNavItems = CUSTOMER_LOAN_NAV_ITEMS.filter((item) => moduleAvailable(item.moduleKey));
  const showLoanManagement = visibleLoanNavItems.length > 0;
  const isNavItemActive = (section: CustomerSection) => (
    (CUSTOMER_NAV_ACTIVE_SECTIONS[section] ?? [section]).includes(customerSection)
  );
  const navItemClass = (section: CustomerSection) => `${
    isNavItemActive(section)
      ? 'flex items-center gap-gutter-sm px-2.5 py-2 rounded bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)] font-label text-label-lg w-full text-left transition-colors'
      : 'flex items-center gap-gutter-sm px-2.5 py-2 rounded text-light-on-surface-variant dark:text-dark-on-surface-variant hover:bg-[var(--color-menu-hover)] font-body text-body-md w-full text-left transition-colors'
  }${customerNavModules[section] && !moduleAvailable(customerNavModules[section]!) ? ' hidden' : ''}`;

  const hasVisibleModule = (...moduleKeys: string[]) => moduleKeys.some(moduleAvailable);
  const showFinancialServices = hasVisibleModule(
    'savings-thrift',
    'thrift-management',
    'property-financing',
  );
  const showPayments = hasVisibleModule(
    'customer-funding',
    'customer-withdrawals',
    'customer-transfers',
    'customer-bills',
    'customer-beneficiaries',
  );
  const showAccount = hasVisibleModule(
    'customer-statements',
    'kyc',
    'customer-security',
    'customer-support',
  ) || Boolean(
    onboardingProgress
    && !onboardingProgress.onboarding_submitted
    && onboardingProgress.onboarding_status !== 'completed',
  );

  const txIconFor = (category: string) => {
    switch (category) {
      case 'Funding':
        return {
          icon: 'south_west',
          cls: 'bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)]',
        };
      case 'Thrift':
        return {
          icon: 'groups',
          cls: 'fs-elevated text-light-on-surface dark:text-dark-on-surface',
        };
      case 'Loan':
        return {
          icon: 'request_quote',
          cls: 'fs-elevated text-light-on-surface dark:text-dark-on-surface',
        };
      default:
        return {
          icon: 'north_east',
          cls: 'bg-amber-500/15 text-[var(--color-warning)]',
        };
    }
  };

  return (
    <div className="dashboard-shell flex bg-light-background dark:bg-dark-background text-light-on-background dark:text-dark-on-background">
      {/* Collapsible Left Sidebar */}
      <aside
        className={`hidden lg:flex ${
          sidebarCollapsed ? 'w-20' : 'w-64'
        } dashboard-sidebar fs-sidebar border-r flex-col justify-between transition-all duration-surface-enter`}
      >
        <div className="sidebar-header shrink-0 flex flex-col gap-gutter-md p-gutter-md">
          {/* Brand Header */}
          <div className="flex items-center justify-between px-2 py-1">
            <button
              type="button"
              onClick={() => navigate('home')}
              className="flex items-center gap-gutter-sm text-left"
            >
              <BrandLogo compact symbolOnly imageClassName="h-7 w-7" />
              {!sidebarCollapsed && (
                <div>
                  <span className="font-headline text-title-md text-light-on-surface dark:text-dark-on-surface block leading-none">
                    {activeThemeConfig.branding.brandName}
                  </span>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    Personal Banking
                  </span>
                </div>
              )}
            </button>
            <button
              type="button"
              onClick={() => setSidebarCollapsed((c) => !c)}
              aria-label="Collapse sidebar"
              className="p-1.5 rounded hover:bg-[var(--color-menu-hover)] text-light-on-surface-variant dark:text-dark-on-surface-variant"
            >
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                menu_open
              </span>
            </button>
          </div>

        </div>

        {/* Navigation Groups */}
          <div className="sidebar-navigation customer-sidebar-scroll px-gutter-md pb-gutter-md">
          <nav aria-label="Customer Navigation" className="flex flex-col gap-gutter-md">
            {/* MAIN */}
            <div className="flex flex-col gap-1">
              {!sidebarCollapsed && (
                <span className="px-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  MAIN
                </span>
              )}
              <button
                type="button"
                onClick={() => setCustomerSection('dashboard')}
                className={navItemClass('dashboard')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  dashboard
                </span>
                {!sidebarCollapsed && <span>Dashboard</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('accounts')}
                className={navItemClass('accounts')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  account_balance_wallet
                </span>
                {!sidebarCollapsed && <span>My Accounts</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('transactions')}
                className={navItemClass('transactions')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  receipt_long
                </span>
                {!sidebarCollapsed && <span>Transactions</span>}
              </button>
            </div>

            {/* FINANCIAL SERVICES */}
            {showFinancialServices && <div className="flex flex-col gap-1">
              {!sidebarCollapsed && (
                <span className="px-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  FINANCIAL SERVICES
                </span>
              )}
              <button
                type="button"
                onClick={() => setCustomerSection('savings')}
                className={navItemClass('savings')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  savings
                </span>
                {!sidebarCollapsed && <span>Savings</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('thrift')}
                className={navItemClass('thrift')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  groups
                </span>
                {!sidebarCollapsed && <span>Thrift Management</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('property')}
                className={navItemClass('property')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  home_work
                </span>
                {!sidebarCollapsed && <span>Property Financing</span>}
              </button>
            </div>}

            {/* LOAN MANAGEMENT */}
            {showLoanManagement && <div className="flex flex-col gap-1">
              {!sidebarCollapsed && (
                <span className="px-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  LOAN MANAGEMENT
                </span>
              )}
              {visibleLoanNavItems.map(({ section, label, icon }) => (
                <button key={section} type="button" onClick={() => openLoanSection(section)} className={navItemClass(section)}>
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">{icon}</span>
                  {!sidebarCollapsed && <span className="truncate">{label}</span>}
                </button>
              ))}
            </div>}

            {/* PAYMENTS */}
            {showPayments && <div className="flex flex-col gap-1">
              {!sidebarCollapsed && (
                <span className="px-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  PAYMENTS
                </span>
              )}
              <button
                type="button"
                onClick={() => setCustomerSection('fund')}
                className={navItemClass('fund')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  add_card
                </span>
                {!sidebarCollapsed && <span>Fund Account</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('withdraw')}
                className={navItemClass('withdraw')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  payments
                </span>
                {!sidebarCollapsed && <span>Withdraw Money</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('send')}
                className={navItemClass('send')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  send
                </span>
                {!sidebarCollapsed && <span>Send Money</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('bills')}
                className={navItemClass('bills')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  bolt
                </span>
                {!sidebarCollapsed && <span>Bill Payments</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('beneficiaries')}
                className={navItemClass('beneficiaries')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  contacts
                </span>
                {!sidebarCollapsed && <span>Beneficiaries</span>}
              </button>
            </div>}

            {/* ACCOUNT */}
            {showAccount && <div className="flex flex-col gap-1">
              {!sidebarCollapsed && (
                <span className="px-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                  ACCOUNT
                </span>
              )}
              <button
                type="button"
                onClick={() => setCustomerSection('statements')}
                className={navItemClass('statements')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  description
                </span>
                {!sidebarCollapsed && <span>Statements</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('kyc')}
                className={navItemClass('kyc')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">verified_user</span>
                {!sidebarCollapsed && <span>KYC Verification</span>}
              </button>
              {onboardingProgress && !onboardingProgress.onboarding_submitted && onboardingProgress.onboarding_status !== 'completed' && (
                <button type="button" onClick={resumeOnboarding} className={navItemClass('dashboard')}>
                  <span className="material-symbols-outlined text-[20px]" aria-hidden="true">edit_note</span>
                  {!sidebarCollapsed && <span>Complete Onboarding · {onboardingProgress.completion_percent}%</span>}
                </button>
              )}
              <button
                type="button"
                onClick={() => setCustomerSection('security')}
                className={navItemClass('security')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  shield
                </span>
                {!sidebarCollapsed && <span>Security Settings</span>}
              </button>
              <button
                type="button"
                onClick={() => setCustomerSection('support')}
                className={navItemClass('support')}
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  support_agent
                </span>
                {!sidebarCollapsed && <span>Help and Support</span>}
              </button>
              <button type="button" onClick={() => setCustomerSection('communication')} className={navItemClass('communication')}>
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">notifications</span>
                {!sidebarCollapsed && <span>Communication Preferences</span>}
              </button>
            </div>}
          </nav>
        </div>

        <div className="sidebar-footer shrink-0 p-gutter-md border-t border-light-outline dark:border-dark-outline">
          <button
            type="button"
            onClick={() => void handleLogout()}
            className="w-full flex items-center gap-gutter-sm px-2.5 py-2 rounded text-[var(--color-danger)] hover:bg-red-500/10 font-label text-label-lg"
          >
            <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
              logout
            </span>
            {!sidebarCollapsed && <span>Logout</span>}
          </button>
        </div>
      </aside>

      {/* Main Workspace */}
      <div className="dashboard-workspace flex-1 flex flex-col min-w-0 pb-20 lg:pb-0">
        {/* Top Navigation Bar (Responsive Desktop + Mobile) */}
        <header className="dashboard-header relative z-30 fs-header border-b px-gutter-md lg:px-gutter-lg py-3 flex items-center justify-between gap-gutter-md">
          {/* Mobile Greeting + Avatar */}
          <div className="flex lg:hidden items-center gap-gutter-sm">
            <ResilientImage
              src={profile.avatarUrl}
              alt={`${profile.firstName} ${profile.lastName}`}
              className="w-9 h-9 rounded-full object-cover border border-light-outline dark:border-dark-outline"
              fallbackTitle={profile.firstName[0]}
              fallbackIcon="person"
            />
            <div>
              <p className="font-headline text-title-md text-light-on-surface dark:text-dark-on-surface leading-tight">
                Good morning, {profile.firstName}
              </p>
              <span className="font-label text-label-sm text-[var(--color-primary)]">
                {statusLabel}
              </span>
            </div>
          </div>

          {/* Desktop Greeting + KYC Pill */}
          <div className="hidden lg:flex items-center gap-gutter-md">
            <div>
              <h1 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                Good morning, {profile.firstName}.
              </h1>
              <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Here is an overview of your finances.
              </p>
            </div>
            <button
              type="button"
              onClick={() => onboardingProgress?.onboarding_submitted ? setCustomerSection('kyc') : resumeOnboarding()}
              className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-sm font-label text-label-sm hover:opacity-80 ${statusTone}`}
              aria-label={`View ${statusLabel}`}
            >
              <span className="material-symbols-outlined text-[14px]" aria-hidden="true">
                verified
              </span>
              {statusLabel}
            </button>
          </div>

          <div className="flex items-center gap-gutter-sm relative">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Switch light or dark theme"
              className="inline-flex items-center justify-center w-9 h-9 lg:w-10 lg:h-10 rounded border border-light-outline dark:border-dark-outline fs-btn-secondary"
            >
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                {theme === 'dark' ? 'light_mode' : 'dark_mode'}
              </span>
            </button>

            <div className="relative">
              <button
                type="button"
                onClick={() => {
                  setNotifOpen((o) => !o);
                  setProfileMenuOpen(false);
                  markNotificationsRead();
                }}
                aria-label="Notifications"
                className="relative inline-flex items-center justify-center w-9 h-9 lg:w-10 lg:h-10 rounded border border-light-outline dark:border-dark-outline fs-btn-secondary"
              >
                <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                  notifications
                </span>
                {unreadCount > 0 && (
                  <span className="w-2 h-2 rounded-full bg-[var(--color-danger)] absolute top-2 right-2.5" />
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-md fs-modal border shadow-md p-gutter-md z-40 flex flex-col gap-2">
                  <div className="flex items-center justify-between pb-2 border-b border-light-outline dark:border-dark-outline">
                    <span className="font-title text-title-md">Notifications</span>
                    <button
                      type="button"
                      onClick={() => setNotifOpen(false)}
                      className="font-label text-label-sm text-light-primary dark:text-dark-on-primary-container"
                    >
                      Close
                    </button>
                  </div>
                  {notifications.map((n) => (
                    <div
                      key={n.id}
                      className="py-1.5 border-b last:border-b-0 border-light-outline dark:border-dark-outline"
                    >
                      <p className="font-body text-body-md">{n.text}</p>
                      <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                        {n.time}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="hidden lg:block relative">
              <button
                type="button"
                onClick={() => {
                  setProfileMenuOpen((o) => !o);
                  setNotifOpen(false);
                }}
                className="flex items-center gap-gutter-sm pl-gutter-sm border-l border-light-outline dark:border-dark-outline text-left"
              >
                <ResilientImage
                  src={profile.avatarUrl}
                  alt={`${profile.firstName} ${profile.lastName}`}
                  className="w-9 h-9 rounded-full object-cover border border-light-outline dark:border-dark-outline"
                  fallbackTitle={profile.firstName[0]}
                  fallbackIcon="person"
                />
                <div className="hidden md:flex flex-col">
                  <span className="font-label text-label-lg text-light-on-surface dark:text-dark-on-surface leading-tight">
                    {profile.firstName} {profile.lastName}
                  </span>
                  <span className="font-mono text-mono-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {profile.accountNumber}
                  </span>
                </div>
                <span
                  className="material-symbols-outlined text-[18px] text-light-on-surface-variant dark:text-dark-on-surface-variant"
                  aria-hidden="true"
                >
                  expand_more
                </span>
              </button>

              {profileMenuOpen && (
                <div className="absolute right-0 mt-2 w-56 rounded-md fs-modal border shadow-md p-2 z-40 flex flex-col gap-1">
                  <button
                    type="button"
                    onClick={() => {
                      setProfileMenuOpen(false);
                      setCustomerSection('accounts');
                    }}
                    className="px-3 py-2 rounded text-left font-body text-body-md hover:bg-[var(--color-menu-hover)]"
                  >
                    Account &amp; KYC Profile
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setProfileMenuOpen(false);
                      void handleLogout();
                    }}
                    className="px-3 py-2 rounded text-left font-label text-label-lg text-[var(--color-danger)] hover:bg-red-500/10"
                  >
                    Sign Out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Main Dashboard Content */}
        <main className="dashboard-content">
          <div className="p-gutter-md lg:p-gutter-lg flex flex-col gap-gutter-lg max-w-7xl w-full mx-auto">
          {customerSection !== 'dashboard' ? (
            <>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => setCustomerSection('dashboard')}
                  className="inline-flex items-center gap-1 font-label text-label-sm text-light-primary dark:text-dark-on-primary-container hover:underline"
                >
                  <span className="material-symbols-outlined text-[16px]">arrow_back</span>
                  <span>Back to Dashboard</span>
                </button>
              </div>
              {customerSection !== 'kyc' && isLoanSection ? (
                <CustomerLoanCentrePages
                  section={(customerSection === 'loans' ? 'loan-overview' : customerSection) as Exclude<CustomerSection, 'dashboard' | 'accounts' | 'transactions' | 'savings' | 'thrift' | 'loans' | 'property' | 'fund' | 'withdraw' | 'send' | 'bills' | 'beneficiaries' | 'statements' | 'security' | 'support' | 'communication' | 'kyc'>}
                  productId={customerProductId}
                  applicationId={customerApplicationId}
                  loanId={customerLoanId}
                />
              ) : customerSection === 'kyc' ? (
                <CustomerKycPage />
              ) : customerSection === 'thrift' ? (
                <CustomerThriftPage />
              ) : customerSection === 'property' ? (
                <CustomerPropertyPage />
              ) : customerSection === 'communication' ? (
                <CustomerCommunicationPage pushToast={pushToast} />
              ) : (
                <CustomerSubViews
                  section={customerSection}
                  onOpenModal={(type, id) => {
                    if (type === 'send' && id) {
                      openTopupGoal(id);
                    } else if (type === 'repay' && id) {
                      openRepayLoan(id);
                    } else if (type === 'new-goal') {
                      setModalType('new-goal');
                    } else if (type === 'fund') {
                      setModalAmount('50000');
                      setModalType('fund');
                    }
                  }}
                />
              )}
            </>
          ) : (
            <>
              {onboardingProgress && !onboardingProgress.onboarding_submitted && onboardingProgress.onboarding_status !== 'completed' && (
                <section className="fs-card border border-emerald-200 bg-emerald-50 dark:bg-emerald-950/20 dark:border-emerald-800 p-gutter-md lg:p-gutter-lg">
                  <div className="flex flex-col gap-gutter-md md:flex-row md:items-center md:justify-between">
                    <div className="min-w-0">
                      <div className="flex items-center justify-between gap-3">
                        <h2 className="font-title text-title-md text-emerald-900 dark:text-emerald-100">
                          {onboardingProgress.onboarding_status === 'ready_to_submit' ? 'Your profile is ready to submit' : 'Complete your onboarding'}
                        </h2>
                        <span className="shrink-0 rounded-full bg-amber-100 px-2.5 py-1 text-xs font-semibold text-amber-800">{onboardingProgress.completion_percent}%</span>
                      </div>
                      <p className="mt-1 text-sm text-emerald-900/75 dark:text-emerald-100/75">
                        {onboardingProgress.onboarding_status === 'ready_to_submit' ? 'Review your information and submit it for verification.' : 'Complete your remaining information to submit your account for verification.'}
                      </p>
                      <div className="mt-3 h-2 overflow-hidden rounded-full bg-emerald-100 dark:bg-emerald-900/50" role="progressbar" aria-valuenow={onboardingProgress.completion_percent} aria-valuemin={0} aria-valuemax={100}>
                        <div className="h-full rounded-full bg-emerald-700" style={{ width: `${onboardingProgress.completion_percent}%` }} />
                      </div>
                      <p className="mt-2 text-xs text-emerald-900/70 dark:text-emerald-100/70">
                        Next step: {onboardingProgress.incomplete_steps[0]?.label ?? 'Review and submission'}
                      </p>
                      {onboardingProgress.missing_requirements.length > 0 && onboardingProgress.onboarding_status !== 'ready_to_submit' && (
                        <p className="mt-1 text-xs text-emerald-900/70 dark:text-emerald-100/70">Missing: {onboardingProgress.missing_requirements.slice(0, 3).join(', ')}</p>
                      )}
                    </div>
                    <button type="button" onClick={resumeOnboarding} className="shrink-0 rounded bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-emerald-900">
                      {onboardingProgress.onboarding_status === 'ready_to_submit' ? 'Review & Submit' : 'Continue Onboarding'} <span aria-hidden="true">→</span>
                    </button>
                  </div>
                </section>
              )}
              {/* Top Row: Balance Card + Quick Actions */}
              <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg items-stretch">
                {/* Brand Accent Account Balance Card */}
                <div className={`${showQuickActions ? 'lg:col-span-5' : 'lg:col-span-12'} rounded-md fs-brand-panel border p-gutter-lg flex flex-col justify-between gap-gutter-lg relative overflow-hidden`}>
                  <div className="flex items-start justify-between gap-gutter-sm">
                    <div>
                      <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
                        {profile.accountType} · {balance > 0 ? 'Active' : 'No wallet balance recorded'}
                      </span>
                      <div className="flex items-center gap-gutter-sm mt-1">
                        <p className="font-display text-display-lg-mobile md:text-display-lg text-[var(--color-brand-panel-text)] tabular-nums">
                          {balanceHidden ? '₦ ••••••••' : formatNaira(balance)}
                        </p>
                        <button
                          type="button"
                          onClick={() => setBalanceHidden((h) => !h)}
                          aria-label="Toggle balance visibility"
                          className="p-1.5 rounded bg-[var(--color-brand-panel-elevated)] text-[var(--color-brand-panel-text)] hover:opacity-90 transition-opacity"
                        >
                          <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                            {balanceHidden ? 'visibility_off' : 'visibility'}
                          </span>
                        </button>
                      </div>
                    </div>
                    <span className="px-2.5 py-0.5 rounded-sm bg-[var(--color-brand-panel-elevated)] text-premium-gold font-label text-label-sm shrink-0 whitespace-nowrap border border-[var(--color-brand-panel-border)]">
                      {profile.kycTier}
                    </span>
                  </div>

                  <div className="flex flex-wrap items-center justify-between gap-gutter-sm pt-gutter-md border-t border-[var(--color-brand-panel-border)]">
                    <div className="flex items-center gap-gutter-sm">
                      <div>
                        <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)] block">
                          Customer Reference
                        </span>
                        <span className="font-mono text-mono-md text-[var(--color-brand-panel-text)] tabular-nums">
                          {profile.accountNumber}
                        </span>
                      </div>
                      <button
                        type="button"
                        onClick={handleCopyAcct}
                        aria-label="Copy account number"
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-[var(--color-brand-panel-elevated)] text-[var(--color-brand-panel-text)] border border-[var(--color-brand-panel-border)] font-label text-label-sm hover:opacity-90"
                      >
                        <span className="material-symbols-outlined text-[14px]" aria-hidden="true">
                          content_copy
                        </span>
                        <span>{copiedAcct ? 'Copied' : 'Copy'}</span>
                      </button>
                    </div>
                    <button
                      type="button"
                      onClick={() => setCustomerSection('accounts')}
                      className="inline-flex items-center gap-1 font-label text-label-sm text-[var(--color-brand-panel-muted)] hover:text-[var(--color-brand-panel-text)]"
                    >
                      <span>View account details</span>
                      <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                        chevron_right
                      </span>
                    </button>
                  </div>
                </div>

                {/* Available Quick Financial Actions */}
                {showQuickActions && <div className="lg:col-span-7 fs-card border p-gutter-md lg:p-gutter-lg flex flex-col justify-between gap-gutter-md">
                  <div className="flex items-center justify-between">
                    <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
                      Quick Actions
                    </h2>
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Instant Naira operations
                    </span>
                  </div>
                  <div className="grid grid-cols-3 gap-gutter-sm lg:gap-gutter-md">
                    {dashboardModules.funding && <button
                      type="button"
                      onClick={() => setCustomerSection('fund')}
                      className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-gutter-md flex flex-col items-center justify-center gap-2 hover:border-[var(--color-primary)] transition-colors text-center"
                    >
                      <div className="w-10 h-10 rounded bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)] flex items-center justify-center">
                        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                          add_card
                        </span>
                      </div>
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                        Fund Account
                      </span>
                    </button>}

                    {dashboardModules.withdrawals && <button
                      type="button"
                      onClick={() => setCustomerSection('withdraw')}
                      className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-gutter-md flex flex-col items-center justify-center gap-2 hover:border-[var(--color-primary)] transition-colors text-center"
                    >
                      <div className="w-10 h-10 rounded bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)] flex items-center justify-center">
                        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                          payments
                        </span>
                      </div>
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                        Withdraw
                      </span>
                    </button>}

                    {dashboardModules.transfers && <button
                      type="button"
                      onClick={() => setCustomerSection('send')}
                      className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-gutter-md flex flex-col items-center justify-center gap-2 hover:border-[var(--color-primary)] transition-colors text-center"
                    >
                      <div className="w-10 h-10 rounded bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)] flex items-center justify-center">
                        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                          send
                        </span>
                      </div>
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                        Send Money
                      </span>
                    </button>}

                    {dashboardModules.savings && <button
                      type="button"
                      onClick={() => setCustomerSection('savings')}
                      className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-gutter-md flex flex-col items-center justify-center gap-2 hover:border-[var(--color-primary)] transition-colors text-center"
                    >
                      <div className="w-10 h-10 rounded bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)] flex items-center justify-center">
                        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                          savings
                        </span>
                      </div>
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                        Save Money
                      </span>
                    </button>}

                    {dashboardModules.loanProducts && <button
                      type="button"
                      onClick={() => openLoanSection('loan-products')}
                      className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-gutter-md flex flex-col items-center justify-center gap-2 hover:border-[var(--color-primary)] transition-colors text-center"
                    >
                      <div className="w-10 h-10 rounded bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)] flex items-center justify-center">
                        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                          request_quote
                        </span>
                      </div>
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                        Apply for Loan
                      </span>
                    </button>}

                    {dashboardModules.bills && <button
                      type="button"
                      onClick={() => setCustomerSection('bills')}
                      className="rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background p-gutter-md flex flex-col items-center justify-center gap-2 hover:border-[var(--color-primary)] transition-colors text-center"
                    >
                      <div className="w-10 h-10 rounded bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)] flex items-center justify-center">
                        <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                          bolt
                        </span>
                      </div>
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                        Pay Bills
                      </span>
                    </button>}
                  </div>
                </div>}
              </section>

              {/* Financial Summary Cards */}
              {showSummary && <section className="grid grid-cols-2 lg:grid-cols-4 gap-gutter-sm lg:gap-gutter-md items-stretch">
                {dashboardModules.savings && <article className="fs-card border p-gutter-md lg:p-gutter-lg flex flex-col justify-between gap-gutter-sm">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Total Savings
                    </span>
                    <span
                      className="material-symbols-outlined text-[20px] text-[var(--color-primary)]"
                      aria-hidden="true"
                    >
                      savings
                    </span>
                  </div>
                  <p className="font-headline text-title-lg lg:text-headline-md text-light-on-surface dark:text-dark-on-surface tabular-nums">
                    {formatNaira(totalSavings)}
                  </p>
                  <span className="font-label text-label-sm text-[var(--color-success)]">
                    {savingsGoals.length > 0 ? `${savingsGoals.length} active plans` : 'No savings records'}
                  </span>
                </article>}

                {dashboardModules.thrift && <article className="fs-card border p-gutter-md lg:p-gutter-lg flex flex-col justify-between gap-gutter-sm">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Thrift Contributions
                    </span>
                    <span
                      className="material-symbols-outlined text-[20px] text-[var(--color-primary)]"
                      aria-hidden="true"
                    >
                      groups
                    </span>
                  </div>
                  <p className="font-headline text-title-lg lg:text-headline-md text-light-on-surface dark:text-dark-on-surface tabular-nums">
                    {formatNaira(totalThrift)}
                  </p>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {thriftPlans.length > 0 ? `${thriftPlans.length} active plans` : 'No thrift records'}
                  </span>
                </article>}

                {dashboardModules.activeLoans && <article className="fs-card border p-gutter-md lg:p-gutter-lg flex flex-col justify-between gap-gutter-sm">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Active Loans
                    </span>
                    <span
                      className="material-symbols-outlined text-[20px] text-[var(--color-primary)]"
                      aria-hidden="true"
                    >
                      request_quote
                    </span>
                  </div>
                  <p className="font-headline text-title-lg lg:text-headline-md text-light-on-surface dark:text-dark-on-surface tabular-nums">
                    {formatNaira(totalActiveLoans)}
                  </p>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {activeLoan?.title ?? 'No active loans'}
                  </span>
                </article>}

                {dashboardModules.repayments && <article className="fs-card border p-gutter-md lg:p-gutter-lg flex flex-col justify-between gap-gutter-sm">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Next Repayment
                    </span>
                    <span
                      className="material-symbols-outlined text-[20px] text-[var(--color-warning)]"
                      aria-hidden="true"
                    >
                      event_upcoming
                    </span>
                  </div>
                  <p className="font-headline text-title-lg lg:text-headline-md text-light-on-surface dark:text-dark-on-surface tabular-nums">
                    {formatNaira(activeLoan?.nextInstallment ?? 0)}
                  </p>
                  <span className="inline-flex items-center gap-1 self-start px-2 py-0.5 rounded-sm bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95 font-label text-label-sm">
                    <span className="material-symbols-outlined text-[13px]" aria-hidden="true">
                      schedule
                    </span>
                    {activeLoan ? `Due ${activeLoan.nextDueDate}` : 'No upcoming repayments'}
                  </span>
                </article>}
              </section>}

              {/* Middle Row: Financial Activity Chart + Loan Overview & Announcements */}
              <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
                {/* Financial Activity Chart */}
                {showActivity && <div className="lg:col-span-8 fs-card border p-gutter-lg flex flex-col gap-gutter-md">
                  <div className="flex flex-wrap items-center justify-between gap-gutter-sm">
                    <div>
                      <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                        Financial Activity
                      </h2>
                      <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                        Money received, money spent, and savings growth
                      </p>
                    </div>
                    <div className="inline-flex rounded border border-light-outline dark:border-dark-outline p-0.5 bg-light-background dark:bg-dark-background">
                      {(['Weekly', 'Monthly', 'Yearly'] as const).map((range) => (
                        <button
                          key={range}
                          type="button"
                          onClick={() => setActivityRange(range)}
                          className={`px-3 py-1 rounded-sm font-label text-label-sm transition-colors ${
                            activityRange === range
                              ? 'fs-btn-primary'
                              : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
                          }`}
                        >
                          {range}
                        </button>
                      ))}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-gutter-lg">
                    <div className="flex items-center gap-2">
                      <span className="w-3 h-3 rounded-sm bg-[var(--color-primary)]" />
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface tabular-nums">
                        Money Received ({series.receivedLabel})
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-3 h-3 rounded-sm bg-[var(--color-warning)]" />
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface tabular-nums">
                        Money Spent ({series.spentLabel})
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <span className="w-3 h-3 rounded-sm bg-[var(--color-chart-secondary)]" />
                      <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface tabular-nums">
                        Savings Growth ({series.growthLabel})
                      </span>
                    </div>
                  </div>

                  {/* Live database activity chart */}
                  <div className="w-full pt-gutter-sm">
                    {transactions.length === 0 ? (
                      <div className="h-52 flex items-center justify-center rounded border border-dashed border-light-outline dark:border-dark-outline text-center font-label text-label-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                        No financial activity recorded yet.
                      </div>
                    ) : (
                    <svg
                      viewBox="0 0 640 210"
                      className="w-full h-52"
                      role="img"
                      aria-label={`${activityRange} financial activity chart`}
                    >
                      <line
                        x1="40"
                        y1="20"
                        x2="620"
                        y2="20"
                        stroke="currentColor"
                        className="text-light-outline dark:text-dark-outline"
                        strokeDasharray="3 3"
                      />
                      <line
                        x1="40"
                        y1="70"
                        x2="620"
                        y2="70"
                        stroke="currentColor"
                        className="text-light-outline dark:text-dark-outline"
                        strokeDasharray="3 3"
                      />
                      <line
                        x1="40"
                        y1="120"
                        x2="620"
                        y2="120"
                        stroke="currentColor"
                        className="text-light-outline dark:text-dark-outline"
                        strokeDasharray="3 3"
                      />
                      <line
                        x1="40"
                        y1="170"
                        x2="620"
                        y2="170"
                        stroke="currentColor"
                        className="text-light-outline dark:text-dark-outline"
                      />

                      {series.labels.map((lbl, idx) => {
                        const x = 65 + idx * 95;
                        const hRec = series.received[idx];
                        const hSpt = series.spent[idx];
                        return (
                          <g key={lbl}>
                            <rect
                              x={x}
                              y={170 - hRec}
                              width="22"
                              height={hRec}
                              rx="3"
                              fill="var(--color-primary)"
                            />
                            <rect
                              x={x + 26}
                              y={170 - hSpt}
                              width="22"
                              height={hSpt}
                              rx="3"
                              fill="var(--color-warning)"
                            />
                            <text
                              x={x + 23}
                              y="192"
                              textAnchor="middle"
                              className="fill-light-on-surface-variant dark:fill-dark-on-surface-variant text-[11px] font-label"
                            >
                              {lbl}
                            </text>
                          </g>
                        );
                      })}

                      <polyline
                        fill="none"
                        stroke="var(--color-chart-secondary)"
                        strokeWidth="3"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        points={series.growthPoints}
                      />
                      {series.growthPoints.split(' ').map((pt) => {
                        const [cx, cy] = pt.split(',');
                        return (
                          <circle
                            key={pt}
                            cx={cx}
                            cy={cy}
                            r="4"
                            fill="var(--color-chart-secondary)"
                          />
                        );
                      })}
                    </svg>
                    )}
                  </div>
                </div>}

                {/* Loan Overview + Announcements */}
                <div className={`${showActivity ? 'lg:col-span-4' : 'lg:col-span-12'} flex flex-col gap-gutter-lg`}>
                  {activeLoan && dashboardModules.activeLoans && (
                    <article className="fs-card border p-gutter-lg flex flex-col gap-gutter-md">
                      <div className="flex items-center justify-between">
                        <h2 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
                          Loan Overview
                        </h2>
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-sm bg-[var(--color-active-nav-bg)] text-[var(--color-active-nav-text)] font-label text-label-sm">
                          <span className="material-symbols-outlined text-[13px]" aria-hidden="true">
                            check_circle
                          </span>
                          {activeLoan.status}
                        </span>
                      </div>
                      <div className="grid grid-cols-2 gap-gutter-sm">
                        <div>
                          <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                            Outstanding
                          </span>
                          <p className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface tabular-nums">
                            {formatNaira(
                              Math.max(0, activeLoan.totalRepayable - activeLoan.paidAmount),
                              0
                            )}
                          </p>
                        </div>
                        <div>
                          <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                            Next Due ({activeLoan.nextDueDate})
                          </span>
                          <p className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface tabular-nums">
                            {formatNaira(activeLoan.nextInstallment, 0)}
                          </p>
                        </div>
                      </div>
                      <div className="flex flex-col gap-1">
                        <div className="flex justify-between">
                          <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                            Repayment progress
                          </span>
                          <span className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface tabular-nums">
                            {Math.min(
                              100,
                              Math.round((activeLoan.paidAmount / activeLoan.totalRepayable) * 100)
                            )}
                            % ({formatNaira(activeLoan.paidAmount, 0)} / {formatNaira(activeLoan.totalRepayable, 0)})
                          </span>
                        </div>
                        <div className="w-full h-2 rounded-full bg-light-surface-variant dark:bg-dark-surface-variant overflow-hidden">
                          <div
                            className="h-full bg-[var(--color-primary)] rounded-full"
                            style={{
                              width: `${Math.min(
                                100,
                                Math.round(
                                  (activeLoan.paidAmount / activeLoan.totalRepayable) * 100
                                )
                              )}%`,
                            }}
                          />
                        </div>
                      </div>
                      {dashboardModules.repayments && <button
                        type="button"
                        onClick={() => openRepayLoan(activeLoan.id)}
                        className="w-full py-2.5 rounded fs-btn-primary font-label text-label-lg"
                      >
                        Make Repayment
                      </button>}
                    </article>
                  )}

                  {/* Announcements */}
                  <div className="fs-card border p-gutter-md flex flex-col gap-gutter-sm">
                    <h3 className="font-title text-title-md text-light-on-surface dark:text-dark-on-surface">
                      Reminders &amp; Updates
                    </h3>
                    <button
                      type="button"
                      onClick={() => setCustomerSection('thrift')}
                      className="text-left flex items-start gap-gutter-sm p-2.5 rounded bg-light-background dark:bg-dark-background border border-light-outline dark:border-dark-outline hover:border-[var(--color-primary)]"
                    >
                      <span
                        className="material-symbols-outlined text-[18px] text-[var(--color-warning)] shrink-0 mt-0.5"
                        aria-hidden="true"
                      >
                        notifications_active
                      </span>
                      <p className="font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                        {notifications[0]?.text ?? 'No reminders or updates yet.'}
                      </p>
                    </button>
                  </div>
                </div>
              </section>

              {/* Bottom Row: Recent Transactions + Savings Goals */}
              {(showRecentTransactions || showSavingsGoals) && <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
                {/* Recent Transactions */}
                {showRecentTransactions && <div className={`${showSavingsGoals ? 'lg:col-span-7' : 'lg:col-span-12'} fs-card border p-gutter-lg flex flex-col gap-gutter-md`}>
                  <div className="flex items-center justify-between">
                    <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                      Recent Transactions
                    </h2>
                    <button
                      type="button"
                      onClick={() => setCustomerSection('transactions')}
                      className="font-label text-label-lg text-[var(--color-link)] hover:underline"
                    >
                      View All Transactions
                    </button>
                  </div>

                  <div className="divide-y divide-light-outline dark:divide-dark-outline">
                    {transactions.slice(0, 4).map((t) => {
                      const { icon, cls } = txIconFor(t.category);
                      return (
                        <div
                          key={t.id}
                          className="py-3 flex items-center justify-between gap-gutter-md"
                        >
                          <div className="flex items-center gap-gutter-md">
                            <div
                              className={`w-9 h-9 rounded flex items-center justify-center shrink-0 ${cls}`}
                            >
                              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                                {icon}
                              </span>
                            </div>
                            <div>
                              <p className="font-body text-body-md font-medium text-light-on-surface dark:text-dark-on-surface">
                                {t.title}
                              </p>
                              <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                                {t.timestamp}
                              </p>
                            </div>
                          </div>
                          <div className="text-right">
                            <p
                              className={`font-body text-body-md font-semibold tabular-nums ${
                                t.amount > 0
                                  ? 'text-[var(--color-success)]'
                                  : 'text-light-on-surface dark:text-dark-on-surface'
                              }`}
                            >
                              {t.amount > 0
                                ? `+${formatNaira(t.amount)}`
                                : `−${formatNaira(t.amount)}`}
                            </p>
                            {t.status === 'Pending' ? (
                              <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded-sm bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95 font-label text-label-sm">
                                <span className="material-symbols-outlined text-[12px]" aria-hidden="true">
                                  schedule
                                </span>
                                Pending
                              </span>
                            ) : (
                              <span className="inline-flex items-center gap-1 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                                <span className="material-symbols-outlined text-[12px] text-[var(--color-success)]" aria-hidden="true">
                                  check_circle
                                </span>
                                {t.status}
                              </span>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>
                </div>}

                {/* Savings Goals */}
                {showSavingsGoals && <div className={`${showRecentTransactions ? 'lg:col-span-5' : 'lg:col-span-12'} fs-card border p-gutter-lg flex flex-col gap-gutter-md`}>
                  <div className="flex items-center justify-between">
                    <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                      Savings Goals
                    </h2>
                    <button
                      type="button"
                      onClick={() => setModalType('new-goal')}
                      className="font-label text-label-lg text-[var(--color-link)] hover:underline"
                    >
                      + New Plan
                    </button>
                  </div>

                  <div className="grid grid-cols-1 gap-gutter-sm">
                    {savingsGoals.slice(0, 4).map((goal) => {
                      const pct = Math.min(100, Math.round((goal.saved / goal.target) * 100));
                      return (
                        <div
                          key={goal.id}
                          className="rounded border border-light-outline dark:border-dark-outline p-gutter-md flex flex-col gap-2"
                        >
                          <div className="flex items-center justify-between">
                            <span className="font-label text-label-lg text-light-on-surface dark:text-dark-on-surface">
                              {goal.name}
                            </span>
                            <span className="font-label text-label-sm text-[var(--color-primary)] tabular-nums">
                              {pct}%
                            </span>
                          </div>
                          <div className="w-full h-1.5 rounded-full bg-light-surface-variant dark:bg-dark-surface-variant overflow-hidden">
                            <div
                              className="h-full bg-[var(--color-primary)] rounded-full"
                              style={{ width: `${pct}%` }}
                            />
                          </div>
                          <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant tabular-nums">
                            {goal.saved >= 1000000
                              ? `₦${(goal.saved / 1000000).toFixed(1)}M`
                              : `₦${Math.round(goal.saved / 1000)}k`}{' '}
                            /{' '}
                            {goal.target >= 1000000
                              ? `₦${(goal.target / 1000000).toFixed(1)}M`
                              : `₦${Math.round(goal.target / 1000)}k`}
                          </p>
                          <button
                            type="button"
                            onClick={() => openTopupGoal(goal.id)}
                            className="mt-1 py-1.5 rounded border fs-btn-secondary font-label text-label-sm text-[var(--color-primary)]"
                          >
                            Add Money
                          </button>
                        </div>
                      );
                    })}
                  </div>
                </div>}
              </section>}
            </>
          )}
          </div>
        </main>

        {/* Fixed Mobile Bottom Navigation */}
        <nav
          aria-label="Mobile Bottom Navigation"
          className="lg:hidden fixed bottom-0 left-0 right-0 z-30 fs-header border-t px-2 py-2 grid grid-cols-5"
        >
          <button
            type="button"
            onClick={() => setCustomerSection('dashboard')}
            className={`flex flex-col items-center gap-0.5 ${
              customerSection === 'dashboard'
                ? 'text-[var(--color-active-nav-text)]'
                : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
            }`}
          >
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">
              home
            </span>
            <span className="font-label text-label-sm">Home</span>
          </button>
          <button
            type="button"
            onClick={() => setCustomerSection('transactions')}
            className={`flex flex-col items-center gap-0.5 ${
              customerSection === 'transactions'
                ? 'text-[var(--color-active-nav-text)]'
                : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
            }`}
          >
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">
              receipt_long
            </span>
            <span className="font-label text-label-sm">Transactions</span>
          </button>
          <button
            type="button"
            onClick={() => setCustomerSection('savings')}
            className={`flex flex-col items-center gap-0.5 ${
              customerSection === 'savings'
                ? 'text-[var(--color-active-nav-text)]'
                : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
            }`}
          >
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">
              savings
            </span>
            <span className="font-label text-label-sm">Savings</span>
          </button>
          <button
            type="button"
            onClick={() => openLoanSection('loan-overview')}
            className={`flex flex-col items-center gap-0.5 ${
              isLoanSection
                ? 'text-[var(--color-active-nav-text)]'
                : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
            }`}
          >
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">
              request_quote
            </span>
            <span className="font-label text-label-sm">Loans</span>
          </button>
          <button
            type="button"
            onClick={() => setCustomerSection('accounts')}
            className={`flex flex-col items-center gap-0.5 ${
              customerSection === 'accounts'
                ? 'text-[var(--color-active-nav-text)]'
                : 'text-light-on-surface-variant dark:text-dark-on-surface-variant'
            }`}
          >
            <span className="material-symbols-outlined text-[22px]" aria-hidden="true">
              person
            </span>
            <span className="font-label text-label-sm">Profile</span>
          </button>
        </nav>
      </div>

      {onboardingReminderOpen && onboardingProgress && !onboardingProgress.onboarding_submitted && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 p-4" role="presentation">
          <section role="dialog" aria-modal="true" aria-labelledby="onboarding-reminder-title" className="fs-modal relative max-h-[calc(100vh-2rem)] w-full max-w-2xl overflow-y-auto rounded-xl border p-4 shadow-xl sm:p-5">
            <button type="button" onClick={() => setOnboardingReminderOpen(false)} aria-label="Close onboarding reminder" className="absolute right-4 top-4 rounded p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800">
                <span className="material-symbols-outlined text-[18px]" aria-hidden="true">close</span>
            </button>
            <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-full bg-emerald-100 text-emerald-800 sm:h-12 sm:w-12">
              <span className="material-symbols-outlined" aria-hidden="true">assignment</span>
            </div>
            <h2 id="onboarding-reminder-title" className="mt-3 pr-8 text-center font-title text-title-lg">{onboardingProgress.onboarding_status === 'ready_to_submit' ? 'Your information is ready' : "Let's complete your profile"}</h2>
            <p className="mx-auto mt-2 max-w-xl text-center text-sm text-slate-600 dark:text-slate-300">Complete your onboarding information to enable us to review your account and provide the financial services available to you.</p>
            <div className="mt-4 rounded-lg bg-slate-50 p-3 sm:p-4 dark:bg-slate-900">
              <div className="flex items-center justify-between text-sm font-semibold"><span>Profile completion</span><span className="text-emerald-700">{onboardingProgress.completion_percent}%</span></div>
              <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700"><div className="h-full rounded-full bg-emerald-700" style={{ width: `${onboardingProgress.completion_percent}%` }} /></div>
              <p className="mt-2 text-xs text-slate-500">{onboardingProgress.completed_steps.length} of 7 stages completed</p>
              <div className="mt-3 grid grid-cols-1 gap-x-4 sm:grid-cols-2">
                {[...onboardingProgress.completed_steps, ...onboardingProgress.incomplete_steps].sort((a, b) => a.step - b.step).map((stage) => {
                  const complete = onboardingProgress.completed_steps.some((item) => item.step === stage.step);
                  return <div key={stage.step} className="flex items-center justify-between gap-3 border-t border-slate-200 py-1.5 text-xs dark:border-slate-700"><span className="flex min-w-0 items-center gap-2 text-left leading-4"><span className={`material-symbols-outlined shrink-0 text-[15px] ${complete ? 'text-emerald-600' : 'text-slate-400'}`} aria-hidden="true">{complete ? 'check_circle' : 'radio_button_unchecked'}</span><span>{stage.label}</span></span><span className={`shrink-0 ${complete ? 'text-emerald-700' : 'text-slate-500'}`}>{complete ? 'Completed' : 'Outstanding'}</span></div>;
                })}
              </div>
            </div>
            <button type="button" onClick={resumeOnboarding} className="mt-4 w-full rounded bg-emerald-800 px-4 py-3 text-sm font-semibold text-white hover:bg-emerald-900">{onboardingProgress.onboarding_status === 'ready_to_submit' ? 'Review & Submit' : 'Complete My Profile'} <span aria-hidden="true">→</span></button>
            <button type="button" onClick={() => setOnboardingReminderOpen(false)} className="mt-3 w-full text-center text-xs text-slate-500 hover:text-slate-800 dark:hover:text-slate-200">Remind me later</button>
          </section>
        </div>
      )}

      {/* Action Modals (Top up savings goal, New savings plan, Loan repayment, Quick Fund) */}
      {modalType && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-gutter-md"
        >
          <div className="w-full max-w-md rounded-md fs-modal border p-gutter-lg flex flex-col gap-gutter-md shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="font-headline text-title-lg">
                {modalType === 'topup-goal'
                  ? 'Add Money to Savings Plan'
                  : modalType === 'repay'
                  ? 'Make Loan Repayment'
                  : modalType === 'new-goal'
                  ? 'Create New Savings Plan'
                  : 'Fund Account'}
              </h3>
              <button
                type="button"
                onClick={() => setModalType(null)}
                aria-label="Close modal"
                className="w-8 h-8 rounded border border-light-outline dark:border-dark-outline flex items-center justify-center"
              >
                <span className="material-symbols-outlined text-[18px]">close</span>
              </button>
            </div>

            {modalType === 'new-goal' ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  if (
                    createSavingsGoal(
                      newGoalName,
                      newGoalType,
                      Number(newGoalTarget) || 100000,
                      'Monthly',
                      Number(modalAmount) || 0
                    )
                  ) {
                    setModalType(null);
                  }
                }}
                className="flex flex-col gap-gutter-sm"
              >
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-sm">Plan Title</span>
                  <input
                    type="text"
                    required
                    value={newGoalName}
                    onChange={(e) => setNewGoalName(e.target.value)}
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-sm">Plan Type</span>
                  <select
                    value={newGoalType}
                    onChange={(e) =>
                      setNewGoalType(e.target.value as 'Regular' | 'Target' | 'Fixed')
                    }
                    className="rounded border fs-input px-3 py-2 font-body text-body-md"
                  >
                    <option value="Regular">Regular Savings (8% p.a.)</option>
                    <option value="Target">Target Savings (10% p.a.)</option>
                    <option value="Fixed">Fixed Savings (12% p.a.)</option>
                  </select>
                </label>
                <div className="grid grid-cols-2 gap-gutter-sm">
                  <label className="flex flex-col gap-1">
                    <span className="font-label text-label-sm">Target Amount (₦)</span>
                    <input
                      type="number"
                      min={10000}
                      value={newGoalTarget}
                      onChange={(e) => setNewGoalTarget(e.target.value)}
                      className="rounded border fs-input px-3 py-2 font-mono text-mono-md tabular-nums"
                    />
                  </label>
                  <label className="flex flex-col gap-1">
                    <span className="font-label text-label-sm">Initial Deposit (₦)</span>
                    <input
                      type="number"
                      min={0}
                      value={modalAmount}
                      onChange={(e) => setModalAmount(e.target.value)}
                      className="rounded border fs-input px-3 py-2 font-mono text-mono-md tabular-nums"
                    />
                  </label>
                </div>
                <button
                  type="submit"
                  className="mt-2 py-2.5 rounded fs-btn-primary font-label text-label-lg"
                >
                  Create Plan
                </button>
              </form>
            ) : (
              <form
                onSubmit={async (e) => {
                  e.preventDefault();
                  const amt = Number(modalAmount) || 0;
                  let ok = false;
                  if (modalType === 'topup-goal') ok = addToSavingsGoal(activeGoalId, amt);
                  else if (modalType === 'repay') ok = await makeLoanRepayment(activeLoanId, amt);
                  else if (modalType === 'fund') ok = fundAccount(amt, 'NIP Bank Transfer');
                  if (ok) setModalType(null);
                }}
                className="flex flex-col gap-gutter-sm"
              >
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-sm">Amount (₦)</span>
                  <input
                    type="number"
                    min={500}
                    required
                    value={modalAmount}
                    onChange={(e) => setModalAmount(e.target.value)}
                    className="rounded border fs-input px-3 py-2.5 font-mono text-mono-md tabular-nums"
                  />
                </label>
                <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant tabular-nums">
                  Available Account Balance: {formatNaira(balance)}
                </p>
                <div className="flex justify-end gap-2 pt-2">
                  <button
                    type="button"
                    onClick={() => setModalType(null)}
                    className="px-4 py-2 rounded border fs-btn-secondary font-label text-label-lg"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-4 py-2 rounded fs-btn-primary font-label text-label-lg"
                  >
                    Confirm
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
