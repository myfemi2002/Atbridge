import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { useCallback } from 'react';
import {
  AdminSection,
  AppRoute,
  AuditLogEntry,
  Beneficiary,
  CalculatorTab,
  CustomerProfile,
  CustomerSection,
  InstitutionalCustomer,
  KycQueueItem,
  LoanQueueItem,
  LoanRecord,
  SavingsGoal,
  ThemeConfiguration,
  ThemeModePreference,
  ThriftPlan,
  TransactionRecord,
  WithdrawalQueueItem,
} from '../types';
import {
  INITIAL_BENEFICIARIES,
  INITIAL_CUSTOMERS_LIST,
  INITIAL_CUSTOMER_PROFILE,
  INITIAL_KYC_QUEUE,
  INITIAL_LOAN_QUEUE,
  INITIAL_LOANS,
  INITIAL_SAVINGS_GOALS,
  INITIAL_THRIFT_PLANS,
  INITIAL_TRANSACTIONS,
  INITIAL_WITHDRAWAL_QUEUE,
  formatNaira,
} from '../data/finserveData';
import { DEFAULT_THEME_CONFIG } from '../data/themePresets';
import { applyThemeConfigurationToDom } from '../utils/applyThemeTokens';
import { fetchCustomerDashboard, fetchModuleAvailability, fetchPublicProducts, getOnboarding, ModuleAvailability, recordRepayment, saveThemeConfiguration, submitLoanApplication } from '../lib/api';

interface ToastMessage {
  id: string;
  text: string;
  tone: 'success' | 'info' | 'warning';
}

interface AppState {
  route: AppRoute;
  customerSection: CustomerSection;
  adminSection: AdminSection;
  adminCustomerId: number | null;
  adminCustomerEdit: boolean;
  adminKycCustomerId: number | null;
  adminLoanProductId: number | null;
  adminLoanProductEdit: boolean;
  adminLoanApplicationId: number | null;
  adminLoanId: number | null;
  adminOfferLetterTemplateId: number | null;
  adminOfferLetterTemplateEdit: boolean;
  customerProductId: number | null;
  customerApplicationId: number | null;
  customerLoanId: number | null;
  calculatorTab: CalculatorTab;
  themePreference: ThemeModePreference;
  balance: number;
  profile: CustomerProfile;
  savingsGoals: SavingsGoal[];
  thriftPlans: ThriftPlan[];
  loans: LoanRecord[];
  transactions: TransactionRecord[];
  beneficiaries: Beneficiary[];
  kycQueue: KycQueueItem[];
  loanQueue: LoanQueueItem[];
  withdrawalQueue: WithdrawalQueueItem[];
  customersList: InstitutionalCustomer[];
  notifications: { id: string; text: string; time: string; read: boolean }[];
}

interface AppContextValue extends AppState {
  theme: 'light' | 'dark';
  activeThemeConfig: ThemeConfiguration;
  publishedTheme: ThemeConfiguration;
  draftTheme: ThemeConfiguration | null;
  previewThemeOverride: ThemeConfiguration | null;
  auditTrail: AuditLogEntry[];
  navigate: (
    route: AppRoute,
    options?: {
      customerSection?: CustomerSection;
      adminSection?: AdminSection;
      adminCustomerId?: number | null;
      adminCustomerEdit?: boolean;
      adminKycCustomerId?: number | null;
      adminLoanProductId?: number | null;
      adminLoanProductEdit?: boolean;
      adminLoanApplicationId?: number | null;
      adminLoanId?: number | null;
      adminOfferLetterTemplateId?: number | null;
      adminOfferLetterTemplateEdit?: boolean;
      customerProductId?: number | null;
      customerApplicationId?: number | null;
      customerLoanId?: number | null;
      calculatorTab?: CalculatorTab;
      anchor?: string;
    }
  ) => void;
  setCustomerSection: (section: CustomerSection) => void;
  setAdminSection: (section: AdminSection) => void;
  setCalculatorTab: (tab: CalculatorTab) => void;
  toggleTheme: () => void;
  setThemePreference: (pref: ThemeModePreference) => void;
  saveThemeDraft: (config: ThemeConfiguration) => void;
  publishTheme: (config: ThemeConfiguration) => void;
  resetThemeToDefault: () => void;
  startThemePreview: (config: ThemeConfiguration) => void;
  stopThemePreview: () => void;
  addAuditLog: (action: string, details: string, actor?: string) => void;
  toasts: ToastMessage[];
  pushToast: (text: string, tone?: 'success' | 'info' | 'warning') => void;
  dismissToast: (id: string) => void;
  moduleAvailability: ModuleAvailability[];
  refreshModuleAvailability: () => Promise<void>;
  moduleAvailable: (moduleKey: string) => boolean;
  fundAccount: (amount: number, method: string) => boolean;
  withdrawMoney: (amount: number, bank: string, accountNumber: string) => boolean;
  sendMoney: (
    amount: number,
    recipientName: string,
    bank: string,
    accountNumber: string,
    narration: string
  ) => boolean;
  payBill: (amount: number, biller: string, meterOrPhone: string) => boolean;
  addToSavingsGoal: (goalId: string, amount: number) => boolean;
  createSavingsGoal: (
    name: string,
    planType: 'Regular' | 'Target' | 'Fixed',
    target: number,
    cadence: 'Daily' | 'Weekly' | 'Monthly' | 'Lump Sum',
    initialDeposit: number
  ) => boolean;
  contributeThrift: (planId: string) => boolean;
  makeLoanRepayment: (loanId: string, amount: number) => Promise<boolean>;
  applyForLoan: (
    title: string,
    type: 'Personal' | 'Business',
    amount: number,
    durationMonths: number
  ) => Promise<boolean>;
  applyPropertyFinancing: (propertyTitle: string, depositAmount: number) => void;
  addBeneficiary: (name: string, bank: string, accountNumber: string) => void;
  updateSecuritySettings: (patch: Partial<Pick<CustomerProfile, 'twoFactorEnabled' | 'pinSet'>>) => void;
  completeRegistration: (data: Partial<CustomerProfile>) => void;
  markNotificationsRead: () => void;
  approveKyc: (id: string) => void;
  rejectKyc: (id: string) => void;
  approveLoan: (id: string) => void;
  declineLoan: (id: string) => void;
  approveWithdrawal: (id: string) => void;
  rejectWithdrawal: (id: string) => void;
  resetDemoData: () => void;
}

const STORAGE_KEY = 'finserve_app_state_v1';
const PUBLISHED_THEME_KEY = 'finserve_published_theme_v1';
const DRAFT_THEME_KEY = 'finserve_draft_theme_v1';
const AUDIT_KEY = 'finserve_audit_trail_v1';

const ROUTE_PATHS: Record<AppRoute, string> = {
  home: '/',
  about: '/about',
  services: '/services',
  howItWorks: '/how-it-works',
  faq: '/faq',
  contact: '/contact',
  savings: '/savings',
  loans: '/loans',
  property: '/property',
  calculators: '/calculators',
  welcome: '/welcome',
  login: '/login',
  adminLogin: '/auth-admin/login',
  activate: '/activate',
  register: '/register',
  dashboard: '/dashboard',
  admin: '/admin',
};

// Customer pages live under /customer. Keep /dashboard as the dashboard home
// only; using it as a prefix for every customer section makes URLs ambiguous
// and breaks direct links to those sections.
const CUSTOMER_SECTION_PATHS: Partial<Record<CustomerSection, string>> = {
  accounts: '/customer/accounts',
  transactions: '/customer/transactions',
  savings: '/customer/savings',
  thrift: '/customer/thrift',
  property: '/customer/property',
  fund: '/customer/fund',
  withdraw: '/customer/withdraw',
  send: '/customer/send',
  bills: '/customer/bills',
  beneficiaries: '/customer/beneficiaries',
  statements: '/customer/statements',
  security: '/customer/security',
  support: '/customer/support',
  communication: '/customer/communication',
  kyc: '/customer/kyc',
};

const routeFromPath = (pathname: string): AppRoute => {
  const path = pathname.replace(/\/+$/, '') || '/';
  if (path === '/') return 'home';
  if (path === '/about') return 'about';
  if (path === '/services' || path === '/services/proof-of-funds') return 'services';
  if (path === '/how-it-works') return 'howItWorks';
  if (path === '/faq') return 'faq';
  if (path === '/contact') return 'contact';
  if (path === '/register' || path === '/onboarding' || path.startsWith('/customer/onboarding')) return 'register';
  if (path === '/login') return 'login';
  if (path === '/activate') return 'activate';
  if (path === '/auth-admin/login' || path === '/secure-atbridge-admin') return 'adminLogin';
  if (path === '/welcome') return 'welcome';
  if (path === '/dashboard' || path.startsWith('/dashboard/') || path.startsWith('/customer/')) return 'dashboard';
  if (path === '/admin' || path.startsWith('/admin/')) return 'admin';
  if (path === '/savings') return 'savings';
  if (path === '/loans') return 'loans';
  if (path === '/property') return 'property';
  if (path === '/calculators') return 'calculators';
  return 'home';
};

const adminCustomerFromPath = (pathname: string): { id: number | null; edit: boolean } => {
  const match = pathname.match(/^\/admin\/customers\/(\d+)(\/edit)?\/?$/);
  return match ? { id: Number(match[1]), edit: Boolean(match[2]) } : { id: null, edit: false };
};

const adminKycCustomerFromPath = (pathname: string): number | null => {
  const match = pathname.match(/^\/admin\/kyc\/(\d+)\/?$/);
  return match ? Number(match[1]) : null;
};

const adminLoanProductFromPath = (pathname: string): { id: number | null; edit: boolean } => {
  const match = pathname.match(/^\/admin\/loan-products\/(\d+)(\/edit)?\/?$/);
  return match ? { id: Number(match[1]), edit: Boolean(match[2]) } : { id: null, edit: false };
};

const adminLoanApplicationFromPath = (pathname: string): number | null => {
  const match = pathname.match(/^\/admin\/loan-applications\/(\d+)\/?$/);
  return match ? Number(match[1]) : null;
};

const adminOfferLetterTemplateFromPath = (pathname: string): { id: number | null; edit: boolean; create: boolean } => {
  if (/^\/admin\/offer-letters\/templates\/create\/?$/.test(pathname) || /^\/admin\/offer-letters\/create\/?$/.test(pathname)) return { id: null, edit: false, create: true };
  const match = pathname.match(/^\/admin\/offer-letters\/templates\/(\d+)(\/edit)?\/?$/) ?? pathname.match(/^\/admin\/offer-letters\/(\d+)(\/edit)?\/?$/);
  return match ? { id: Number(match[1]), edit: Boolean(match[2]), create: false } : { id: null, edit: false, create: false };
};

const customerLoanPathFromPath = (pathname: string): { section: CustomerSection; productId: number | null; applicationId: number | null; loanId: number | null } => {
  const path = pathname.replace(/\/+$/, '') || '/';
  const productDetail = path.match(/^\/(?:customer\/loan-products|dashboard\/loan-products)\/(\d+)$/);
  const apply = path.match(/^\/customer\/loans\/apply\/(\d+)$/);
  const applicationDetail = path.match(/^\/(?:customer\/loan-applications|dashboard\/loan-applications)\/(\d+)$/);
  const offerDetail = path.match(/^\/customer\/offer-letters\/(\d+)$/);
  const loanDetail = path.match(/^\/customer\/active-loans\/(\d+)$/);
  if (productDetail) return { section: 'loan-product-detail', productId: Number(productDetail[1]), applicationId: null, loanId: null };
  if (apply) return { section: 'loan-apply', productId: Number(apply[1]), applicationId: null, loanId: null };
  if (applicationDetail) return { section: 'loan-application-detail', productId: null, applicationId: Number(applicationDetail[1]), loanId: null };
  if (offerDetail) return { section: 'offer-detail', productId: null, applicationId: Number(offerDetail[1]), loanId: null };
  if (loanDetail) return { section: 'active-loan-detail', productId: null, applicationId: null, loanId: Number(loanDetail[1]) };
  if (path === '/customer/kyc' || path === '/dashboard/kyc') return { section: 'kyc', productId: null, applicationId: null, loanId: null };
  if (path === '/customer/communication') return { section: 'communication', productId: null, applicationId: null, loanId: null };
  const sectionMap: Array<[RegExp, CustomerSection]> = [
    [/^\/(?:customer\/thrift|dashboard\/thrift)(?:\/accounts\/\d+)?$/, 'thrift'],
    [/^\/(?:customer|dashboard)\/accounts$/, 'accounts'],
    [/^\/(?:customer|dashboard)\/transactions$/, 'transactions'],
    [/^\/(?:customer|dashboard)\/savings$/, 'savings'],
    [/^\/(?:customer|dashboard)\/property$/, 'property'],
    [/^\/(?:customer|dashboard)\/fund$/, 'fund'],
    [/^\/(?:customer|dashboard)\/withdraw$/, 'withdraw'],
    [/^\/(?:customer|dashboard)\/send$/, 'send'],
    [/^\/(?:customer|dashboard)\/bills$/, 'bills'],
    [/^\/(?:customer|dashboard)\/beneficiaries$/, 'beneficiaries'],
    [/^\/(?:customer|dashboard)\/statements$/, 'statements'],
    [/^\/(?:customer|dashboard)\/security$/, 'security'],
    [/^\/(?:customer|dashboard)\/support$/, 'support'],
    [/^\/(?:customer\/loans|dashboard\/loans)$/, 'loan-overview'],
    [/^\/(?:customer\/loan-products|dashboard\/loan-products)$/, 'loan-products'],
    [/^\/(?:customer\/loan-applications|dashboard\/loan-applications)$/, 'loan-applications'],
    [/^\/customer\/offer-letters$/, 'offer-letters'],
    [/^\/customer\/active-loans$/, 'active-loans'],
    [/^\/customer\/repayment-schedule$/, 'repayment-schedule'],
    [/^\/customer\/repayment-history$/, 'repayment-history'],
    [/^\/customer\/loan-history$/, 'loan-history'],
    [/^\/customer\/settled-loans$/, 'settled-loans'],
  ];
  const match = sectionMap.find(([pattern]) => pattern.test(path));
  return { section: match?.[1] ?? 'dashboard', productId: null, applicationId: null, loanId: null };
};

const adminSectionFromPath = (pathname: string): AdminSection => {
  if (/^\/admin\/customers\/create\/?$/.test(pathname)) return 'customer-create';
  if (/^\/admin\/customers\/incomplete-onboarding\/?$/.test(pathname)) return 'customer-incomplete';
  const creditConfiguration = pathname.match(/^\/admin\/credit-assessment\/(settings|categories|templates|scoring|risk|eligibility|advisory|verification|policies)\/?$/)?.[1];
  if (creditConfiguration) return `credit-assessment-${creditConfiguration}` as AdminSection;
  if (pathname.match(/^\/admin\/loan-products\/create\/?$/)) return 'loan-product-create';
  if (pathname.match(/^\/admin\/loan-products\/\d+\/edit\/?$/)) return 'loan-product-edit';
  if (pathname.match(/^\/admin\/loan-products\/\d+\/?$/)) return 'loan-product-detail';
  if (pathname.match(/^\/admin\/loan-applications\/\d+\/?$/)) return 'loan-application-detail';
  if (pathname.match(/^\/admin\/kyc\/\d+\/?$/)) return 'kyc';
  if (/^\/admin\/kyc\/settings\/?$/.test(pathname)) return 'kyc-settings';
  if (/^\/admin\/kyc\/reports\/?$/.test(pathname)) return 'kyc-reports';
  if (/^\/admin\/accounting\/settings\/?$/.test(pathname)) return 'accounting-settings';
  if (/^\/admin\/administrators\/create\/?$/.test(pathname)) return 'administrator-create';
  if (/^\/admin\/administrators\/?$/.test(pathname)) return 'administrators';
  if (/^\/admin\/roles\/?$/.test(pathname)) return 'roles-permissions';
  // Keep both the original short URL and the explicit deep-link URL valid.
  // The latter is useful for bookmarks and direct browser navigation.
  if (/^\/admin\/settings\/modules(?:\/module-management){1,2}\/?$/.test(pathname)) return 'module-management';
  if (/^\/admin\/settings\/email-providers\/?$/.test(pathname)) return 'email-providers';
  if (/^\/admin\/communication\/?$/.test(pathname)) return 'communication';
  const thriftOperations: Record<string, AdminSection> = {
    '/admin/thrift': 'thrift-dashboard',
    '/admin/thrift/packages': 'thrift-packages',
    '/admin/thrift/individual': 'thrift-individual',
    '/admin/thrift/groups': 'thrift-groups',
    '/admin/thrift/members': 'thrift-members',
    '/admin/thrift/enrol': 'thrift-enrolment',
    '/admin/thrift/schedule': 'thrift-schedule',
    '/admin/thrift/contributions': 'thrift-contributions',
    '/admin/thrift/outstanding': 'thrift-outstanding',
    '/admin/thrift/payouts': 'thrift-payouts',
    '/admin/thrift/completed': 'thrift-completed',
    '/admin/thrift/reports': 'thrift-reports',
    '/admin/thrift/settings': 'thrift-settings',
  };
  if (thriftOperations[pathname.replace(/\/$/, '')]) return thriftOperations[pathname.replace(/\/$/, '')];
  const propertyOperations: Record<string, AdminSection> = {
    '/admin/property': 'property-dashboard',
    '/admin/property/listings': 'property-listings',
    '/admin/property/applications': 'property-applications',
    '/admin/property/purchases': 'property-purchases',
    '/admin/property/payments': 'property-payments',
    '/admin/property/financing': 'property-financing',
    '/admin/property/media': 'property-media',
    '/admin/property/reports': 'property-reports',
  };
  if (propertyOperations[pathname.replace(/\/$/, '')]) return propertyOperations[pathname.replace(/\/$/, '')];
  if (pathname.match(/^\/admin\/offer-letters\/templates\/create\/?$/) || pathname.match(/^\/admin\/offer-letters\/create\/?$/)) return 'offer-letter-template-create';
  if (pathname.match(/^\/admin\/offer-letters\/templates\/\d+\/edit\/?$/) || pathname.match(/^\/admin\/offer-letters\/\d+\/edit\/?$/)) return 'offer-letter-template-edit';
  if (pathname.match(/^\/admin\/offer-letters\/templates\/?$/)) return 'offer-letter-templates';
  const repaymentOperations: Record<string, AdminSection> = {
    '/admin/repayments/bulk': 'repayment-bulk',
    '/admin/repayments/agents': 'repayment-agents',
    '/admin/repayments/agent-remittances': 'repayment-agent-remittances',
    '/admin/repayments/employer-remittances': 'repayment-employer-remittances',
    '/admin/repayments/reconciliation': 'repayment-reconciliation',
    '/admin/repayments/reports': 'repayment-reports',
    '/admin/repayments/settings': 'repayment-settings',
  };
  if (repaymentOperations[pathname.replace(/\/$/, '')]) return repaymentOperations[pathname.replace(/\/$/, '')];
  const collectionOperations: Record<string, AdminSection> = {
    '/admin/collections': 'collection-dashboard',
    '/admin/collections/assigned-customers': 'collection-assigned-customers',
    '/admin/collections/daily': 'collection-daily',
    '/admin/collections/record': 'collection-record',
    '/admin/collections/history': 'collection-history',
    '/admin/collections/receipts': 'collection-receipts',
    '/admin/collections/remittances': 'collection-my-remittances',
    '/admin/collections/performance': 'collection-performance',
  };
  if (collectionOperations[pathname.replace(/\/$/, '')]) return collectionOperations[pathname.replace(/\/$/, '')];
  const segment = pathname.match(/^\/admin\/([^/]+)/)?.[1];
  const sections: Record<string, AdminSection> = {
    customers: 'customers',
    kyc: 'kyc',
    'kyc-settings': 'kyc-settings',
    'kyc-reports': 'kyc-reports',
    transactions: 'transactions',
    teller: 'teller',
    'savings-thrift': 'savings-thrift',
    loans: 'loans',
    'loan-products': 'loan-products',
    'loan-applications': 'loan-applications',
    'loan-approvals': 'loan-approvals',
    'credit-assessment': 'credit-assessment',
    'credit-assessment-settings': 'credit-assessment-settings',
    'credit-assessment-categories': 'credit-assessment-categories',
    'credit-assessment-templates': 'credit-assessment-templates',
    'credit-assessment-scoring': 'credit-assessment-scoring',
    'credit-assessment-risk': 'credit-assessment-risk',
    'credit-assessment-eligibility': 'credit-assessment-eligibility',
    'credit-assessment-advisory': 'credit-assessment-advisory',
    'credit-assessment-verification': 'credit-assessment-verification',
    'credit-assessment-policies': 'credit-assessment-policies',
    'offer-letters': 'offer-letters',
    'offer-letter-templates': 'offer-letter-templates',
    'loan-disbursements': 'loan-disbursements',
    'active-loans': 'active-loans',
    repayments: 'repayments',
    'repayments/bulk': 'repayment-bulk',
    'repayments/agents': 'repayment-agents',
    'repayments/agent-remittances': 'repayment-agent-remittances',
    'repayments/employer-remittances': 'repayment-employer-remittances',
    'repayments/reconciliation': 'repayment-reconciliation',
    'repayments/reports': 'repayment-reports',
    'repayments/settings': 'repayment-settings',
    'loan-recovery': 'loan-recovery',
    'settled-loans': 'settled-loans',
    property: 'property',
    gl: 'gl',
    reports: 'reports',
    accounting: 'accounting-settings',
    staff: 'staff',
    administrators: 'administrators',
    roles: 'roles-permissions',
    'administrator-create': 'administrator-create',
    settings: 'settings',
    appearance: 'appearance',
  };
  const repaymentDetail = pathname.match(/^\/admin\/repayments\/(\d+)\/?$/);
  if (repaymentDetail) return 'repayment-detail';
  return (segment && sections[segment]) || 'dashboard';
};

const adminRepaymentLoanFromPath = (pathname: string) => {
  const match = pathname.match(/^\/admin\/repayments\/(\d+)\/?$/);
  return match ? Number(match[1]) : null;
};

const pathForRoute = (
  route: AppRoute,
  options?: { customerSection?: CustomerSection; customerProductId?: number | null; customerApplicationId?: number | null; customerLoanId?: number | null; adminSection?: AdminSection; adminCustomerId?: number | null; adminCustomerEdit?: boolean; adminKycCustomerId?: number | null; adminLoanProductId?: number | null; adminLoanProductEdit?: boolean; adminLoanApplicationId?: number | null; adminLoanId?: number | null; adminOfferLetterTemplateId?: number | null; adminOfferLetterTemplateEdit?: boolean; anchor?: string }
) => {
  let path = ROUTE_PATHS[route];
  if (route === 'admin' && options?.adminCustomerId) {
    path = `${path}/customers/${options.adminCustomerId}${options.adminCustomerEdit ? '/edit' : ''}`;
  }
  if (route === 'admin' && options?.adminKycCustomerId) path = `${path}/kyc/${options.adminKycCustomerId}`;
  if (route === 'admin' && options?.adminSection === 'kyc-settings') path = `${path}/kyc/settings`;
  if (route === 'admin' && options?.adminSection === 'kyc-reports') path = `${path}/kyc/reports`;
  if (route === 'admin' && options?.adminSection === 'accounting-settings') path = `${path}/accounting/settings`;
  if (route === 'admin' && options?.adminLoanProductId) {
    path = `${path}/loan-products/${options.adminLoanProductId}${options.adminLoanProductEdit ? '/edit' : ''}`;
  }
  if (route === 'admin' && options?.adminSection === 'loan-product-create') {
    path = `${path}/loan-products/create`;
  }
  if (route === 'admin' && options?.adminLoanApplicationId) {
    path = `${path}/loan-applications/${options.adminLoanApplicationId}`;
  }
  if (route === 'admin' && options?.adminLoanId) {
    path = `${path}/repayments/${options.adminLoanId}`;
  }
  if (route === 'admin' && options?.adminSection === 'repayment-bulk') path = '/admin/repayments/bulk';
  if (route === 'admin' && options?.adminSection === 'repayment-agents') path = '/admin/repayments/agents';
  if (route === 'admin' && options?.adminSection === 'repayment-agent-remittances') path = '/admin/repayments/agent-remittances';
  if (route === 'admin' && options?.adminSection === 'repayment-employer-remittances') path = '/admin/repayments/employer-remittances';
  if (route === 'admin' && options?.adminSection === 'repayment-reconciliation') path = '/admin/repayments/reconciliation';
  if (route === 'admin' && options?.adminSection === 'repayment-reports') path = '/admin/repayments/reports';
  if (route === 'admin' && options?.adminSection === 'repayment-settings') path = '/admin/repayments/settings';
  const collectionPath: Partial<Record<AdminSection, string>> = {
    'collection-dashboard': '/admin/collections',
    'collection-assigned-customers': '/admin/collections/assigned-customers',
    'collection-daily': '/admin/collections/daily',
    'collection-record': '/admin/collections/record',
    'collection-history': '/admin/collections/history',
    'collection-receipts': '/admin/collections/receipts',
    'collection-my-remittances': '/admin/collections/remittances',
    'collection-performance': '/admin/collections/performance',
  };
  if (route === 'admin' && options?.adminSection && collectionPath[options.adminSection]) path = collectionPath[options.adminSection]!;
  if (route === 'admin' && options?.adminSection === 'offer-letter-template-create') {
    path = `${path}/offer-letters/templates/create`;
  }
  if (route === 'admin' && options?.adminOfferLetterTemplateId) {
    path = `${path}/offer-letters/templates/${options.adminOfferLetterTemplateId}${options.adminOfferLetterTemplateEdit ? '/edit' : ''}`;
  }
  const creditConfigPath: Partial<Record<AdminSection, string>> = {
    'credit-assessment-settings': '/admin/credit-assessment/settings',
    'credit-assessment-categories': '/admin/credit-assessment/categories',
    'credit-assessment-templates': '/admin/credit-assessment/templates',
    'credit-assessment-scoring': '/admin/credit-assessment/scoring',
    'credit-assessment-risk': '/admin/credit-assessment/risk',
    'credit-assessment-eligibility': '/admin/credit-assessment/eligibility',
    'credit-assessment-advisory': '/admin/credit-assessment/advisory',
    'credit-assessment-verification': '/admin/credit-assessment/verification',
    'credit-assessment-policies': '/admin/credit-assessment/policies',
  };
  if (route === 'admin' && options?.adminSection && creditConfigPath[options.adminSection]) path = creditConfigPath[options.adminSection]!;
  if (route === 'admin' && options?.adminSection === 'administrators') path = '/admin/administrators';
  if (route === 'admin' && options?.adminSection === 'administrator-create') path = '/admin/administrators/create';
  if (route === 'admin' && options?.adminSection === 'roles-permissions') path = '/admin/roles';
  if (route === 'admin' && options?.adminSection === 'module-management') path = '/admin/settings/modules/module-management';
  if (route === 'admin' && options?.adminSection === 'email-providers') path = '/admin/settings/email-providers';
  if (route === 'admin' && options?.adminSection === 'communication') path = '/admin/communication';
  if (route === 'admin' && options?.adminSection === 'customer-create') path = '/admin/customers/create';
  if (route === 'admin' && options?.adminSection === 'customer-incomplete') path = '/admin/customers/incomplete-onboarding';
  const thriftPath: Partial<Record<AdminSection, string>> = {
    'thrift-dashboard': '/admin/thrift',
    'thrift-packages': '/admin/thrift/packages',
    'thrift-individual': '/admin/thrift/individual',
    'thrift-groups': '/admin/thrift/groups',
    'thrift-members': '/admin/thrift/members',
    'thrift-enrolment': '/admin/thrift/enrol',
    'thrift-schedule': '/admin/thrift/schedule',
    'thrift-contributions': '/admin/thrift/contributions',
    'thrift-outstanding': '/admin/thrift/outstanding',
    'thrift-payouts': '/admin/thrift/payouts',
    'thrift-completed': '/admin/thrift/completed',
    'thrift-reports': '/admin/thrift/reports',
    'thrift-settings': '/admin/thrift/settings',
  };
  if (route === 'admin' && options?.adminSection && thriftPath[options.adminSection]) path = thriftPath[options.adminSection]!;
  const propertyPath: Partial<Record<AdminSection, string>> = {
    property: '/admin/property',
    'property-dashboard': '/admin/property',
    'property-listings': '/admin/property/listings',
    'property-applications': '/admin/property/applications',
    'property-purchases': '/admin/property/purchases',
    'property-payments': '/admin/property/payments',
    'property-financing': '/admin/property/financing',
    'property-media': '/admin/property/media',
    'property-reports': '/admin/property/reports',
  };
  if (route === 'admin' && options?.adminSection && propertyPath[options.adminSection]) path = propertyPath[options.adminSection]!;
  if (route === 'dashboard' && options?.customerSection) {
    const section = options.customerSection;
    if (section === 'loan-overview' || section === 'loans') path = '/customer/loans';
    if (section === 'loan-products') path = '/customer/loan-products';
    if (section === 'loan-product-detail' && options.customerProductId) path = `/customer/loan-products/${options.customerProductId}`;
    if (section === 'loan-apply' && options.customerProductId) path = `/customer/loans/apply/${options.customerProductId}`;
    if (section === 'loan-applications') path = '/customer/loan-applications';
    if (section === 'loan-application-detail' && options.customerApplicationId) path = `/customer/loan-applications/${options.customerApplicationId}`;
    if (section === 'offer-letters') path = '/customer/offer-letters';
    if (section === 'offer-detail' && options.customerApplicationId) path = `/customer/offer-letters/${options.customerApplicationId}`;
    if (section === 'active-loans') path = '/customer/active-loans';
    if (section === 'active-loan-detail' && options.customerLoanId) path = `/customer/active-loans/${options.customerLoanId}`;
    if (section === 'repayment-schedule') path = '/customer/repayment-schedule';
    if (section === 'repayment-history') path = '/customer/repayment-history';
    if (section === 'loan-history') path = '/customer/loan-history';
    if (section === 'settled-loans') path = '/customer/settled-loans';
    if (section === 'kyc') path = '/customer/kyc';
    if (CUSTOMER_SECTION_PATHS[section]) path = CUSTOMER_SECTION_PATHS[section]!;
  }
  if (route === 'dashboard' && options?.customerSection && options.customerSection !== 'dashboard') {
    const loanSections: CustomerSection[] = ['loan-overview', 'loan-products', 'loan-product-detail', 'loan-apply', 'loan-applications', 'loan-application-detail', 'offer-letters', 'offer-detail', 'active-loans', 'active-loan-detail', 'repayment-schedule', 'repayment-history', 'loan-history', 'settled-loans'];
    const hasDedicatedCustomerPath = Boolean(CUSTOMER_SECTION_PATHS[options.customerSection]);
    if (options.customerSection !== 'kyc' && !loanSections.includes(options.customerSection) && !hasDedicatedCustomerPath) path = `${path}/${options.customerSection}`;
  }
  const hasDedicatedAdminPath = route === 'admin' && (options?.adminSection === 'customer-create' || options?.adminSection === 'customer-incomplete' || Boolean(options?.adminLoanProductId) || options?.adminSection === 'loan-product-create' || Boolean(options?.adminLoanApplicationId) || Boolean(options?.adminLoanId) || options?.adminSection === 'offer-letter-template-create' || Boolean(options?.adminOfferLetterTemplateId) || Boolean(options?.adminKycCustomerId) || options?.adminSection === 'kyc-settings' || options?.adminSection === 'kyc-reports' || options?.adminSection === 'accounting-settings' || options?.adminSection === 'administrators' || options?.adminSection === 'administrator-create' || options?.adminSection === 'roles-permissions' || options?.adminSection === 'module-management' || options?.adminSection === 'email-providers' || options?.adminSection === 'communication' || Boolean(options?.adminSection && thriftPath[options.adminSection]) || Boolean(options?.adminSection && propertyPath[options.adminSection]));
  if (route === 'admin' && options?.adminSection && options.adminSection !== 'dashboard' && !hasDedicatedAdminPath && !creditConfigPath[options.adminSection] && !collectionPath[options.adminSection]) {
    path = `${path}/${options.adminSection}`;
  }
  return options?.anchor ? `${path}#${options.anchor}` : path;
};

const DEFAULT_NOTIFICATIONS = [
  { id: 'n-1', text: 'Weekly Ajo contribution of ₦5,000 is scheduled for Friday.', time: 'Just now', read: false },
  { id: 'n-2', text: 'NIP account funding of ₦120,000.00 was credited.', time: 'Dec 03, 2026', read: true },
  { id: 'n-3', text: 'SME loan installment of ₦25,000.00 due Dec 15, 2026.', time: 'Dec 01, 2026', read: true },
];

const INITIAL_AUDIT_TRAIL: AuditLogEntry[] = [
  {
    id: 'aud-1',
    timestamp: 'Dec 10, 2026 • 09:15 AM',
    actor: 'System Default',
    action: 'Theme Initialised',
    details: 'Atbridge Midnight navy dark mode palette loaded with Light Mode default.',
  },
  {
    id: 'aud-2',
    timestamp: 'Dec 08, 2026 • 04:40 PM',
    actor: 'Super Admin',
    action: 'Policy Sync',
    details: 'WCAG AA minimum contrast verification enabled across customer and admin portals.',
  },
];

const loadPublishedTheme = (): ThemeConfiguration => {
  try {
    const raw = localStorage.getItem(PUBLISHED_THEME_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as ThemeConfiguration;
      if (parsed && parsed.light && parsed.dark) {
        const isLegacyEmeraldDefault =
          parsed.presetKey === 'emerald-navy' &&
          String(parsed.dark.background ?? '').toUpperCase() === '#064E3B';
        if (isLegacyEmeraldDefault) return DEFAULT_THEME_CONFIG;
        return {
          ...DEFAULT_THEME_CONFIG,
          ...parsed,
          light: { ...DEFAULT_THEME_CONFIG.light, ...parsed.light },
          dark: { ...DEFAULT_THEME_CONFIG.dark, ...parsed.dark },
          general: { ...DEFAULT_THEME_CONFIG.general, ...parsed.general },
          typography: { ...DEFAULT_THEME_CONFIG.typography, ...parsed.typography },
          branding: { ...DEFAULT_THEME_CONFIG.branding, ...parsed.branding },
          advanced: { ...DEFAULT_THEME_CONFIG.advanced, ...parsed.advanced },
        };
      }
    }
  } catch {
    // ignore storage errors
  }
  return DEFAULT_THEME_CONFIG;
};

const loadDraftTheme = (): ThemeConfiguration | null => {
  try {
    const raw = localStorage.getItem(DRAFT_THEME_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as ThemeConfiguration;
      if (parsed && parsed.light && parsed.dark) return parsed;
    }
  } catch {
    // ignore
  }
  return null;
};

const loadAuditTrail = (): AuditLogEntry[] => {
  try {
    const raw = localStorage.getItem(AUDIT_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as AuditLogEntry[];
      if (Array.isArray(parsed) && parsed.length > 0) return parsed;
    }
  } catch {
    // ignore
  }
  return INITIAL_AUDIT_TRAIL;
};

const getInitialState = (defaultMode: ThemeModePreference = 'light'): AppState => {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<AppState> & { theme?: 'light' | 'dark' };
      const pref: ThemeModePreference =
        parsed.themePreference === 'light' ||
        parsed.themePreference === 'dark' ||
        parsed.themePreference === 'system'
          ? parsed.themePreference
          : parsed.theme === 'dark'
          ? 'dark'
          : defaultMode;
      return {
        route: typeof window !== 'undefined' ? routeFromPath(window.location.pathname) : parsed.route ?? 'home',
        customerSection: typeof window !== 'undefined' ? customerLoanPathFromPath(window.location.pathname).section : parsed.customerSection ?? 'dashboard',
        adminSection: typeof window !== 'undefined' ? adminSectionFromPath(window.location.pathname) : parsed.adminSection ?? 'dashboard',
        adminCustomerId: adminCustomerFromPath(typeof window !== 'undefined' ? window.location.pathname : '').id,
        adminCustomerEdit: adminCustomerFromPath(typeof window !== 'undefined' ? window.location.pathname : '').edit,
        adminKycCustomerId: adminKycCustomerFromPath(typeof window !== 'undefined' ? window.location.pathname : ''),
        adminLoanProductId: adminLoanProductFromPath(typeof window !== 'undefined' ? window.location.pathname : '').id,
        adminLoanProductEdit: adminLoanProductFromPath(typeof window !== 'undefined' ? window.location.pathname : '').edit,
        adminLoanApplicationId: adminLoanApplicationFromPath(typeof window !== 'undefined' ? window.location.pathname : ''),
        adminLoanId: adminRepaymentLoanFromPath(typeof window !== 'undefined' ? window.location.pathname : ''),
        adminOfferLetterTemplateId: adminOfferLetterTemplateFromPath(typeof window !== 'undefined' ? window.location.pathname : '').id,
        adminOfferLetterTemplateEdit: adminOfferLetterTemplateFromPath(typeof window !== 'undefined' ? window.location.pathname : '').edit,
        customerProductId: customerLoanPathFromPath(typeof window !== 'undefined' ? window.location.pathname : '').productId,
        customerApplicationId: customerLoanPathFromPath(typeof window !== 'undefined' ? window.location.pathname : '').applicationId,
        customerLoanId: customerLoanPathFromPath(typeof window !== 'undefined' ? window.location.pathname : '').loanId,
        calculatorTab: parsed.calculatorTab ?? 'savings',
        themePreference: pref,
        balance: typeof parsed.balance === 'number' ? parsed.balance : 485750,
        profile: parsed.profile ?? INITIAL_CUSTOMER_PROFILE,
        savingsGoals: parsed.savingsGoals ?? INITIAL_SAVINGS_GOALS,
        thriftPlans: parsed.thriftPlans ?? INITIAL_THRIFT_PLANS,
        loans: parsed.loans ?? INITIAL_LOANS,
        transactions: parsed.transactions ?? INITIAL_TRANSACTIONS,
        beneficiaries: parsed.beneficiaries ?? INITIAL_BENEFICIARIES,
        kycQueue: parsed.kycQueue ?? INITIAL_KYC_QUEUE,
        loanQueue: parsed.loanQueue ?? INITIAL_LOAN_QUEUE,
        withdrawalQueue: parsed.withdrawalQueue ?? INITIAL_WITHDRAWAL_QUEUE,
        customersList: parsed.customersList ?? INITIAL_CUSTOMERS_LIST,
        notifications: parsed.notifications ?? DEFAULT_NOTIFICATIONS,
      };
    }
  } catch {
    // ignore storage errors
  }
  return {
    route: typeof window !== 'undefined' ? routeFromPath(window.location.pathname) : 'home',
    customerSection: typeof window !== 'undefined' ? customerLoanPathFromPath(window.location.pathname).section : 'dashboard',
    adminSection: typeof window !== 'undefined' ? adminSectionFromPath(window.location.pathname) : 'dashboard',
    adminCustomerId: adminCustomerFromPath(typeof window !== 'undefined' ? window.location.pathname : '').id,
    adminCustomerEdit: adminCustomerFromPath(typeof window !== 'undefined' ? window.location.pathname : '').edit,
    adminKycCustomerId: adminKycCustomerFromPath(typeof window !== 'undefined' ? window.location.pathname : ''),
    adminLoanProductId: adminLoanProductFromPath(typeof window !== 'undefined' ? window.location.pathname : '').id,
    adminLoanProductEdit: adminLoanProductFromPath(typeof window !== 'undefined' ? window.location.pathname : '').edit,
    adminLoanApplicationId: adminLoanApplicationFromPath(typeof window !== 'undefined' ? window.location.pathname : ''),
    adminLoanId: adminRepaymentLoanFromPath(typeof window !== 'undefined' ? window.location.pathname : ''),
    adminOfferLetterTemplateId: adminOfferLetterTemplateFromPath(typeof window !== 'undefined' ? window.location.pathname : '').id,
    adminOfferLetterTemplateEdit: adminOfferLetterTemplateFromPath(typeof window !== 'undefined' ? window.location.pathname : '').edit,
    customerProductId: customerLoanPathFromPath(typeof window !== 'undefined' ? window.location.pathname : '').productId,
    customerApplicationId: customerLoanPathFromPath(typeof window !== 'undefined' ? window.location.pathname : '').applicationId,
    customerLoanId: customerLoanPathFromPath(typeof window !== 'undefined' ? window.location.pathname : '').loanId,
    calculatorTab: 'savings',
    themePreference: defaultMode,
    balance: 485750,
    profile: INITIAL_CUSTOMER_PROFILE,
    savingsGoals: INITIAL_SAVINGS_GOALS,
    thriftPlans: INITIAL_THRIFT_PLANS,
    loans: INITIAL_LOANS,
    transactions: INITIAL_TRANSACTIONS,
    beneficiaries: INITIAL_BENEFICIARIES,
    kycQueue: INITIAL_KYC_QUEUE,
    loanQueue: INITIAL_LOAN_QUEUE,
    withdrawalQueue: INITIAL_WITHDRAWAL_QUEUE,
    customersList: INITIAL_CUSTOMERS_LIST,
    notifications: DEFAULT_NOTIFICATIONS,
  };
};

const AppContext = createContext<AppContextValue | null>(null);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [publishedTheme, setPublishedTheme] = useState<ThemeConfiguration>(loadPublishedTheme);
  const [draftTheme, setDraftTheme] = useState<ThemeConfiguration | null>(loadDraftTheme);
  const [previewThemeOverride, setPreviewThemeOverride] = useState<ThemeConfiguration | null>(null);
  const [auditTrail, setAuditTrail] = useState<AuditLogEntry[]>(loadAuditTrail);
  const [state, setState] = useState<AppState>(() =>
    getInitialState(publishedTheme.general.defaultModeForNewUsers ?? 'light')
  );
  const [systemDark, setSystemDark] = useState<boolean>(() =>
    typeof window !== 'undefined' && window.matchMedia
      ? window.matchMedia('(prefers-color-scheme: dark)').matches
      : false
  );
  const [toasts, setToasts] = useState<ToastMessage[]>([]);
  const [moduleAvailability, setModuleAvailability] = useState<ModuleAvailability[]>([]);

  useEffect(() => {
    if (!window.matchMedia) return;
    const mq = window.matchMedia('(prefers-color-scheme: dark)');
    const onChange = (e: MediaQueryListEvent) => setSystemDark(e.matches);
    mq.addEventListener('change', onChange);
    return () => mq.removeEventListener('change', onChange);
  }, []);

  useEffect(() => {
    const onPopState = () => {
      const adminCustomer = adminCustomerFromPath(window.location.pathname);
      const adminKycCustomerId = adminKycCustomerFromPath(window.location.pathname);
      const adminProduct = adminLoanProductFromPath(window.location.pathname);
      const customerLoanPath = customerLoanPathFromPath(window.location.pathname);
      const adminTemplate = adminOfferLetterTemplateFromPath(window.location.pathname);
      setState((prev) => ({ ...prev, route: routeFromPath(window.location.pathname), customerSection: customerLoanPath.section, customerProductId: customerLoanPath.productId, customerApplicationId: customerLoanPath.applicationId, customerLoanId: customerLoanPath.loanId, adminSection: adminSectionFromPath(window.location.pathname), adminCustomerId: adminCustomer.id, adminCustomerEdit: adminCustomer.edit, adminKycCustomerId, adminLoanProductId: adminProduct.id, adminLoanProductEdit: adminProduct.edit, adminLoanApplicationId: adminLoanApplicationFromPath(window.location.pathname), adminLoanId: adminRepaymentLoanFromPath(window.location.pathname), adminOfferLetterTemplateId: adminTemplate.id, adminOfferLetterTemplateEdit: adminTemplate.edit }));
    };
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);

  // Migrate bookmarks and browser URLs created by the old dashboard-prefixed
  // customer links to the canonical customer paths without losing a thrift
  // account id.
  useEffect(() => {
    const pathname = window.location.pathname;
    if (/^\/secure-atbridge-admin\/?$/.test(pathname)) {
      window.history.replaceState({}, '', '/auth-admin/login');
      return;
    }
    if (/^\/admin\/settings\/modules\/module-management\/module-management\/?$/.test(pathname)) {
      window.history.replaceState({}, '', '/admin/settings/modules/module-management');
      return;
    }
    if (!pathname.startsWith('/dashboard/')) return;
    const parsed = customerLoanPathFromPath(pathname);
    if (parsed.section === 'dashboard') return;
    const canonical = /^\/dashboard\/thrift\/accounts\/\d+\/?$/.test(pathname)
      ? pathname.replace(/^\/dashboard/, '/customer')
      : pathForRoute('dashboard', {
        customerSection: parsed.section,
        customerProductId: parsed.productId,
        customerApplicationId: parsed.applicationId,
        customerLoanId: parsed.loanId,
      });
    if (canonical !== pathname) window.history.replaceState({}, '', canonical);
  }, []);

  const resolvedTheme: 'light' | 'dark' = useMemo(() => {
    if (!publishedTheme.general.allowUserModeSwitch) {
      const orgMode = publishedTheme.general.defaultModeForNewUsers;
      if (orgMode === 'system') return systemDark ? 'dark' : 'light';
      return orgMode;
    }
    if (state.themePreference === 'system') {
      return systemDark ? 'dark' : 'light';
    }
    return state.themePreference;
  }, [state.themePreference, systemDark, publishedTheme.general]);

  const activeThemeConfig = previewThemeOverride ?? publishedTheme;

  useEffect(() => {
    applyThemeConfigurationToDom(activeThemeConfig, resolvedTheme);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      // ignore storage errors
    }
  }, [state, activeThemeConfig, resolvedTheme]);

  useEffect(() => {
    if (state.route !== 'dashboard') return;
    setState((prev) => ({
      ...prev,
      balance: 0,
      savingsGoals: [],
      thriftPlans: [],
      loans: [],
      transactions: [],
      notifications: [],
      profile: {
        ...prev.profile,
        firstName: '',
        lastName: '',
        email: '',
        phone: '',
        address: '',
        state: '',
        accountNumber: 'Not assigned',
        accountType: 'Customer account',
        kycTier: 'Not verified',
        kycVerified: false,
        nin: 'Not provided',
      },
    }));
    fetchCustomerDashboard()
      .then((dashboard) => {
        const serverProfile = dashboard.user.profile;
        setState((prev) => ({
          ...prev,
          balance: dashboard.account_balance == null ? 0 : Number(dashboard.account_balance),
          savingsGoals: [],
          thriftPlans: [],
          loans: dashboard.loans.map((loan) => {
            const outstanding = Number(loan.principal_outstanding) + Number(loan.interest_outstanding);
            const firstDue = loan.installments.find((item) => item.status !== 'paid');
            return {
              id: String(loan.id),
              title: `Loan ${loan.reference}`,
              type: 'Personal' as const,
              principal: Number(loan.principal),
              totalRepayable: Number(loan.total_repayable),
              paidAmount: Number(loan.total_repayable) - outstanding,
              nextInstallment: firstDue ? Number(firstDue.principal_due) + Number(firstDue.interest_due) : 0,
              nextDueDate: firstDue?.due_date ?? 'Settled',
              durationMonths: loan.term_months,
              rate: (Number(loan.interest_amount) / Math.max(Number(loan.principal), 1)) * 100,
              status: loan.status === 'settled' ? 'Paid Off' as const : 'Active' as const,
            };
          }),
          transactions: dashboard.transactions.map((transaction) => ({
            id: transaction.reference,
            reference: transaction.reference,
            title: transaction.title,
            counterparty: transaction.counterparty,
            category: transaction.category as TransactionRecord['category'],
            amount: transaction.direction === 'debit' ? -Number(transaction.amount) : Number(transaction.amount),
            timestamp: new Date(transaction.date).toLocaleString('en-NG', { dateStyle: 'medium', timeStyle: 'short' }),
            status: transaction.status === 'Successful' ? 'Successful' as const : transaction.status === 'Pending' ? 'Pending' as const : 'Failed' as const,
          })),
          notifications: dashboard.notifications,
          ...(serverProfile
            ? {
                profile: {
                  ...prev.profile,
                  firstName: dashboard.user.first_name,
                  lastName: dashboard.user.last_name,
                  email: dashboard.user.email,
                  phone: dashboard.user.phone ?? prev.profile.phone,
                  gender: serverProfile.gender ?? prev.profile.gender,
                  dob: serverProfile.date_of_birth ?? prev.profile.dob,
                  address: serverProfile.address ?? '',
                  state: serverProfile.state ?? '',
                  accountNumber: serverProfile.customer_reference ?? 'Not assigned',
                  accountType: 'Customer account',
                  nin: serverProfile.nin_last4 ? `•••••••${serverProfile.nin_last4}` : 'Not provided',
                  kycVerified: serverProfile.kyc_status === 'verified',
                  kycTier: serverProfile.kyc_status === 'verified' ? 'Verified' : 'Pending verification',
                },
              }
            : {}),
        }));
      })
      .catch(() => {
        // Logged-out sessions have no customer-owned loan collection.
      });
  }, [state.route]);

  const refreshModuleAvailability = useCallback(async () => {
    if (state.route !== 'dashboard' && state.route !== 'admin') return;
    try {
      const portal = state.route === 'admin' ? 'admin' : 'customer';
      setModuleAvailability(await fetchModuleAvailability(portal));
    } catch {
      // A stale or unauthenticated shell keeps its existing navigation until the session is known.
    }
  }, [state.route]);

  useEffect(() => {
    void refreshModuleAvailability();
    if (state.route !== 'dashboard' && state.route !== 'admin') return undefined;

    // Module changes are committed centrally, so an already-authenticated shell
    // should converge without a logout or a full page reload. Eight seconds is
    // below the ten-second synchronization target while remaining lightweight.
    const refreshOnFocus = () => { void refreshModuleAvailability(); };
    const refreshWhenVisible = () => {
      if (document.visibilityState === 'visible') refreshOnFocus();
    };
    const interval = window.setInterval(refreshOnFocus, 8000);
    window.addEventListener('focus', refreshOnFocus);
    document.addEventListener('visibilitychange', refreshWhenVisible);
    return () => {
      window.clearInterval(interval);
      window.removeEventListener('focus', refreshOnFocus);
      document.removeEventListener('visibilitychange', refreshWhenVisible);
    };
  }, [refreshModuleAvailability, state.route]);

  const moduleAvailable = (moduleKey: string) => {
    const configured = moduleAvailability.find((item) => item.module_key === moduleKey);
    return configured ? configured.available : true;
  };

  useEffect(() => {
    if (state.route !== 'dashboard') return;
    getOnboarding().then((onboarding) => {
      const profile = onboarding.user.profile;
      if (!profile) return;
      setState((prev) => ({
        ...prev,
        profile: {
          ...prev.profile,
          firstName: onboarding.user.first_name,
          lastName: onboarding.user.last_name,
          email: onboarding.user.email,
          phone: onboarding.user.phone ?? prev.profile.phone,
          gender: profile.gender ?? prev.profile.gender,
          dob: profile.date_of_birth ?? prev.profile.dob,
          address: profile.address ?? '',
          state: profile.state ?? '',
          nin: profile.nin_last4 ? `•••••••${profile.nin_last4}` : prev.profile.nin,
          kycVerified: profile.kyc_status === 'verified',
          kycTier: profile.kyc_status === 'verified' ? 'Verified' : 'Pending verification',
        },
      }));
    }).catch(() => undefined);
  }, [state.route]);

  useEffect(() => {
    try {
      localStorage.setItem(PUBLISHED_THEME_KEY, JSON.stringify(publishedTheme));
    } catch {
      // ignore
    }
  }, [publishedTheme]);

  useEffect(() => {
    try {
      if (draftTheme) {
        localStorage.setItem(DRAFT_THEME_KEY, JSON.stringify(draftTheme));
      } else {
        localStorage.removeItem(DRAFT_THEME_KEY);
      }
    } catch {
      // ignore
    }
  }, [draftTheme]);

  useEffect(() => {
    try {
      localStorage.setItem(AUDIT_KEY, JSON.stringify(auditTrail));
    } catch {
      // ignore
    }
  }, [auditTrail]);

  const pushToast = (text: string, tone: 'success' | 'info' | 'warning' = 'success') => {
    const id = `toast-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
    setToasts((prev) => [...prev, { id, text, tone }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3500);
  };

  const dismissToast = (id: string) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  };

  const nowTimestamp = () => {
    const d = new Date();
    const time = d.toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit' });
    return `Dec 09, 2026 • ${time}`;
  };

  const addAuditLog = (action: string, details: string, actor = 'Super Admin') => {
    const entry: AuditLogEntry = {
      id: `aud-${Date.now()}-${Math.random().toString(36).slice(2, 5)}`,
      timestamp: nowTimestamp(),
      actor,
      action,
      details,
    };
    setAuditTrail((prev) => [entry, ...prev].slice(0, 50));
  };

  const navigate: AppContextValue['navigate'] = (route, options) => {
    const nextPath = pathForRoute(route, options);
    if (`${window.location.pathname}${window.location.hash}` !== nextPath) {
      window.history.pushState({}, '', nextPath);
    }
    setState((prev) => ({
      ...prev,
      route,
      customerSection: options?.customerSection ?? prev.customerSection,
      customerProductId: options?.customerProductId !== undefined ? options.customerProductId : route === 'dashboard' ? prev.customerProductId : null,
      customerApplicationId: options?.customerApplicationId !== undefined ? options.customerApplicationId : route === 'dashboard' ? prev.customerApplicationId : null,
      customerLoanId: options?.customerLoanId !== undefined ? options.customerLoanId : route === 'dashboard' ? prev.customerLoanId : null,
      adminSection: options?.adminSection ?? prev.adminSection,
      adminCustomerId: options?.adminCustomerId !== undefined ? options.adminCustomerId : route === 'admin' ? prev.adminCustomerId : null,
      adminCustomerEdit: options?.adminCustomerEdit ?? (options?.adminCustomerId === null ? false : prev.adminCustomerEdit),
      adminKycCustomerId: options?.adminKycCustomerId !== undefined ? options.adminKycCustomerId : route === 'admin' ? prev.adminKycCustomerId : null,
      adminLoanProductId: options?.adminLoanProductId !== undefined ? options.adminLoanProductId : route === 'admin' ? prev.adminLoanProductId : null,
      adminLoanProductEdit: options?.adminLoanProductEdit ?? (options?.adminLoanProductId === null ? false : prev.adminLoanProductEdit),
      adminLoanApplicationId: options?.adminLoanApplicationId !== undefined ? options.adminLoanApplicationId : route === 'admin' ? prev.adminLoanApplicationId : null,
      adminLoanId: options?.adminLoanId !== undefined ? options.adminLoanId : route === 'admin' ? prev.adminLoanId : null,
      adminOfferLetterTemplateId: options?.adminOfferLetterTemplateId !== undefined ? options.adminOfferLetterTemplateId : route === 'admin' ? prev.adminOfferLetterTemplateId : null,
      adminOfferLetterTemplateEdit: options?.adminOfferLetterTemplateEdit ?? (options?.adminOfferLetterTemplateId === null ? false : prev.adminOfferLetterTemplateEdit),
      calculatorTab: options?.calculatorTab ?? prev.calculatorTab,
    }));
    if (options?.anchor) {
      setTimeout(() => {
        const el = document.getElementById(options.anchor!);
        if (el) el.scrollIntoView({ behavior: 'smooth' });
      }, 60);
    } else {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  };

  useEffect(() => {
    const handleAuthExpired = (event: Event) => {
      const detail = (event as CustomEvent<{ admin?: boolean }>).detail;
      const targetRoute = detail?.admin || window.location.pathname.startsWith('/admin') ? 'adminLogin' : 'login';
      navigate(targetRoute);
    };

    window.addEventListener('atbridge:auth-expired', handleAuthExpired);
    return () => window.removeEventListener('atbridge:auth-expired', handleAuthExpired);
  }, [navigate]);

  const setCustomerSection = (customerSection: CustomerSection) => {
    navigate('dashboard', { customerSection, customerProductId: null, customerApplicationId: null, customerLoanId: null });
  };

  const setAdminSection = (adminSection: AdminSection) => {
    navigate('admin', { adminSection, adminCustomerId: null, adminCustomerEdit: false, adminKycCustomerId: null, adminLoanProductId: null, adminLoanProductEdit: false, adminLoanApplicationId: null, adminLoanId: null, adminOfferLetterTemplateId: null, adminOfferLetterTemplateEdit: false });
  };

  const setCalculatorTab = (calculatorTab: CalculatorTab) => {
    setState((prev) => ({ ...prev, calculatorTab }));
  };

  const setThemePreference = (pref: ThemeModePreference) => {
    if (!publishedTheme.general.allowUserModeSwitch) {
      pushToast('User theme switching is locked by administrator policy.', 'warning');
      return;
    }
    setState((prev) => ({ ...prev, themePreference: pref }));
  };

  const toggleTheme = () => {
    if (!publishedTheme.general.allowUserModeSwitch) {
      pushToast('User theme switching is locked by administrator policy.', 'warning');
      return;
    }
    setState((prev) => ({
      ...prev,
      themePreference: resolvedTheme === 'light' ? 'dark' : 'light',
    }));
  };

  const saveThemeDraft = (config: ThemeConfiguration) => {
    const next = {
      ...config,
      updatedAt: new Date().toISOString(),
      updatedBy: 'Super Admin',
    };
    setDraftTheme(next);
    addAuditLog('Theme Draft Saved', `Saved draft configuration "${next.name}".`);
    pushToast('Theme configuration saved as draft (not yet published).', 'info');
  };

  const publishTheme = (config: ThemeConfiguration) => {
    const next: ThemeConfiguration = {
      ...config,
      updatedAt: new Date().toISOString(),
      updatedBy: 'Super Admin',
    };
    setPublishedTheme(next);
    setDraftTheme(null);
    setPreviewThemeOverride(null);
    addAuditLog(
      'Theme Published',
      `Published "${next.name}" (${next.presetKey}) across public portal, customer dashboard, and admin console.`
    );
    pushToast(`Published "${next.name}" globally across the application.`);
    void saveThemeConfiguration({
      name: next.name,
      light: next.light as unknown as Record<string, string>,
      dark: next.dark as unknown as Record<string, string>,
      published: true,
    }).catch(() => pushToast('Theme was applied locally, but server persistence is unavailable.', 'warning'));
  };

  const resetThemeToDefault = () => {
    const next: ThemeConfiguration = {
      ...DEFAULT_THEME_CONFIG,
      updatedAt: new Date().toISOString(),
      updatedBy: 'Super Admin',
    };
    setPublishedTheme(next);
    setDraftTheme(null);
    setPreviewThemeOverride(null);
    addAuditLog('Theme Reset to Default', 'Restored the Atbridge Midnight navy and official light-mode palette.');
    pushToast('Theme reset to Atbridge Midnight defaults.');
  };

  const startThemePreview = (config: ThemeConfiguration) => {
    setPreviewThemeOverride(config);
    pushToast('Live application preview active. Click Save & Publish to persist globally.', 'info');
  };

  const stopThemePreview = () => {
    setPreviewThemeOverride(null);
    pushToast('Exited temporary theme preview.', 'info');
  };

  const makeReference = () => `FS-${Math.floor(8849210 + Math.random() * 90000)}`;

  const fundAccount = (amount: number, method: string) => {
    if (amount <= 0) return false;
    const tx: TransactionRecord = {
      id: `tx-${Date.now()}`,
      reference: makeReference(),
      title: `Account Funding (${method})`,
      counterparty: `${state.profile.firstName} ${state.profile.lastName}`,
      category: 'Funding',
      amount,
      timestamp: nowTimestamp(),
      status: 'Successful',
      branch: 'Lagos HQ — Victoria Island',
    };
    setState((prev) => ({
      ...prev,
      balance: prev.balance + amount,
      transactions: [tx, ...prev.transactions],
    }));
    pushToast(`Account funded with ${formatNaira(amount)} via ${method}.`);
    return true;
  };

  const withdrawMoney = (amount: number, bank: string, accountNumber: string) => {
    if (amount <= 0 || amount > state.balance) {
      pushToast('Insufficient available balance for withdrawal.', 'warning');
      return false;
    }
    const tx: TransactionRecord = {
      id: `tx-${Date.now()}`,
      reference: makeReference(),
      title: `Withdrawal to ${bank} (${accountNumber})`,
      counterparty: `${state.profile.firstName} ${state.profile.lastName}`,
      category: 'Withdrawal',
      amount: -amount,
      timestamp: nowTimestamp(),
      status: amount > 500000 ? 'Pending' : 'Successful',
      branch: 'Lagos HQ — Victoria Island',
    };
    setState((prev) => ({
      ...prev,
      balance: prev.balance - amount,
      transactions: [tx, ...prev.transactions],
      withdrawalQueue:
        amount > 500000
          ? [
              {
                id: `wq-${Date.now()}`,
                customerName: `${prev.profile.firstName} ${prev.profile.lastName}`,
                bank,
                accountNumber,
                amount,
                requestedAt: nowTimestamp(),
                branch: 'Lagos HQ — Victoria Island',
                status: 'Pending',
              },
              ...prev.withdrawalQueue,
            ]
          : prev.withdrawalQueue,
    }));
    pushToast(
      amount > 500000
        ? `High-value withdrawal of ${formatNaira(amount)} queued for compliance sign-off.`
        : `Withdrawal of ${formatNaira(amount)} processed to ${bank}.`
    );
    return true;
  };

  const sendMoney = (
    amount: number,
    recipientName: string,
    bank: string,
    accountNumber: string,
    narration: string
  ) => {
    if (amount <= 0 || amount > state.balance) {
      pushToast('Insufficient available balance for this transfer.', 'warning');
      return false;
    }
    const tx: TransactionRecord = {
      id: `tx-${Date.now()}`,
      reference: makeReference(),
      title: `Money Transfer — ${recipientName}${narration ? ` (${narration})` : ''}`,
      counterparty: recipientName,
      category: 'Transfer',
      amount: -amount,
      timestamp: nowTimestamp(),
      status: 'Successful',
      branch: 'Lagos HQ — Victoria Island',
    };
    setState((prev) => ({
      ...prev,
      balance: prev.balance - amount,
      transactions: [tx, ...prev.transactions],
      beneficiaries: prev.beneficiaries.some((b) => b.accountNumber === accountNumber)
        ? prev.beneficiaries
        : [{ id: `ben-${Date.now()}`, name: recipientName, bank, accountNumber }, ...prev.beneficiaries],
    }));
    pushToast(`Sent ${formatNaira(amount)} to ${recipientName} (${bank}).`);
    return true;
  };

  const payBill = (amount: number, biller: string, meterOrPhone: string) => {
    if (amount <= 0 || amount > state.balance) {
      pushToast('Insufficient available balance for bill payment.', 'warning');
      return false;
    }
    const tx: TransactionRecord = {
      id: `tx-${Date.now()}`,
      reference: makeReference(),
      title: `Bill Payment — ${biller} (${meterOrPhone})`,
      counterparty: biller,
      category: 'Bills',
      amount: -amount,
      timestamp: nowTimestamp(),
      status: 'Successful',
      branch: 'Lagos HQ — Victoria Island',
    };
    setState((prev) => ({
      ...prev,
      balance: prev.balance - amount,
      transactions: [tx, ...prev.transactions],
    }));
    pushToast(`${biller} payment of ${formatNaira(amount)} completed.`);
    return true;
  };

  const addToSavingsGoal = (goalId: string, amount: number) => {
    if (amount <= 0 || amount > state.balance) {
      pushToast('Insufficient available balance to top up savings.', 'warning');
      return false;
    }
    const goal = state.savingsGoals.find((g) => g.id === goalId);
    const tx: TransactionRecord = {
      id: `tx-${Date.now()}`,
      reference: makeReference(),
      title: `Savings Deposit — ${goal?.name ?? 'Savings Plan'}`,
      counterparty: `${state.profile.firstName} ${state.profile.lastName}`,
      category: 'Savings',
      amount: -amount,
      timestamp: nowTimestamp(),
      status: 'Successful',
      branch: 'Lagos HQ — Victoria Island',
    };
    setState((prev) => ({
      ...prev,
      balance: prev.balance - amount,
      savingsGoals: prev.savingsGoals.map((g) =>
        g.id === goalId ? { ...g, saved: g.saved + amount } : g
      ),
      transactions: [tx, ...prev.transactions],
    }));
    pushToast(`Added ${formatNaira(amount)} to ${goal?.name ?? 'savings goal'}.`);
    return true;
  };

  const createSavingsGoal: AppContextValue['createSavingsGoal'] = (
    name,
    planType,
    target,
    cadence,
    initialDeposit
  ) => {
    if (initialDeposit < 0 || initialDeposit > state.balance) {
      pushToast('Initial deposit exceeds available balance.', 'warning');
      return false;
    }
    const newGoal: SavingsGoal = {
      id: `goal-${Date.now()}`,
      name,
      planType,
      saved: initialDeposit,
      target: Math.max(target, 10000),
      rate: planType === 'Fixed' ? 12 : planType === 'Target' ? 10 : 8,
      cadence,
      maturityDate: 'Dec 15, 2027',
    };
    const nextTxs =
      initialDeposit > 0
        ? [
            {
              id: `tx-${Date.now()}`,
              reference: makeReference(),
              title: `New Savings Plan — ${name}`,
              counterparty: `${state.profile.firstName} ${state.profile.lastName}`,
              category: 'Savings' as const,
              amount: -initialDeposit,
              timestamp: nowTimestamp(),
              status: 'Successful' as const,
              branch: 'Lagos HQ — Victoria Island',
            },
            ...state.transactions,
          ]
        : state.transactions;
    setState((prev) => ({
      ...prev,
      balance: prev.balance - initialDeposit,
      savingsGoals: [newGoal, ...prev.savingsGoals],
      transactions: nextTxs,
    }));
    pushToast(`Created ${name} (${planType} Savings).`);
    return true;
  };

  const contributeThrift = (planId: string) => {
    const plan = state.thriftPlans.find((p) => p.id === planId);
    if (!plan) return false;
    if (plan.contributionAmount > state.balance) {
      pushToast('Insufficient available balance for thrift contribution.', 'warning');
      return false;
    }
    const tx: TransactionRecord = {
      id: `tx-${Date.now()}`,
      reference: makeReference(),
      title: `Thrift Contribution — ${plan.name}`,
      counterparty: `${state.profile.firstName} ${state.profile.lastName}`,
      category: 'Thrift',
      amount: -plan.contributionAmount,
      timestamp: nowTimestamp(),
      status: 'Successful',
      branch: 'Lagos HQ — Victoria Island',
    };
    setState((prev) => ({
      ...prev,
      balance: prev.balance - plan.contributionAmount,
      thriftPlans: prev.thriftPlans.map((p) => {
        if (p.id !== planId) return p;
        const nextSlots = Math.min(p.totalSlots, p.completedSlots + 1);
        return {
          ...p,
          completedSlots: nextSlots,
          totalContributed: p.totalContributed + p.contributionAmount,
          status: nextSlots >= p.totalSlots ? 'Completed' : 'On track',
        };
      }),
      transactions: [tx, ...prev.transactions],
    }));
    pushToast(`Contributed ${formatNaira(plan.contributionAmount)} to ${plan.name}.`);
    return true;
  };

  const makeLoanRepayment = async (loanId: string, amount: number) => {
    const loan = state.loans.find((l) => l.id === loanId);
    if (!loan || amount <= 0 || amount > state.balance) {
      pushToast('Check repayment amount and available balance.', 'warning');
      return false;
    }
    if (/^\d+$/.test(loanId)) {
      try {
        await recordRepayment(Number(loanId), amount.toFixed(2), `web-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`);
      } catch {
        pushToast('Repayment could not be recorded. No balance was changed.', 'warning');
        return false;
      }
    }
    const remaining = Math.max(0, loan.totalRepayable - loan.paidAmount);
    const applied = Math.min(amount, remaining);
    const tx: TransactionRecord = {
      id: `tx-${Date.now()}`,
      reference: makeReference(),
      title: `Loan Repayment — ${loan.title}`,
      counterparty: `${state.profile.firstName} ${state.profile.lastName}`,
      category: 'Loan',
      amount: -applied,
      timestamp: nowTimestamp(),
      status: 'Successful',
      branch: 'Lagos HQ — Victoria Island',
    };
    setState((prev) => ({
      ...prev,
      balance: prev.balance - applied,
      loans: prev.loans.map((l) => {
        if (l.id !== loanId) return l;
        const newPaid = l.paidAmount + applied;
        return {
          ...l,
          paidAmount: newPaid,
          status: newPaid >= l.totalRepayable ? 'Paid Off' : 'Active',
        };
      }),
      transactions: [tx, ...prev.transactions],
    }));
    pushToast(`Loan repayment of ${formatNaira(applied)} recorded.`);
    return true;
  };

  const applyForLoan: AppContextValue['applyForLoan'] = async (title, type, amount, durationMonths) => {
    if (amount <= 0) return false;
    try {
      const products = await fetchPublicProducts();
      const product = products.find((item) => amount >= Number(item.min_amount) && amount <= Number(item.max_amount) && durationMonths === item.term_months);
      if (!product) {
        pushToast('No published loan product matches this amount and term.', 'warning');
        return false;
      }
      await submitLoanApplication(product.id, title || `${type} loan`, amount, product.term_months);
      const rate = Number(product.annual_rate);
      const totalRepayable = Math.round(amount + amount * (rate / 100));
      const newLoan: LoanRecord = { id: `application-${Date.now()}`, title, type, principal: amount, totalRepayable, paidAmount: 0, nextInstallment: Math.round(totalRepayable / durationMonths), nextDueDate: 'Pending approval', durationMonths, rate, status: 'Pending Review' };
      const newQueueItem: LoanQueueItem = { id: `application-${Date.now()}`, customerName: `${state.profile.firstName} ${state.profile.lastName}`, loanType: type, amount, durationMonths, creditScore: 'Pending assessment', branch: 'Atbridge Technologies Limited', status: 'Pending' };
      setState((prev) => ({ ...prev, loans: [newLoan, ...prev.loans], loanQueue: [newQueueItem, ...prev.loanQueue] }));
      pushToast(`Submitted ${type} loan application for ${formatNaira(amount)}.`);
      return true;
    } catch {
      pushToast('Loan application could not be submitted. Please try again.', 'warning');
      return false;
    }
  };

  const applyPropertyFinancing = (propertyTitle: string, depositAmount: number) => {
    setState((prev) => ({
      ...prev,
      notifications: [
        {
          id: `n-${Date.now()}`,
          text: `Property financing inquiry logged for ${propertyTitle} (initial deposit ${formatNaira(depositAmount, 0)}).`,
          time: 'Just now',
          read: false,
        },
        ...prev.notifications,
      ],
    }));
    pushToast(`Property financing request submitted for ${propertyTitle}.`);
  };

  const addBeneficiary = (name: string, bank: string, accountNumber: string) => {
    setState((prev) => ({
      ...prev,
      beneficiaries: [{ id: `ben-${Date.now()}`, name, bank, accountNumber }, ...prev.beneficiaries],
    }));
    pushToast(`Saved ${name} to beneficiaries.`);
  };

  const updateSecuritySettings = (patch: Partial<Pick<CustomerProfile, 'twoFactorEnabled' | 'pinSet'>>) => {
    setState((prev) => ({
      ...prev,
      profile: { ...prev.profile, ...patch },
    }));
    pushToast('Security preferences updated.');
  };

  const completeRegistration = (data: Partial<CustomerProfile>) => {
    setState((prev) => ({
      ...prev,
      route: 'dashboard',
      customerSection: 'dashboard',
      profile: {
        ...prev.profile,
        ...data,
        kycVerified: false,
        kycTier: 'Pending verification',
      },
    }));
    pushToast('Registration completed! Welcome to your Atbridge Technologies Limited dashboard.');
  };

  const markNotificationsRead = () => {
    setState((prev) => ({
      ...prev,
      notifications: prev.notifications.map((n) => ({ ...n, read: true })),
    }));
  };

  const approveKyc = (id: string) => {
    const item = state.kycQueue.find((k) => k.id === id);
    setState((prev) => ({
      ...prev,
      kycQueue: prev.kycQueue.map((k) => (k.id === id ? { ...k, status: 'Approved' } : k)),
    }));
    addAuditLog('KYC Approved', `Verified KYC dossier for ${item?.customerName ?? id}.`);
    pushToast('KYC dossier approved.');
  };

  const rejectKyc = (id: string) => {
    const item = state.kycQueue.find((k) => k.id === id);
    setState((prev) => ({
      ...prev,
      kycQueue: prev.kycQueue.map((k) => (k.id === id ? { ...k, status: 'Rejected' } : k)),
    }));
    addAuditLog('KYC Rejected', `Returned KYC dossier for ${item?.customerName ?? id}.`);
    pushToast('KYC dossier returned for resubmission.', 'warning');
  };

  const approveLoan = (id: string) => {
    const item = state.loanQueue.find((l) => l.id === id);
    setState((prev) => ({
      ...prev,
      loanQueue: prev.loanQueue.map((l) => (l.id === id ? { ...l, status: 'Approved' } : l)),
    }));
    addAuditLog(
      'Loan Approved',
      `Approved ${item?.loanType ?? ''} facility (${formatNaira(item?.amount ?? 0, 0)}) for ${item?.customerName ?? id}.`
    );
    pushToast('Loan facility approved for disbursement.');
  };

  const declineLoan = (id: string) => {
    const item = state.loanQueue.find((l) => l.id === id);
    setState((prev) => ({
      ...prev,
      loanQueue: prev.loanQueue.map((l) => (l.id === id ? { ...l, status: 'Declined' } : l)),
    }));
    addAuditLog('Loan Declined', `Declined loan application for ${item?.customerName ?? id}.`);
    pushToast('Loan application declined.', 'warning');
  };

  const approveWithdrawal = (id: string) => {
    const item = state.withdrawalQueue.find((w) => w.id === id);
    setState((prev) => ({
      ...prev,
      withdrawalQueue: prev.withdrawalQueue.map((w) => (w.id === id ? { ...w, status: 'Approved' } : w)),
    }));
    addAuditLog('Withdrawal Released', `Released payout for ${item?.customerName ?? id}.`);
    pushToast('High-value payout released.');
  };

  const rejectWithdrawal = (id: string) => {
    const item = state.withdrawalQueue.find((w) => w.id === id);
    setState((prev) => ({
      ...prev,
      withdrawalQueue: prev.withdrawalQueue.map((w) => (w.id === id ? { ...w, status: 'Rejected' } : w)),
    }));
    addAuditLog('Withdrawal Held', `Placed payout hold for ${item?.customerName ?? id}.`);
    pushToast('Withdrawal request placed on hold.', 'warning');
  };

  const resetDemoData = () => {
    localStorage.removeItem(STORAGE_KEY);
    setState((prev) => ({
      ...getInitialState(publishedTheme.general.defaultModeForNewUsers),
      themePreference: prev.themePreference,
      route: prev.route,
      adminSection: prev.adminSection,
      adminLoanProductId: prev.adminLoanProductId,
      adminLoanProductEdit: prev.adminLoanProductEdit,
      adminLoanApplicationId: prev.adminLoanApplicationId,
      adminLoanId: prev.adminLoanId,
    }));
    pushToast('Demo ledger reset to initial baseline.', 'info');
  };

  return (
    <AppContext.Provider
      value={{
        ...state,
        theme: resolvedTheme,
        activeThemeConfig,
        publishedTheme,
        draftTheme,
        previewThemeOverride,
        auditTrail,
        navigate,
        setCustomerSection,
        setAdminSection,
        setCalculatorTab,
        toggleTheme,
        setThemePreference,
        saveThemeDraft,
        publishTheme,
        resetThemeToDefault,
        startThemePreview,
        stopThemePreview,
        addAuditLog,
        toasts,
        pushToast,
        dismissToast,
        moduleAvailability,
        refreshModuleAvailability,
        moduleAvailable,
        fundAccount,
        withdrawMoney,
        sendMoney,
        payBill,
        addToSavingsGoal,
        createSavingsGoal,
        contributeThrift,
        makeLoanRepayment,
        applyForLoan,
        applyPropertyFinancing,
        addBeneficiary,
        updateSecuritySettings,
        completeRegistration,
        markNotificationsRead,
        approveKyc,
        rejectKyc,
        approveLoan,
        declineLoan,
        approveWithdrawal,
        rejectWithdrawal,
        resetDemoData,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export const useApp = () => {
  const ctx = useContext(AppContext);
  if (!ctx) throw new Error('useApp must be used inside AppProvider');
  return ctx;
};
