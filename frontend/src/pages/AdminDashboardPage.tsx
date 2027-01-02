import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { BrandLogo } from '../components/BrandLogo';
import { formatNaira } from '../data/finserveData';
import { AdminSection, ThemeModePreference } from '../types';
import { AdminThemeManager } from '../components/AdminThemeManager';
import { ApiError, archiveAdminCustomer, changeAdminLoanProductStatus, createAdminLoanProduct, fetchAdminApplications, fetchAdminApplicationCount, fetchAdminApprovalCount, fetchAdminCustomers, fetchAdminDashboard, fetchAdminKycSummary, fetchAdminLoanProducts, fetchCurrentUser, AdminDashboardMetrics, ApiUser, CustomerLoanApplication, KycSummary, LoanProduct } from '../lib/api';
import { AdminCustomerDetailsPage } from './AdminCustomerDetailsPage';
import { CreateLoanProductModal, LoanProductFormState, LoanProductManagementModal } from '../components/CreateLoanProductModal';
import { AdminLoanApplicationsPage, AdminLoanOverviewPage, AdminLoanProductDetailsPage, AdminLoanProductsPage, AdminLoanUnavailablePage } from './AdminLoanPages';
import { AdminLoanProductFormPage } from './AdminLoanProductFormPage';
import { AdminLoanApplicationDetailsPage } from './AdminLoanApplicationReviewPage';
import { AdminLoanDisbursementPage } from './AdminLoanDisbursementPage';
import { AdminActiveLoansPage } from './AdminActiveLoansPage';
import { AdminOfferLetterTemplateEditorPage, AdminOfferLetterTemplatesPage } from './AdminOfferLetterTemplatesPage';
import { AdminGeneratedOffersPage } from './AdminGeneratedOffersPage';
import { AdminCreditAssessmentPage } from './AdminCreditAssessmentPage';
import { AdminCreditAssessmentSettingsPage } from './AdminCreditAssessmentSettingsPage';
import { AdminRepaymentDetailsPage, AdminRepaymentsPage } from './AdminRepaymentsPage';
import { AdminBulkRepaymentsPage, AdminCollectionAgentsPage, AdminRepaymentReconciliationPage, AdminRepaymentRemittancesPage, AdminRepaymentReportsPage, AdminRepaymentSettingsPage } from './AdminRepaymentOperationsPage';
import { AdminCollectionWorkspacePage } from './AdminCollectionWorkspacePage';
import { AdminLoanRecoveryPage } from './AdminLoanRecoveryPage';
import { AdminSettledLoansPage } from './AdminSettledLoansPage';
import { AdminStaffManagementPage } from './AdminStaffManagementPage';
import { AdminAdministrationPage } from './AdminAdministrationPage';
import { AdminKycPage, AdminKycQueueState, DEFAULT_ADMIN_KYC_QUEUE_STATE } from './AdminKycPage';
import { AdminCustomerAssistancePage } from './AdminCustomerAssistancePage';
import { AdminAccountingPage } from './AdminAccountingPage';
import { AdminModuleManagementPage } from './AdminModuleManagementPage';
import { AdminEmailProvidersPage } from './AdminEmailProvidersPage';
import { AdminCommunicationPage } from './AdminCommunicationPage';
import { AdminThriftPages } from './AdminThriftPages';
import { AdminPropertyPages } from './AdminPropertyPages';
import { Pagination } from '../components/Pagination';
import { canAccess, isSuperAdmin } from '../lib/authorization';

const loanStatusLabel = (status: string) => {
  const labels: Record<string, string> = {
    pending_approval: 'Pending',
    submitted: 'Pending',
    under_review: 'Pending',
    resubmitted: 'Pending',
    approved: 'Approved',
    rejected: 'Rejected',
  };
  return labels[status] ?? status.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
};

const loanStatusClass = (status: string) => {
  if (status === 'approved') return 'bg-emerald-100 text-emerald-800';
  if (status === 'rejected') return 'bg-red-100 text-red-700';
  return 'bg-amber-100 text-amber-800';
};

const staffRoleLabels: Record<string, string> = {
  super_admin: 'Super Administrator',
  administrator: 'Administrator',
  loan_officer: 'Loan Officer',
  credit_officer: 'Credit Officer',
  compliance_officer: 'Compliance Officer',
  kyc_officer: 'KYC Officer',
  approving_officer: 'Approving Officer',
  accountant: 'Accountant',
  collection_agent: 'Collection Agent',
  branch_manager: 'Branch Manager',
  operations_officer: 'Operations Officer',
  customer_service_officer: 'Customer Service Officer',
  loan_approver: 'Loan Approver',
  finance_officer: 'Finance Officer',
};

const formatStaffRole = (role?: string) => {
  if (!role) return 'Administrator';
  return staffRoleLabels[role] ?? role.replace(/_/g, ' ').replace(/\b\w/g, (letter) => letter.toUpperCase());
};

export const AdminDashboardPage: React.FC = () => {
  const {
    navigate,
    adminSection,
    adminCustomerId,
    adminCustomerEdit,
    adminKycCustomerId,
    adminLoanProductId,
    adminLoanApplicationId,
    adminLoanId,
    adminOfferLetterTemplateId,
    setAdminSection,
    theme,
    toggleTheme,
    themePreference,
    setThemePreference,
    activeThemeConfig,
    previewThemeOverride,
    stopThemePreview,
    auditTrail,
    kycQueue,
    withdrawalQueue,
    approveKyc,
    rejectKyc,
    approveWithdrawal,
    rejectWithdrawal,
    fundAccount,
    pushToast,
    resetDemoData,
    moduleAvailable,
    refreshModuleAvailability,
  } = useApp();

  const [searchQuery, setSearchQuery] = useState('');
  const [branchFilter, setBranchFilter] = useState('All Branches (6)');
  const [dateRange, setDateRange] = useState('Last 30 Days');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [serverDashboard, setServerDashboard] = useState<AdminDashboardMetrics | null>(null);
  const [serverCustomers, setServerCustomers] = useState<ApiUser[]>([]);
  const [customerOnboardingFilter, setCustomerOnboardingFilter] = useState('all');
  const [customersLoading, setCustomersLoading] = useState(false);
  const [openCustomerMenu, setOpenCustomerMenu] = useState<string | null>(null);
  const [customerMenuPosition, setCustomerMenuPosition] = useState<{ top: number; left: number } | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<{ id: number; name: string; reference: string } | null>(null);
  const [deleteReason, setDeleteReason] = useState('');
  const [deletingCustomer, setDeletingCustomer] = useState(false);
  const [serverProducts, setServerProducts] = useState<LoanProduct[]>([]);
  const [serverApplications, setServerApplications] = useState<CustomerLoanApplication[]>([]);
  const [staffUser, setStaffUser] = useState<ApiUser | null>(null);
  const [permissionsReady, setPermissionsReady] = useState(false);
  const [approvalCount, setApprovalCount] = useState<number | null>(null);
  const [pendingApplicationCount, setPendingApplicationCount] = useState<number | null>(null);
  const [pendingKycSummaryCount, setPendingKycSummaryCount] = useState<number | null>(null);
  const pendingKycCountRequest = React.useRef<AbortController | null>(null);
  const [applicationQuery, setApplicationQuery] = useState('');
  const [applicationProductFilter, setApplicationProductFilter] = useState('all');
  const [applicationStatusFilter, setApplicationStatusFilter] = useState('all');
  const [applicationPage, setApplicationPage] = useState(1);
  const [customerPage, setCustomerPage] = useState(1);
  const [kycPage, setKycPage] = useState(1);
  const [withdrawalPage, setWithdrawalPage] = useState(1);
  const [kycQueueState, setKycQueueState] = useState<AdminKycQueueState>(DEFAULT_ADMIN_KYC_QUEUE_STATE);
  const [newProduct, setNewProduct] = useState<LoanProductFormState>({ name: '', slug: '', min_amount: '50000', max_amount: '500000', annual_rate: '24', term_months: '6', description: '' });
  const [savingProduct, setSavingProduct] = useState(false);
  const [createProductModalOpen, setCreateProductModalOpen] = useState(false);
  const [manageProductsModalOpen, setManageProductsModalOpen] = useState(false);
  const [productFormError, setProductFormError] = useState('');
  const [updatingProductId, setUpdatingProductId] = useState<number | null>(null);
  const createProductButtonRef = React.useRef<HTMLButtonElement>(null);

  const refreshApprovalCount = () => {
    fetchAdminApprovalCount().then((result) => setApprovalCount(result.count)).catch(() => undefined);
  };
  const refreshPendingApplicationCount = () => {
    fetchAdminApplicationCount()
      .then((result) => setPendingApplicationCount(result.count))
      .catch(() => {
        // Keep the navigation badge usable while an older backend process is
        // restarting and does not yet expose the dedicated count endpoint.
        fetchAdminApplications()
          .then((applications) => {
            const pendingStatuses = ['submitted', 'resubmitted', 'pending_approval', 'awaiting_approval'];
            setPendingApplicationCount(applications.filter((application) => pendingStatuses.includes(application.status)).length);
          })
          .catch(() => setPendingApplicationCount(null));
      });
  };
  const refreshPendingKycCount = React.useCallback(() => {
    pendingKycCountRequest.current?.abort();
    const controller = new AbortController();
    pendingKycCountRequest.current = controller;
    fetchAdminKycSummary({ branch: branchFilter === 'All Branches (6)' ? undefined : branchFilter.startsWith('Lagos HQ') ? 'Lagos HQ' : branchFilter, signal: controller.signal })
      .then((summary) => {
        if (!controller.signal.aborted) setPendingKycSummaryCount(summary.pending);
      })
      .catch((error) => {
        // Keep the last confirmed count visible during transient reloads or
        // an aborted request; an error is not proof that the count is zero.
        if (error?.name !== 'AbortError') return;
      });
  }, [branchFilter]);
  const handleKycSummaryChange = React.useCallback((summary: KycSummary) => {
    setPendingKycSummaryCount(summary.pending);
  }, []);

  const refreshCustomers = React.useCallback(async (showLoading = false) => {
    if (showLoading) setCustomersLoading(true);
    try {
      const customers = await fetchAdminCustomers();
      setServerCustomers(customers);
    } catch {
      setServerCustomers([]);
    } finally {
      if (showLoading) setCustomersLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchCurrentUser().then((user) => {
      setStaffUser(user);
    }).catch(() => undefined).finally(() => setPermissionsReady(true));
    refreshApprovalCount();
    refreshPendingApplicationCount();
    const handleApprovalQueueRefresh = () => {
      refreshApprovalCount();
      refreshPendingApplicationCount();
    };
    window.addEventListener('atbridge:approval-queue-refresh', handleApprovalQueueRefresh);
    return () => window.removeEventListener('atbridge:approval-queue-refresh', handleApprovalQueueRefresh);
  }, []);

  useEffect(() => {
    refreshPendingKycCount();
    const refresh = () => refreshPendingKycCount();
    const interval = window.setInterval(refresh, 30000);
    window.addEventListener('focus', refresh);
    window.addEventListener('atbridge:kyc-queue-refresh', refresh);
    return () => {
      window.clearInterval(interval);
      pendingKycCountRequest.current?.abort();
      window.removeEventListener('focus', refresh);
      window.removeEventListener('atbridge:kyc-queue-refresh', refresh);
    };
  }, [refreshPendingKycCount]);

  useEffect(() => {
    if (adminSection !== 'dashboard') return;
    fetchAdminDashboard().then(setServerDashboard).catch((error) => {
      setServerDashboard(null);
      if (error instanceof ApiError && error.status === 401) {
        navigate('adminLogin');
      }
    });
  }, [adminSection]);

  useEffect(() => {
    if (!['dashboard', 'customers'].includes(adminSection)) return;
    if (adminSection !== 'customers') return;
    setServerCustomers([]);
    void refreshCustomers(true);
    const refreshInterval = window.setInterval(() => { void refreshCustomers(); }, 10000);
    const handleWindowFocus = () => { void refreshCustomers(); };
    window.addEventListener('focus', handleWindowFocus);
    return () => {
      window.clearInterval(refreshInterval);
      window.removeEventListener('focus', handleWindowFocus);
    };
  }, [adminSection, refreshCustomers]);

  useEffect(() => {
    if (adminSection !== 'loans') return;
    fetchAdminLoanProducts().then(setServerProducts).catch(() => setServerProducts([]));
    fetchAdminApplications().then(setServerApplications).catch(() => setServerApplications([]));
    setApplicationPage(1);
  }, [adminSection]);

  const createProduct = async (event: React.FormEvent) => {
    event.preventDefault();
    const minimumAmount = Number(newProduct.min_amount);
    const maximumAmount = Number(newProduct.max_amount);
    const tenor = Number(newProduct.term_months);
    const rate = Number(newProduct.annual_rate);
    if (!newProduct.name.trim()) {
      setProductFormError('Product name is required.');
      return;
    }
    if (!newProduct.slug.trim() || !/^[a-z0-9-]+$/.test(newProduct.slug)) {
      setProductFormError('Product code is required and may contain only lowercase letters, numbers and hyphens.');
      return;
    }
    if (!Number.isFinite(minimumAmount) || minimumAmount <= 0 || !Number.isFinite(maximumAmount) || maximumAmount < minimumAmount) {
      setProductFormError('Enter valid loan amounts. The maximum amount must not be less than the minimum amount.');
      return;
    }
    if (!Number.isInteger(tenor) || tenor < 1 || tenor > 120) {
      setProductFormError('Tenor must be between 1 and 120 months.');
      return;
    }
    if (!Number.isFinite(rate) || rate < 0) {
      setProductFormError('Interest rate must be zero or greater.');
      return;
    }
    setProductFormError('');
    setSavingProduct(true);
    try {
      const product = await createAdminLoanProduct({
        ...newProduct,
        min_amount: newProduct.min_amount,
        max_amount: newProduct.max_amount,
        annual_rate: newProduct.annual_rate,
        term_months: Number(newProduct.term_months),
        repayment_frequency: 'monthly',
        interest_method: 'flat',
        is_published: true,
        configuration: { category: 'general', rate_period: 'annual', min_term_months: Number(newProduct.term_months), max_term_months: Number(newProduct.term_months), repayment_frequencies: ['monthly'] },
      });
      setServerProducts((current) => [...current, product]);
      setNewProduct({ name: '', slug: '', min_amount: '50000', max_amount: '500000', annual_rate: '24', term_months: '6', description: '' });
      setCreateProductModalOpen(false);
      createProductButtonRef.current?.focus();
      pushToast('Loan product saved and is now available for customer applications.');
    } catch (error) {
      setProductFormError(error instanceof ApiError ? error.message : 'Unable to create the loan product.');
    } finally {
      setSavingProduct(false);
    }
  };

  const updateProductStatus = async (productId: number, action: 'publish' | 'activate' | 'deactivate' | 'archive') => {
    if (updatingProductId !== null) return;
    setUpdatingProductId(productId);
    try {
      const updated = await changeAdminLoanProductStatus(productId, action);
      setServerProducts((current) => current.map((product) => product.id === productId ? updated : product));
      const statusLabel = { publish: 'published', activate: 'activated', deactivate: 'deactivated', archive: 'archived' }[action];
      pushToast(`Loan product ${statusLabel}.`);
    } catch (error) {
      pushToast(error instanceof ApiError ? error.message : 'Unable to update the product status.', 'warning');
    } finally {
      setUpdatingProductId(null);
    }
  };

  useEffect(() => {
    if (!mobileMenuOpen) return undefined;
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    return () => {
      document.body.style.overflow = previousOverflow;
    };
  }, [mobileMenuOpen]);

  useEffect(() => {
    const closeMenu = (event: MouseEvent) => {
      const target = event.target as Element | null;
      if (!target?.closest('[data-customer-action-menu]')) {
        setOpenCustomerMenu(null);
        setCustomerMenuPosition(null);
      }
    };
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpenCustomerMenu(null);
        setCustomerMenuPosition(null);
      }
    };
    document.addEventListener('mousedown', closeMenu);
    document.addEventListener('keydown', closeOnEscape);
    return () => {
      document.removeEventListener('mousedown', closeMenu);
      document.removeEventListener('keydown', closeOnEscape);
    };
  }, []);

  const confirmArchiveCustomer = async () => {
    if (!deleteTarget || deleteReason.trim().length < 3) return;
    setDeletingCustomer(true);
    try {
      await archiveAdminCustomer(deleteTarget.id, deleteReason.trim());
      setServerCustomers((current) => current.filter((customer) => customer.id !== deleteTarget.id));
      pushToast('Customer archived safely; financial history was preserved.');
      setDeleteTarget(null);
      setDeleteReason('');
    } catch (error) {
      pushToast(error instanceof ApiError ? error.message : 'Unable to archive this customer.', 'warning');
    } finally {
      setDeletingCustomer(false);
    }
  };

  // Teller form state
  const [tellerAcct, setTellerAcct] = useState('0123456789');
  const [tellerAmt, setTellerAmt] = useState('50000');

  const pendingKycCount = pendingKycSummaryCount ?? serverDashboard?.pending_kyc;
  // Super Admin is a trusted role-level override. Do not make the complete
  // Loan Management section depend on a hydrated permission-row response;
  // backend endpoints still enforce the same role/permission rules.
  const hasFullAdminAccess = Boolean(staffUser && (isSuperAdmin(staffUser) || staffUser.permissions?.includes('*')));
  const isSuperAdminSession = Boolean(staffUser && isSuperAdmin(staffUser));
  // Super Admin can configure module availability, but must never lose access
  // to the admin shell. Other staff roles inherit the configured state.
  const moduleVisible = (moduleKey: string) => isSuperAdminSession || moduleAvailable(moduleKey);
  // The admin dashboard is also a module consumer. Keep its KPIs, queues and
  // ledger links synchronized with the module switches for non-super-admins.
  const dashboardModules = {
    savings: moduleVisible('savings-thrift'),
    thrift: moduleVisible('thrift-management'),
    transactions: moduleVisible('transactions'),
    kyc: moduleVisible('kyc'),
    activeLoans: moduleVisible('active-loans'),
    repayments: moduleVisible('repayments'),
    loanApplications: moduleVisible('loan-applications'),
    loanApprovals: moduleVisible('loan-approvals'),
  };
  const showApprovalQueue = dashboardModules.kyc || dashboardModules.loanApprovals || dashboardModules.transactions;
  const showPortfolioViews = dashboardModules.transactions || dashboardModules.savings || dashboardModules.thrift;
  const can = (permission: string) => Boolean(
    staffUser && (hasFullAdminAccess || (permissionsReady && canAccess(staffUser, permission)))
  );
  const requiredPermissions: Partial<Record<AdminSection, string[]>> = {
    'customer-create': ['customers.create'],
    'customer-incomplete': ['customers.view'],
    'loan-products': ['loan_products.view'],
    'loan-product-create': ['loan_products.create'],
    'loan-product-detail': ['loan_products.view'],
    'loan-product-edit': ['loan_products.edit'],
    'loan-applications': ['applications.view'],
    'loan-application-detail': ['applications.view', 'loan_approvals.view'],
    'loan-approvals': ['loan_approvals.view'],
    'credit-assessment': ['credit_assessment.view'],
    'credit-assessment-settings': ['credit_assessment.manage'],
    'credit-assessment-categories': ['credit_assessment.view'],
    'credit-assessment-templates': ['credit_assessment.view'],
    'credit-assessment-scoring': ['credit_assessment.view'],
    'credit-assessment-risk': ['credit_assessment.view'],
    'credit-assessment-eligibility': ['credit_assessment.view'],
    'credit-assessment-advisory': ['credit_assessment.view'],
    'credit-assessment-verification': ['credit_assessment.view'],
    'credit-assessment-policies': ['credit_assessment.view'],
    'offer-letters': ['loan_offers.view'],
    'offer-letter-templates': ['loan_offers.manage_templates'],
    'offer-letter-template-create': ['loan_offers.manage_templates'],
    'offer-letter-template-edit': ['loan_offers.manage_templates'],
    'loan-disbursements': ['loan_disbursements.view'],
    'active-loans': ['active_loans.view'],
    repayments: ['repayments.view'],
    'repayment-bulk': ['repayments.import'],
    'repayment-agents': ['repayments.manage_agents'],
    'repayment-agent-remittances': ['repayments.record_remittance'],
    'repayment-employer-remittances': ['repayments.record_remittance'],
    'repayment-reconciliation': ['repayments.reconcile_funds'],
    'repayment-reports': ['repayments.reports'],
    'repayment-settings': ['repayments.settings'],
    'repayment-detail': ['repayments.view'],
    'collection-dashboard': ['collections.dashboard.view'],
    'collection-assigned-customers': ['collections.customers.view'],
    'collection-daily': ['collections.customers.view'],
    'collection-record': ['collections.record'],
    'collection-history': ['collections.history.view'],
    'collection-receipts': ['collections.receipts.view'],
    'collection-my-remittances': ['collections.remittances.view', 'collections.remittances.create'],
    'collection-performance': ['collections.performance.view'],
    'loan-recovery': ['loan_recovery.view'],
    'settled-loans': ['settled_loans.view'],
    'property-dashboard': ['loan_products.view'],
    'property-listings': ['loan_products.view'],
    'property-applications': ['applications.view'],
    'property-purchases': ['loan_products.view'],
    'property-payments': ['loan_products.view'],
    'property-financing': ['property.financing.manage'],
    'property-media': ['property.media.manage'],
    'property-reports': ['property.reports.view'],
    gl: ['accounting.journals.view'],
    reports: ['accounting.reports.view'],
    'accounting-settings': ['accounting.audit.view'],
    administrators: ['staff.view'],
    'administrator-create': ['staff.create'],
    'roles-permissions': ['roles.manage'],
    'module-management': ['modules.manage'],
    'email-providers': ['email.providers.manage'],
    communication: ['communication.dashboard.view'],
    'thrift-dashboard': ['thrift.view'],
    'thrift-packages': ['thrift.packages.view'],
    'thrift-individual': ['thrift.accounts.view'],
    'thrift-groups': ['thrift.groups.view'],
    'thrift-members': ['thrift.members.manage'],
    'thrift-enrolment': ['thrift.enrol'],
    'thrift-schedule': ['thrift.accounts.view'],
    'thrift-contributions': ['thrift.contributions.view'],
    'thrift-outstanding': ['thrift.contributions.view'],
    'thrift-payouts': ['thrift.payouts.view'],
    'thrift-completed': ['thrift.accounts.view'],
    'thrift-reports': ['thrift.reports.view'],
    'thrift-settings': ['thrift.settings.manage'],
  };
  const sectionPermissions = requiredPermissions[adminSection] ?? [];
  const staffName = [staffUser?.first_name, staffUser?.last_name].filter(Boolean).join(' ') || 'Administrator';
  const staffRole = formatStaffRole(staffUser?.role);
  const staffInitials = staffName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('') || 'A';
  const sectionAllowed = !permissionsReady || Boolean(
    staffUser && (hasFullAdminAccess || sectionPermissions.length === 0 || sectionPermissions.some((permission) => canAccess(staffUser, permission)))
  );
  useEffect(() => {
    if (!permissionsReady || !staffUser || adminCustomerId || sectionAllowed) return;
    pushToast('You do not have permission to access this admin module.', 'warning');
    setAdminSection('dashboard');
  }, [adminCustomerId, permissionsReady, pushToast, sectionAllowed, setAdminSection, staffUser]);
  useEffect(() => {
    const moduleBySection: Partial<Record<AdminSection, string>> = {
      customers: 'customers',
      kyc: 'kyc',
      transactions: 'transactions',
      teller: 'teller-operations',
      'savings-thrift': 'savings-thrift',
      loans: 'loan-management',
      'loan-products': 'loan-products',
      'loan-product-create': 'loan-products',
      'loan-product-detail': 'loan-products',
      'loan-product-edit': 'loan-products',
      'loan-applications': 'loan-applications',
      'loan-application-detail': 'loan-applications',
      'loan-approvals': 'loan-approvals',
      'credit-assessment': 'credit-assessment',
      'offer-letters': 'offer-letters',
      'offer-letter-templates': 'offer-letters',
      'loan-disbursements': 'loan-disbursements',
      'active-loans': 'active-loans',
      repayments: 'repayments',
      'repayment-detail': 'repayments',
      'loan-recovery': 'loan-recovery',
      'settled-loans': 'settled-loans',
      property: 'property-financing',
      'property-dashboard': 'property-financing',
      'property-listings': 'property-financing',
      'property-applications': 'property-financing',
      'property-purchases': 'property-financing',
      'property-payments': 'property-financing',
      'property-financing': 'property-financing',
      'property-media': 'property-financing',
      'property-reports': 'property-financing',
      gl: 'accounting',
      reports: 'reports',
      administrators: 'administrators',
      'administrator-create': 'administrators',
      'roles-permissions': 'roles-permissions',
      'module-management': 'module-management',
      communication: 'communication-management',
      'thrift-dashboard': 'thrift-management',
      'thrift-packages': 'thrift-packages',
      'thrift-individual': 'thrift-individual',
      'thrift-groups': 'thrift-groups',
      'thrift-members': 'thrift-members',
      'thrift-enrolment': 'thrift-enrolment',
      'thrift-schedule': 'thrift-schedule',
      'thrift-contributions': 'thrift-contributions',
      'thrift-outstanding': 'thrift-outstanding',
      'thrift-payouts': 'thrift-payouts',
      'thrift-completed': 'thrift-completed',
      'thrift-reports': 'thrift-reports',
      'thrift-settings': 'thrift-settings',
    };
    const moduleKey = moduleBySection[adminSection];
    if (moduleKey && !moduleVisible(moduleKey)) {
      pushToast('This admin module is currently unavailable.', 'warning');
      setAdminSection('dashboard');
    }
  }, [adminSection, moduleVisible, pushToast, setAdminSection]);
  useEffect(() => {
    if (!permissionsReady || !staffUser || adminSection !== 'dashboard') return;
    const collectionOnly = staffUser.role === 'collection_agent' && Boolean(staffUser.permissions?.includes('collections.dashboard.view'));
    if (collectionOnly) setAdminSection('collection-dashboard');
  }, [adminSection, permissionsReady, setAdminSection, staffUser]);
  const loanNavigation: Array<[AdminSection, string, string, string]> = [
    ['loan-products', 'Loan Products', 'layers', 'loan_products.view'],
    ['offer-letter-templates', 'Manage Template', 'description', 'loan_offers.manage_templates'],
    ['loan-applications', 'Loan Applications', 'description', 'applications.view'],
    ['credit-assessment', 'Credit Assessment', 'fact_check', 'credit_assessment.view'],
    ['offer-letters', 'Offer Letters', 'draft', 'loan_offers.view'],
    ['loan-disbursements', 'Loan Disbursement', 'payments', 'loan_disbursements.view'],
    ['active-loans', 'Active Loans', 'account_balance', 'active_loans.view'],
    ['repayments', 'Repayments', 'receipt_long', 'repayments.view'],
    ['loan-recovery', 'Loan Recovery', 'support_agent', 'loan_recovery.view'],
    ['settled-loans', 'Settled Loans', 'task_alt', 'settled_loans.view'],
  ];
  const visibleLoanNavigation = loanNavigation.filter(([, , , permission]) => can(permission));
  const thriftNavigation: Array<[AdminSection, string, string, string]> = [
    ['thrift-dashboard', 'Thrift Dashboard', 'dashboard', 'thrift.view'],
    ['thrift-packages', 'Thrift Packages', 'inventory_2', 'thrift.packages.view'],
    ['thrift-individual', 'Individual Thrift', 'person', 'thrift.accounts.view'],
    ['thrift-groups', 'Rotation Groups', 'groups', 'thrift.groups.view'],
    ['thrift-members', 'Thrift Members', 'group', 'thrift.members.manage'],
    ['thrift-enrolment', 'Enrol Thrift Member', 'person_add', 'thrift.enrol'],
    ['thrift-schedule', 'Rotation Schedule', 'calendar_month', 'thrift.accounts.view'],
    ['thrift-contributions', 'Contributions', 'receipt_long', 'thrift.contributions.view'],
    ['thrift-outstanding', 'Outstanding Contributions', 'pending_actions', 'thrift.contributions.view'],
    ['thrift-payouts', 'Payout Management', 'payments', 'thrift.payouts.view'],
    ['thrift-completed', 'Completed Plans', 'task_alt', 'thrift.accounts.view'],
    ['thrift-reports', 'Thrift Reports', 'bar_chart', 'thrift.reports.view'],
    ['thrift-settings', 'Thrift Settings', 'settings', 'thrift.settings.manage'],
  ];
  const visibleThriftNavigation = thriftNavigation.filter(([, , , permission]) => can(permission) && moduleVisible('thrift-management'));
  const propertyNavigation: Array<[AdminSection, string, string, string]> = [
    ['property-dashboard', 'Property Dashboard', 'dashboard', 'loan_products.view'],
    ['property-listings', 'Property Listings', 'home_work', 'loan_products.view'],
    ['property-applications', 'Applications', 'assignment', 'applications.view'],
    ['property-purchases', 'Purchases & Handover', 'task_alt', 'loan_products.view'],
    ['property-payments', 'Payment Verification', 'payments', 'loan_products.view'],
    ['property-financing', 'Financing Rules', 'account_balance', 'property.financing.manage'],
    ['property-media', 'Media Gallery', 'perm_media', 'property.media.manage'],
    ['property-reports', 'Property Reports', 'bar_chart', 'property.reports.view'],
  ];
  const visiblePropertyNavigation = propertyNavigation.filter(([, , , permission]) => can(permission) && moduleVisible('property-financing'));
  const collectionNavigation: Array<[AdminSection, string, string, string]> = [
    ['collection-assigned-customers', 'Assigned Customers', 'group', 'collections.customers.view'],
    ['collection-daily', 'Daily Collections', 'today', 'collections.customers.view'],
    ['collection-record', 'Record Collection', 'payments', 'collections.record'],
    ['collection-history', 'Collection History', 'history', 'collections.history.view'],
    ['collection-receipts', 'Payment Receipts', 'receipt_long', 'collections.receipts.view'],
    ['collection-my-remittances', 'My Remittances', 'account_balance', 'collections.remittances.view'],
    ['collection-performance', 'Performance Reports', 'insights', 'collections.performance.view'],
  ];
  const visibleCollectionNavigation = collectionNavigation.filter(([, , , permission]) => can(permission));
  const visibleApprovalNavigation = can('loan_approvals.view');
  const pendingLoanCount = can('applications.view') ? (pendingApplicationCount ?? undefined) : undefined;
  const pendingWithdrawalCount: number | undefined = undefined;
  const dashboardMoney = (value: string | undefined) => (value === undefined ? '—' : formatNaira(Number(value), 0));

  const filteredTransactions = useMemo(() => {
    return (serverDashboard?.recent_transactions ?? []).map((transaction) => ({
      id: transaction.reference,
      reference: transaction.reference,
      counterparty: transaction.customer,
      amount: transaction.direction === 'debit' ? -Number(transaction.amount) : Number(transaction.amount),
      status: transaction.status,
    })).filter((transaction) => {
      const matchQuery =
        !searchQuery.trim() ||
        transaction.reference.toLowerCase().includes(searchQuery.toLowerCase()) ||
        transaction.counterparty.toLowerCase().includes(searchQuery.toLowerCase());
      return matchQuery;
    });
  }, [serverDashboard, searchQuery]);

  const filteredCustomers = useMemo(() => {
    return serverCustomers.map((customer) => ({
      id: String(customer.id),
      name: `${customer.first_name} ${customer.last_name}`,
      phone: customer.phone ?? customer.email,
      accountNumber: customer.profile?.customer_reference ?? `CUS-${customer.id}`,
      branch: 'Server directory',
      balance: 0,
      status: customer.is_active ? 'Active' : 'Inactive',
      onboarding: customer.onboarding,
    })).filter((customer) => {
      const haystack = `${customer.name} ${customer.phone} ${customer.accountNumber}`.toLowerCase();
      const onboardingStatus = customer.onboarding?.onboarding_status ?? 'not_started';
      const matchesOnboarding = customerOnboardingFilter === 'all'
        || (customerOnboardingFilter === 'incomplete' && ['not_started', 'in_progress'].includes(onboardingStatus))
        || (customerOnboardingFilter === 'ready_to_submit' && onboardingStatus === 'ready_to_submit')
        || (customerOnboardingFilter === 'submitted' && onboardingStatus === 'submitted')
        || (customerOnboardingFilter === 'completed' && onboardingStatus === 'completed');
      return (!searchQuery.trim() || haystack.includes(searchQuery.toLowerCase())) && matchesOnboarding;
    });
  }, [customerOnboardingFilter, serverCustomers, searchQuery]);

  const filteredLoanApplications = useMemo(() => {
    const query = applicationQuery.trim().toLowerCase();
    return serverApplications.filter((application) => {
      const customer = serverCustomers.find((item) => item.id === application.applicant_id);
      const product = serverProducts.find((item) => item.id === application.product_id);
      const customerName = customer ? `${customer.first_name} ${customer.last_name}` : `Customer #${application.applicant_id}`;
      const productName = product?.name ?? `Product #${application.product_id}`;
      const haystack = `${application.reference} ${application.purpose} ${customerName} ${customer?.phone ?? ''} ${productName}`.toLowerCase();
      const status = application.status.toLowerCase();
      const statusMatch = applicationStatusFilter === 'all'
        || (applicationStatusFilter === 'pending' && ['submitted', 'pending_approval', 'under_review', 'resubmitted'].includes(status))
        || status === applicationStatusFilter;
      return (!query || haystack.includes(query))
        && (applicationProductFilter === 'all' || String(application.product_id) === applicationProductFilter)
        && statusMatch;
    });
  }, [applicationProductFilter, applicationQuery, applicationStatusFilter, serverApplications, serverCustomers, serverProducts]);

  const customersPerPage = 10;
  const customerPageCount = Math.max(1, Math.ceil(filteredCustomers.length / customersPerPage));
  const visibleCustomers = filteredCustomers.slice((customerPage - 1) * customersPerPage, customerPage * customersPerPage);
  useEffect(() => { setCustomerPage(1); }, [searchQuery, branchFilter, customerOnboardingFilter]);
  useEffect(() => { if (customerPage > customerPageCount) setCustomerPage(customerPageCount); }, [customerPage, customerPageCount]);
  const kycPageSize = 8;
  const kycPageCount = Math.max(1, Math.ceil(kycQueue.length / kycPageSize));
  const visibleKycQueue = kycQueue.slice((kycPage - 1) * kycPageSize, kycPage * kycPageSize);
  const withdrawalPageSize = 8;
  const withdrawalPageCount = Math.max(1, Math.ceil(withdrawalQueue.length / withdrawalPageSize));
  const visibleWithdrawalQueue = withdrawalQueue.slice((withdrawalPage - 1) * withdrawalPageSize, withdrawalPage * withdrawalPageSize);
  useEffect(() => { if (kycPage > kycPageCount) setKycPage(kycPageCount); }, [kycPage, kycPageCount]);
  useEffect(() => { if (withdrawalPage > withdrawalPageCount) setWithdrawalPage(withdrawalPageCount); }, [withdrawalPage, withdrawalPageCount]);

  const loanApplicationsPerPage = 4;
  const loanApplicationPageCount = Math.max(1, Math.ceil(filteredLoanApplications.length / loanApplicationsPerPage));
  const visibleLoanApplications = filteredLoanApplications.slice(
    (applicationPage - 1) * loanApplicationsPerPage,
    applicationPage * loanApplicationsPerPage,
  );
  useEffect(() => { setApplicationPage(1); }, [applicationQuery, applicationProductFilter, applicationStatusFilter]);
  useEffect(() => { if (applicationPage > loanApplicationPageCount) setApplicationPage(loanApplicationPageCount); }, [applicationPage, loanApplicationPageCount]);
  const activeProductCount = serverProducts.filter((product) => product.status === 'active' || (product.status === undefined && product.is_published)).length;

  const handleDownloadReport = () => {
    const csv = [
      'Metric,Value,Branch,Period',
      `Total Customers,${serverDashboard?.customers ?? ''},"${branchFilter}","${dateRange}"`,
      `Active Customers,${serverDashboard?.active_customers ?? ''},"${branchFilter}","${dateRange}"`,
      `Total Customer Deposits,Not available,"${branchFilter}","${dateRange}"`,
      `Total Savings,Not available,"${branchFilter}","${dateRange}"`,
      `Total Disbursements,${serverDashboard?.total_disbursements ?? ''},"${branchFilter}","${dateRange}"`,
      `Principal Outstanding,${serverDashboard?.principal_outstanding ?? ''},"${branchFilter}","${dateRange}"`,
      `Pending KYC Reviews,${pendingKycCount ?? ''},"${branchFilter}","${dateRange}"`,
      `Pending Loan Apps,${pendingLoanCount ?? ''},"${branchFilter}","${dateRange}"`,
    ].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `Atbridge_Institutional_Report_${dateRange.replace(/\s+/g, '_')}.csv`;
    a.click();
    URL.revokeObjectURL(url);
    pushToast(`Downloaded institutional report (${dateRange}).`);
  };

  const navModuleKeys: Partial<Record<AdminSection, string>> = {
    customers: 'customers',
    kyc: 'kyc',
    'kyc-settings': 'kyc',
    'kyc-reports': 'kyc',
    transactions: 'transactions',
    teller: 'teller-operations',
    'savings-thrift': 'savings-thrift',
    loans: 'loan-management',
    'loan-products': 'loan-products',
    'loan-product-create': 'loan-products',
    'loan-product-detail': 'loan-products',
    'loan-product-edit': 'loan-products',
    'loan-applications': 'loan-applications',
    'loan-application-detail': 'loan-applications',
    'loan-approvals': 'loan-approvals',
    'credit-assessment': 'credit-assessment',
    'offer-letters': 'offer-letters',
    'offer-letter-templates': 'offer-letters',
    'loan-disbursements': 'loan-disbursements',
    'active-loans': 'active-loans',
    repayments: 'repayments',
    'repayment-bulk': 'repayments',
    'repayment-agents': 'repayments',
    'repayment-agent-remittances': 'repayments',
    'repayment-employer-remittances': 'repayments',
    'repayment-reconciliation': 'repayments',
    'repayment-reports': 'repayments',
    'repayment-settings': 'repayments',
    'repayment-detail': 'repayments',
    'loan-recovery': 'loan-recovery',
    'settled-loans': 'settled-loans',
    property: 'property-financing',
    'property-dashboard': 'property-financing',
    'property-listings': 'property-financing',
    'property-applications': 'property-financing',
    'property-purchases': 'property-financing',
    'property-payments': 'property-financing',
    'property-financing': 'property-financing',
    'property-media': 'property-financing',
    'property-reports': 'property-financing',
    gl: 'accounting',
    reports: 'reports',
    administrators: 'administrators',
    'administrator-create': 'administrators',
    'roles-permissions': 'roles-permissions',
    'module-management': 'module-management',
    communication: 'communication-management',
    'thrift-dashboard': 'thrift-management',
    'thrift-packages': 'thrift-packages',
    'thrift-individual': 'thrift-individual',
    'thrift-groups': 'thrift-groups',
    'thrift-members': 'thrift-members',
    'thrift-enrolment': 'thrift-enrolment',
    'thrift-schedule': 'thrift-schedule',
    'thrift-contributions': 'thrift-contributions',
    'thrift-outstanding': 'thrift-outstanding',
    'thrift-payouts': 'thrift-payouts',
    'thrift-completed': 'thrift-completed',
    'thrift-reports': 'thrift-reports',
    'thrift-settings': 'thrift-settings',
  };
  const navClass = (section: AdminSection) => `${
    adminSection === section
      ? 'w-full flex items-center justify-between px-2.5 py-2 rounded bg-[var(--color-admin-sidebar-active-bg)] text-[var(--color-admin-sidebar-active-text)] font-label text-label-sm text-left transition-colors'
      : 'w-full flex items-center justify-between px-2.5 py-1.5 rounded text-[var(--color-admin-sidebar-muted)] hover:bg-[var(--color-admin-sidebar-hover)] hover:text-[var(--color-admin-sidebar-text)] font-body text-label-sm text-left transition-colors'
  }${navModuleKeys[section] && !moduleVisible(navModuleKeys[section]!) ? ' hidden' : ''}`;

  const sectionLabelMap: Record<AdminSection, string> = {
    dashboard: 'Institutional Dashboard',
    customers: 'All Customers',
    kyc: 'KYC Management',
    'kyc-settings': 'KYC Configuration',
    'kyc-reports': 'KYC Reports',
    'customer-create': 'Create Customer',
    'customer-incomplete': 'Incomplete Onboarding',
    transactions: 'Transactions Ledger',
    teller: 'Teller Operations',
    'savings-thrift': 'Savings',
    'thrift-dashboard': 'Thrift Dashboard',
    'thrift-packages': 'Thrift Packages',
    'thrift-individual': 'Individual Thrift',
    'thrift-groups': 'Rotation Groups',
    'thrift-members': 'Thrift Members',
    'thrift-enrolment': 'Enrol Thrift Member',
    'thrift-schedule': 'Rotation Schedule',
    'thrift-contributions': 'Contributions',
    'thrift-outstanding': 'Outstanding Contributions',
    'thrift-payouts': 'Payout Management',
    'thrift-completed': 'Completed Plans',
    'thrift-reports': 'Thrift Reports',
    'thrift-settings': 'Thrift Settings',
    loans: 'Loan Management',
    'loan-products': 'Loan Products',
    'loan-product-create': 'Create Loan Product',
    'loan-product-detail': 'Loan Product Details',
    'loan-product-edit': 'Edit Loan Product',
    'loan-applications': 'Loan Applications',
    'loan-application-detail': 'Application Details',
    'loan-approvals': 'Loan Approval Queue',
    'credit-assessment': 'Credit Assessment',
    'credit-assessment-settings': 'Credit Assessment Configuration',
    'credit-assessment-categories': 'Customer Categories',
    'credit-assessment-templates': 'Assessment Templates',
    'credit-assessment-scoring': 'Credit Scoring Rules',
    'credit-assessment-risk': 'Risk Classification',
    'credit-assessment-eligibility': 'Eligibility Criteria',
    'credit-assessment-advisory': 'Risk Advisory & Precautions',
    'credit-assessment-verification': 'Verification Requirements',
    'credit-assessment-policies': 'Policy Version History',
    'offer-letters': 'Offer Letters',
    'offer-letter-templates': 'Offer Letter Templates',
    'offer-letter-template-create': 'Create Offer Letter Template',
    'offer-letter-template-edit': 'Edit Offer Letter Template',
    'loan-disbursements': 'Loan Disbursement',
    'active-loans': 'Active Loans',
    repayments: 'Repayments',
    'repayment-bulk': 'Bulk Repayments',
    'repayment-agents': 'Collection Agents',
    'repayment-agent-remittances': 'Agent Remittances',
    'repayment-employer-remittances': 'Employer Remittances',
    'repayment-reconciliation': 'Financial Reconciliation',
    'repayment-reports': 'Collection Reports',
    'repayment-settings': 'Repayment Settings',
    'repayment-detail': 'Repayment Details',
    'collection-dashboard': 'Collection Dashboard',
    'collection-assigned-customers': 'Assigned Customers',
    'collection-daily': 'Daily Collections',
    'collection-record': 'Record Collection',
    'collection-history': 'Collection History',
    'collection-receipts': 'Payment Receipts',
    'collection-my-remittances': 'My Remittances',
    'collection-performance': 'Collection Performance',
    'loan-recovery': 'Loan Recovery',
    'settled-loans': 'Settled Loans',
    property: 'Property Financing',
    'property-dashboard': 'Property Dashboard',
    'property-listings': 'Property Listings',
    'property-applications': 'Property Applications',
    'property-purchases': 'Property Purchases & Handover',
    'property-payments': 'Property Payments',
    'property-financing': 'Property Financing Rules',
    'property-media': 'Property Media',
    'property-reports': 'Property Reports',
    gl: 'General Ledger',
    reports: 'Reports & Audit',
    'accounting-settings': 'Accounting Setup',
    staff: 'Staff & Roles',
    administrators: 'List of Admins',
    'administrator-create': 'Create Admin',
    'roles-permissions': 'Roles & Permissions',
    'module-management': 'Module Management',
    'email-providers': 'Email Providers',
    communication: 'Communication Management',
    settings: 'System Settings',
    appearance: 'Appearance & Theme',
  };

  const renderSidebarNav = () => (
    <nav aria-label="Admin Navigation" className="flex flex-col gap-gutter-md">
      <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80">
          OVERVIEW
        </span>
        <button
          type="button"
          onClick={() => {
            setAdminSection('dashboard');
            setMobileMenuOpen(false);
          }}
          className={navClass('dashboard')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              analytics
            </span>
            <span>Dashboard</span>
          </span>
        </button>
      </div>

      {(moduleVisible('customers') || moduleVisible('kyc')) && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80">
          CUSTOMER MANAGEMENT
        </span>
        <button
          type="button"
          onClick={() => {
            setAdminSection('customers');
            setMobileMenuOpen(false);
          }}
          className={navClass('customers')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              group
            </span>
            <span>All Customers</span>
          </span>
        </button>
        {can('customers.create') && <button type="button" onClick={() => { setAdminSection('customer-create'); setMobileMenuOpen(false); }} className={navClass('customer-create')}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">person_add</span><span>Create Customer</span></span></button>}
        {can('customers.view') && <button type="button" onClick={() => { setAdminSection('customer-incomplete'); setMobileMenuOpen(false); }} className={navClass('customer-incomplete')}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">pending_actions</span><span>Incomplete Onboarding</span></span></button>}
        <button
          type="button"
          onClick={() => {
            setAdminSection('kyc');
            setMobileMenuOpen(false);
          }}
          className={navClass('kyc')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              badge
            </span>
            <span>KYC Management</span>
          </span>
          {pendingKycCount !== null && pendingKycCount !== undefined && pendingKycCount > 0 && (
            <span className="min-w-6 px-1 py-0.5 rounded-sm bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95 font-label text-[10px] leading-3 font-semibold text-center tabular-nums">
              {pendingKycCount.toLocaleString('en-NG')}
            </span>
          )}
        </button>
      </div>}

      {(moduleVisible('transactions') || moduleVisible('teller-operations')) && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80">
          FINANCIAL OPERATIONS
        </span>
        <button
          type="button"
          onClick={() => {
            setAdminSection('transactions');
            setMobileMenuOpen(false);
          }}
          className={navClass('transactions')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              swap_horiz
            </span>
            <span>Transactions</span>
          </span>
        </button>
        <button
          type="button"
          onClick={() => {
            setAdminSection('teller');
            setMobileMenuOpen(false);
          }}
          className={navClass('teller')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              point_of_sale
            </span>
            <span>Teller Operations</span>
          </span>
        </button>
      </div>}

      {moduleVisible('savings-thrift') && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80">
          FINANCIAL PRODUCTS
        </span>
        <button
          type="button"
          onClick={() => {
            setAdminSection('savings-thrift');
            setMobileMenuOpen(false);
          }}
          className={navClass('savings-thrift')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              savings
            </span>
            <span>Savings</span>
          </span>
        </button>
      </div>}

      {visiblePropertyNavigation.length > 0 && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80" role="heading" aria-level={2}>
          PROPERTY FINANCING
        </span>
        {visiblePropertyNavigation.map(([section, label, icon]) => (
          <button key={section} type="button" onClick={() => { setAdminSection(section); setMobileMenuOpen(false); }} className={navClass(section)}>
            <span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">{icon}</span><span>{label}</span></span>
          </button>
        ))}
      </div>}

      {visibleThriftNavigation.length > 0 && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80" role="heading" aria-level={2}>
          THRIFT MANAGEMENT
        </span>
        {visibleThriftNavigation.map(([section, label, icon]) => (
          <button key={section} type="button" onClick={() => { setAdminSection(section); setMobileMenuOpen(false); }} className={navClass(section)}>
            <span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">{icon}</span><span>{label}</span></span>
          </button>
        ))}
      </div>}

      {visibleLoanNavigation.length > 0 && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80" role="heading" aria-level={2}>
          LOAN MANAGEMENT
        </span>
        {visibleLoanNavigation.map(([section, label, icon]) => (
          <button
            key={section}
            type="button"
            onClick={() => { setAdminSection(section); setMobileMenuOpen(false); }}
            className={navClass(section)}
          >
            <span className="flex items-center gap-2.5">
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">{icon}</span>
              <span>{label}</span>
            </span>
            {section === 'loan-applications' && pendingLoanCount !== undefined && pendingLoanCount > 0 && <span className="px-1.5 py-0.5 rounded-sm bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95 font-label text-label-sm tabular-nums">{pendingLoanCount}</span>}
          </button>
        ))}
        {can('credit_assessment.manage') && <button type="button" onClick={() => { setAdminSection('credit-assessment-settings'); setMobileMenuOpen(false); }} className={navClass('credit-assessment-settings')}>
          <span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">settings</span><span>Assessment Configuration</span></span>
        </button>}
      </div>}
      {visibleCollectionNavigation.length > 0 && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80" role="heading" aria-level={2}>COLLECTION MANAGEMENT</span>
        <button type="button" onClick={() => { setAdminSection('collection-dashboard'); setMobileMenuOpen(false); }} className={navClass('collection-dashboard')}>
          <span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">dashboard</span><span>Collection Dashboard</span></span>
        </button>
        {visibleCollectionNavigation.map(([section, label, icon]) => <button key={section} type="button" onClick={() => { setAdminSection(section); setMobileMenuOpen(false); }} className={navClass(section)}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">{icon}</span><span>{label}</span></span></button>)}
      </div>}
      {visibleApprovalNavigation && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80" role="heading" aria-level={2}>
          APPROVAL WORKFLOW
        </span>
        <button type="button" onClick={() => { setAdminSection('loan-approvals'); setMobileMenuOpen(false); }} className={navClass('loan-approvals')}>
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">task_alt</span>
            <span>Loan Approvals</span>
          </span>
        </button>
      </div>}

      {(moduleVisible('accounting') || moduleVisible('reports') || can('accounting.audit.view')) && <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80">
          ACCOUNTING &amp; REPORTS
        </span>
        <button
          type="button"
          onClick={() => {
            setAdminSection('gl');
            setMobileMenuOpen(false);
          }}
          className={navClass('gl')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              account_balance
            </span>
            <span>General Ledger</span>
          </span>
        </button>
        <button
          type="button"
          onClick={() => {
            setAdminSection('reports');
            setMobileMenuOpen(false);
          }}
          className={navClass('reports')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              summarize
            </span>
          <span>Reports &amp; Audit</span>
          </span>
        </button>
        {can('accounting.audit.view') && <button
          type="button"
          onClick={() => {
            setAdminSection('accounting-settings');
            setMobileMenuOpen(false);
          }}
          className={navClass('accounting-settings')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">settings</span>
            <span>Accounting Setup</span>
          </span>
        </button>}
      </div>}

      <div className="flex flex-col gap-1">
        <span className="px-2.5 font-label text-label-sm text-[var(--color-admin-sidebar-muted)] opacity-80">
          ADMINISTRATION
        </span>
        {can('staff.view') && <button type="button" onClick={() => { setAdminSection('administrators'); setMobileMenuOpen(false); }} className={navClass('administrators')}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">group</span><span>List of Admins</span></span></button>}
        {can('staff.create') && <button type="button" onClick={() => { setAdminSection('administrator-create'); setMobileMenuOpen(false); }} className={navClass('administrator-create')}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">person_add</span><span>Create Admin</span></span></button>}
        {can('roles.manage') && <button type="button" onClick={() => { setAdminSection('roles-permissions'); setMobileMenuOpen(false); }} className={navClass('roles-permissions')}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">admin_panel_settings</span><span>Roles &amp; Permissions</span></span></button>}
        {isSuperAdmin(staffUser) && <button type="button" onClick={() => { setAdminSection('module-management'); setMobileMenuOpen(false); }} className={navClass('module-management')}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">toggle_on</span><span>Module Management</span></span></button>}
        {can('email.providers.manage') && <button type="button" onClick={() => { setAdminSection('email-providers'); setMobileMenuOpen(false); }} className={navClass('email-providers')}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">mark_email_read</span><span>Email Providers</span></span></button>}
        {can('communication.dashboard.view') && moduleVisible('communication-management') && <button type="button" onClick={() => { setAdminSection('communication'); setMobileMenuOpen(false); }} className={navClass('communication')}><span className="flex items-center gap-2.5"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">forum</span><span>Communication</span></span></button>}
        <button
          type="button"
          onClick={() => {
            setAdminSection('staff');
            setMobileMenuOpen(false);
          }}
          className={navClass('staff')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              admin_panel_settings
            </span>
            <span>Staff &amp; Roles</span>
          </span>
        </button>
        <button
          type="button"
          onClick={() => {
            setAdminSection('settings');
            setMobileMenuOpen(false);
          }}
          className={navClass('settings')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              settings
            </span>
            <span>System Settings</span>
          </span>
        </button>
        <button
          type="button"
          onClick={() => {
            setAdminSection('appearance');
            setMobileMenuOpen(false);
          }}
          className={navClass('appearance')}
        >
          <span className="flex items-center gap-2.5">
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              palette
            </span>
            <span>Appearance &amp; Theme</span>
          </span>
        </button>
      </div>
    </nav>
  );

  return (
    <div className="dashboard-shell flex bg-light-background dark:bg-dark-background text-light-on-background dark:text-dark-on-background">
      {/* Enterprise Admin Sidebar */}
      <aside className="dashboard-sidebar admin-sidebar-compact hidden lg:flex w-[230px] fs-admin-sidebar border-r flex-col">
        <div className="sidebar-header shrink-0 p-gutter-md">
          <button
            type="button"
            onClick={() => navigate('home')}
            className="flex items-center justify-between px-2 py-1 text-left"
          >
            <div className="flex items-center gap-gutter-sm">
              <BrandLogo compact darkSurface symbolOnly imageClassName="h-7 w-7" />
              <div>
                <span className="font-headline text-title-md text-[var(--color-admin-sidebar-text)] block leading-none">
                  {activeThemeConfig.branding.brandName} Admin
                </span>
                <span className="font-label text-label-sm text-premium-gold">
                  Enterprise Portal
                </span>
              </div>
            </div>
          </button>

        </div>

        <div className="sidebar-navigation admin-sidebar-scroll px-gutter-md pb-gutter-md">
          {renderSidebarNav()}
        </div>

        <div className="sidebar-footer shrink-0 p-gutter-md border-t border-[var(--color-admin-sidebar-border)] flex flex-col gap-1">
          <button
            type="button"
            onClick={() => navigate('dashboard')}
            className="w-full flex items-center gap-2.5 px-2.5 py-2 rounded text-[var(--color-admin-sidebar-muted)] hover:bg-[var(--color-admin-sidebar-hover)] hover:text-[var(--color-admin-sidebar-text)] font-label text-label-sm"
          >
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              person
            </span>
            <span>Customer Portal</span>
          </button>
          <button
            type="button"
            onClick={() => navigate('welcome')}
            className="w-full flex items-center gap-2.5 px-2.5 py-2 rounded text-[var(--color-admin-sidebar-muted)] hover:bg-[var(--color-admin-sidebar-hover)] hover:text-[var(--color-admin-sidebar-text)] font-label text-label-sm"
          >
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              logout
            </span>
            <span>Logout</span>
          </button>
        </div>
      </aside>

      {/* Mobile Sidebar Drawer */}
      {mobileMenuOpen && (
        <div className="admin-sidebar-scroll fixed inset-0 z-50 fs-admin-sidebar p-gutter-lg overflow-y-auto lg:hidden flex flex-col justify-between gap-gutter-lg overscroll-contain">
          <div className="flex flex-col gap-gutter-md">
            <div className="flex items-center justify-between pb-gutter-sm border-b border-[var(--color-admin-sidebar-border)]">
              <span className="font-headline text-title-lg">
                {activeThemeConfig.branding.brandName} Admin
              </span>
              <button
                type="button"
                onClick={() => setMobileMenuOpen(false)}
                aria-label="Close menu"
                className="w-9 h-9 rounded border border-[var(--color-admin-sidebar-border)] flex items-center justify-center"
              >
                <span className="material-symbols-outlined text-[20px]">close</span>
              </button>
            </div>
            {renderSidebarNav()}
          </div>
          <button
            type="button"
            onClick={() => navigate('welcome')}
            className="py-2.5 rounded border border-[var(--color-admin-sidebar-border)] font-label text-label-lg"
          >
            Logout
          </button>
        </div>
      )}

      {/* Main Enterprise Content */}
      <div className="dashboard-workspace flex-1 flex flex-col min-w-0">
        {previewThemeOverride && (
          <div className="shrink-0 bg-[var(--color-info)]/15 border-b border-[var(--color-info)]/30 px-gutter-md lg:px-gutter-lg py-2 flex flex-wrap items-center justify-between gap-2 text-xs">
            <span className="flex items-center gap-1.5 font-label text-light-on-surface dark:text-dark-on-surface">
              <span className="material-symbols-outlined text-[16px] text-[var(--color-info)]">
                visibility
              </span>
              Temporary Preview Active: <strong>{previewThemeOverride.name}</strong> — publish in
              Appearance &amp; Theme to persist globally.
            </span>
            <button
              type="button"
              onClick={stopThemePreview}
              className="px-2.5 py-1 rounded fs-btn-secondary border font-label text-label-sm"
            >
              Exit Preview
            </button>
          </div>
        )}

        {/* Sticky Top Bar */}
        <header className="dashboard-header relative z-30 fs-header border-b px-gutter-md lg:px-gutter-lg py-3 flex flex-wrap items-center justify-between gap-gutter-md">
          <div className="flex items-center gap-gutter-sm">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open admin menu"
              className="lg:hidden w-9 h-9 rounded border border-light-outline dark:border-dark-outline flex items-center justify-center"
            >
              <span className="material-symbols-outlined text-[20px]">menu</span>
            </button>
            <nav
              aria-label="Breadcrumb"
              className="flex items-center gap-1.5 text-light-on-surface-variant dark:text-dark-on-surface-variant font-label text-label-sm"
            >
              {(adminSection === 'loans' || adminSection.startsWith('loan-')) && <span className="material-symbols-outlined text-[18px] text-slate-700" aria-hidden="true">home</span>}
              <button
                type="button"
                onClick={() => setAdminSection('dashboard')}
                className="hover:underline"
              >
                Overview
              </button>
              <span className="material-symbols-outlined text-[16px]" aria-hidden="true">chevron_right</span>
              <span className="text-light-on-surface dark:text-dark-on-surface font-semibold">{sectionLabelMap[adminSection]}</span>
            </nav>
          </div>

          <div className="flex items-center gap-gutter-sm">
            <div className="relative hidden md:flex items-center">
              <span
                className="material-symbols-outlined text-[18px] text-light-on-surface-variant dark:text-dark-on-surface-variant absolute left-3 pointer-events-none"
                aria-hidden="true"
              >
                search
              </span>
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder={adminSection === 'loans' ? 'Search customer, NIN, reference...' : 'Search customer, NIN, ref...'}
                className={`${adminSection === 'loans' ? 'w-[304px]' : 'w-56'} rounded border fs-input font-body text-body-md pl-9 pr-3 py-1.5`}
              />
            </div>

            <select
              aria-label="Select branch"
              value={branchFilter}
              onChange={(e) => setBranchFilter(e.target.value)}
              className="rounded border fs-input font-label text-label-sm px-3 py-2"
            >
              <option value="All Branches (6)">All Branches (6)</option>
              <option value="Lagos HQ — Victoria Island">Lagos HQ — Victoria Island</option>
              <option value="Abuja Central Branch">Abuja Central Branch</option>
            </select>

            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Switch theme"
              className="w-9 h-9 rounded border border-light-outline dark:border-dark-outline fs-btn-secondary flex items-center justify-center"
            >
              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                {theme === 'dark' ? 'light_mode' : 'dark_mode'}
              </span>
            </button>

            <div className="flex items-center gap-2 pl-2 border-l border-light-outline dark:border-dark-outline">
              <div className="w-8 h-8 rounded-full bg-[var(--color-primary)] text-[var(--color-primary-foreground)] flex items-center justify-center font-label text-label-sm font-bold">
                {staffInitials}
              </div>
              <span className="hidden xl:inline font-label text-label-sm text-light-on-surface dark:text-dark-on-surface">
                <span className="block">{staffName}</span>
                <span className="block text-[11px] text-light-on-surface-variant dark:text-dark-on-surface-variant">{staffRole}</span>
              </span>
            </div>
          </div>
        </header>

        <main className="dashboard-content">
          {adminCustomerId ? (
            <div className="p-gutter-md lg:p-gutter-lg max-w-7xl w-full mx-auto">
              <AdminCustomerDetailsPage
                customerId={adminCustomerId}
                editMode={adminCustomerEdit}
                onBack={() => navigate('admin', { adminSection: 'customers', adminCustomerId: null })}
                onEdit={() => navigate('admin', { adminSection: 'customers', adminCustomerId, adminCustomerEdit: true })}
              />
            </div>
          ) : (
          <div className={`p-gutter-md lg:p-gutter-lg flex flex-col gap-gutter-lg w-full mx-auto ${adminSection === 'loans' ? 'max-w-none' : 'max-w-7xl'}`}>
          {adminSection === 'customer-create' && <AdminCustomerAssistancePage mode="create" />}
          {adminSection === 'customer-incomplete' && <AdminCustomerAssistancePage mode="incomplete" />}
          {adminSection === 'dashboard' && (
            <>
              {/* Welcome & Report Controls */}
              <section className="flex flex-wrap items-center justify-between gap-gutter-md">
                <div>
                  <h1 className="font-headline text-headline-lg text-light-on-surface dark:text-dark-on-surface">
                    Welcome back, Administrator.
                  </h1>
                  <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    Real-time institutional deposits, lending portfolio, and compliance queue.
                  </p>
                </div>
                <div className="flex items-center gap-gutter-sm">
                  <select
                    aria-label="Date range"
                    value={dateRange}
                    onChange={(e) => setDateRange(e.target.value)}
                    className="rounded border fs-input font-label text-label-sm px-3 py-2"
                  >
                    <option value="Last 30 Days">Last 30 Days</option>
                    <option value="This Quarter (Q4 2026)">This Quarter (Q4 2026)</option>
                    <option value="Year to Date">Year to Date</option>
                  </select>
                  <button
                    type="button"
                    onClick={handleDownloadReport}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded fs-btn-primary font-label text-label-lg shrink-0 whitespace-nowrap"
                  >
                    <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                      download
                    </span>
                    <span>Download Report</span>
                  </button>
                </div>
              </section>

              {/* 8 Primary KPI Cards */}
              <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-gutter-md items-stretch">
                <article className="fs-card border p-gutter-md flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Total Customers
                    </span>
                    <span className="material-symbols-outlined text-[18px] text-[var(--color-primary)]">
                      groups
                    </span>
                  </div>
                      <p className="font-headline text-headline-md tabular-nums">{serverDashboard?.customers?.toLocaleString() ?? '—'}</p>
                  <span className="font-label text-label-sm text-[var(--color-success)]">
                    {serverDashboard ? `${serverDashboard.new_customers.toLocaleString()} new in the last 30 days` : 'Loading database total'}
                  </span>
                </article>

                <article className="fs-card border p-gutter-md flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Active Customers
                    </span>
                    <span className="material-symbols-outlined text-[18px] text-[var(--color-primary)]">
                      how_to_reg
                    </span>
                  </div>
                  <p className="font-headline text-headline-md tabular-nums">{serverDashboard?.active_customers?.toLocaleString() ?? '—'}</p>
                  <span className="font-label text-label-sm text-[var(--color-success)]">
                    {serverDashboard ? `${serverDashboard.inactive_customers.toLocaleString()} inactive or suspended` : 'Loading database total'}
                  </span>
                </article>

                <article className="fs-card border p-gutter-md flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Total Customer Deposits
                    </span>
                    <span className="material-symbols-outlined text-[18px] text-[var(--color-primary)]">
                      account_balance_wallet
                    </span>
                  </div>
                  <p className="font-headline text-headline-md tabular-nums">Not available</p>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    Wallet ledger is not implemented yet
                  </span>
                </article>

                {dashboardModules.savings && (
                <article className="fs-card border p-gutter-md flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Total Savings
                    </span>
                    <span className="material-symbols-outlined text-[18px] text-[var(--color-primary)]">
                      savings
                    </span>
                  </div>
                  <p className="font-headline text-headline-md tabular-nums">Not available</p>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    Savings module is not implemented yet
                  </span>
                </article>
                )}

                {dashboardModules.activeLoans && (
                <article className="fs-card border p-gutter-md flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Active Loan Portfolio
                    </span>
                    <span className="material-symbols-outlined text-[18px] text-[var(--color-primary)]">
                      credit_score
                    </span>
                  </div>
                  <p className="font-headline text-headline-md tabular-nums">{dashboardMoney(serverDashboard?.total_disbursements)}</p>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {serverDashboard ? `${serverDashboard.active_loans.toLocaleString()} active loans` : 'Loading database total'}
                  </span>
                </article>
                )}

                {dashboardModules.repayments && (
                <article className="fs-card border p-gutter-md flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Outstanding Loans
                    </span>
                    <span className="material-symbols-outlined text-[18px] text-[var(--color-warning)]">
                      pending_actions
                    </span>
                  </div>
                  <p className="font-headline text-headline-md tabular-nums">{dashboardMoney(serverDashboard?.principal_outstanding)}</p>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {serverDashboard ? `${serverDashboard.overdue_loans.toLocaleString()} overdue loans` : 'Loading database total'}
                  </span>
                </article>
                )}

                {dashboardModules.kyc && (
                <article className="fs-card border p-gutter-md flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Pending KYC
                    </span>
                    <span className="material-symbols-outlined text-[18px] text-[var(--color-warning)]">
                      badge
                    </span>
                  </div>
                  <p className="font-headline text-headline-md tabular-nums">{pendingKycCount ?? '—'}</p>
                  <button
                    type="button"
                    onClick={() => setAdminSection('kyc')}
                    className="inline-flex items-center gap-1 self-start px-2 py-0.5 rounded-sm bg-gold-95 dark:bg-gold-30 text-gold-30 dark:text-gold-95 font-label text-label-sm hover:opacity-90"
                  >
                    <span className="material-symbols-outlined text-[13px]" aria-hidden="true">
                      schedule
                    </span>
                    Requires review
                  </button>
                </article>
                )}

                {dashboardModules.loanApplications && (
                <article className="fs-card border p-gutter-md flex flex-col justify-between gap-2">
                  <div className="flex items-center justify-between">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Pending Loan Apps
                    </span>
                    <span className="material-symbols-outlined text-[18px] text-[var(--color-info)]">
                      fact_check
                    </span>
                  </div>
                  <p className="font-headline text-headline-md tabular-nums">{pendingLoanCount ?? '—'}</p>
                  <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    {serverDashboard ? `${serverDashboard.pending_approvals.toLocaleString()} awaiting approval` : 'Loading database total'}
                  </span>
                </article>
                )}
              </section>

              {/* Time-series and portfolio views remain intentionally unavailable until their source ledgers exist. */}
              {showPortfolioViews && <section className="grid grid-cols-1 lg:grid-cols-2 gap-gutter-lg">
                {dashboardModules.transactions && <div className="fs-card border p-gutter-lg">
                  <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                    Financial Performance
                  </h2>
                  <p className="mt-2 font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    Time-series reporting will appear after transaction, deposit, withdrawal, disbursement and repayment events are available in the reporting ledger.
                  </p>
                </div>}
                {(dashboardModules.savings || dashboardModules.thrift) && <div className="fs-card border p-gutter-lg">
                  <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                    Portfolio Mix
                  </h2>
                  <p className="mt-2 font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    Portfolio distribution is not shown because savings, thrift and wallet balances are not stored in the current database schema.
                  </p>
                </div>}
              </section>}

              {/* Bottom Row: Approval Queue + Recent Institutional Transactions */}
              <section className="grid grid-cols-1 lg:grid-cols-12 gap-gutter-lg">
                {/* Approval Queue */}
                {showApprovalQueue && <div className={`${dashboardModules.transactions ? 'lg:col-span-5' : 'lg:col-span-12'} fs-card border p-gutter-lg flex flex-col gap-gutter-md`}>
                  <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                    Approval Queue
                  </h2>
                  <div className="divide-y divide-light-outline dark:divide-dark-outline">
                    {dashboardModules.kyc && (
                    <div className="py-3 flex items-center justify-between gap-2">
                      <div>
                        <p className="font-body text-body-md font-medium text-light-on-surface dark:text-dark-on-surface">
                          Pending KYC Reviews ({pendingKycCount})
                        </p>
                        <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                          NIN &amp; passport verification
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => setAdminSection('kyc')}
                        className="px-3 py-1.5 rounded border fs-btn-secondary font-label text-label-sm text-[var(--color-primary)]"
                      >
                        View Details
                      </button>
                    </div>
                    )}
                    {dashboardModules.loanApprovals && (
                    <div className="py-3 flex items-center justify-between gap-2">
                      <div>
                        <p className="font-body text-body-md font-medium text-light-on-surface dark:text-dark-on-surface">
                          Pending Loan Approvals ({pendingLoanCount})
                        </p>
                        <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                          Maker-checker credit sign-off
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => setAdminSection('loans')}
                        className="px-3 py-1.5 rounded border fs-btn-secondary font-label text-label-sm text-[var(--color-primary)]"
                      >
                        View Details
                      </button>
                    </div>
                    )}
                    {dashboardModules.transactions && (
                    <div className="py-3 flex items-center justify-between gap-2">
                      <div>
                        <p className="font-body text-body-md font-medium text-light-on-surface dark:text-dark-on-surface">
                          Pending Withdrawal Requests ({pendingWithdrawalCount})
                        </p>
                        <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                          High-value payouts (&gt;₦500k)
                        </p>
                      </div>
                      <button
                        type="button"
                        onClick={() => setAdminSection('transactions')}
                        className="px-3 py-1.5 rounded border fs-btn-secondary font-label text-label-sm text-[var(--color-primary)]"
                      >
                        View Details
                      </button>
                    </div>
                    )}
                  </div>
                </div>}

                {/* Recent Institutional Transactions */}
                {dashboardModules.transactions && <div className={`${showApprovalQueue ? 'lg:col-span-7' : 'lg:col-span-12'} fs-card border p-gutter-lg flex flex-col gap-gutter-md`}>
                  <div className="flex items-center justify-between">
                    <h2 className="font-headline text-title-lg text-light-on-surface dark:text-dark-on-surface">
                      Recent Institutional Transactions
                    </h2>
                    <button
                      type="button"
                      onClick={() => setAdminSection('transactions')}
                      className="font-label text-label-sm text-[var(--color-link)] hover:underline"
                    >
                      Open Ledger
                    </button>
                  </div>
                  <div className="w-full overflow-x-auto rounded border border-light-outline dark:border-dark-outline">
                    <table className="w-full text-left border-collapse">
                      <thead className="fs-table-header border-b">
                        <tr>
                          <th className="px-3 py-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                            Reference
                          </th>
                          <th className="px-3 py-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                            Customer
                          </th>
                          <th className="px-3 py-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant text-right">
                            Amount
                          </th>
                          <th className="px-3 py-2.5 font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                            Status
                          </th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-light-outline dark:divide-dark-outline">
                        {filteredTransactions.length === 0 ? (
                          <tr>
                            <td colSpan={4} className="px-3 py-8 text-center font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                              No confirmed disbursement or repayment transactions are recorded yet.
                            </td>
                          </tr>
                        ) : (
                          filteredTransactions.slice(0, 5).map((t) => (
                            <tr key={t.id} className="fs-table-row">
                              <td className="px-3 py-3 font-mono text-mono-sm tabular-nums">
                                {t.reference}
                              </td>
                              <td className="px-3 py-3 font-body text-body-md">{t.counterparty}</td>
                              <td
                                className={`px-3 py-3 font-body text-body-md font-semibold text-right tabular-nums ${
                                  t.amount > 0 ? 'text-[var(--color-success)]' : ''
                                }`}
                              >
                                {t.amount > 0
                                  ? `+${formatNaira(t.amount)}`
                                  : `−${formatNaira(t.amount)}`}
                              </td>
                              <td className="px-3 py-3">
                                <span
                                  className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-sm font-label text-label-sm ${
                                    t.status === 'Successful'
                                      ? 'bg-emerald-500/15 text-[var(--color-success)]'
                                      : t.status === 'Pending'
                                      ? 'bg-amber-500/15 text-[var(--color-warning)]'
                                      : 'bg-red-500/15 text-[var(--color-danger)]'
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
                          ))
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>}
              </section>
            </>
          )}

          {/* Sub-Views inside Admin */}
          {adminSection === 'customers' && (
            <section className="flex flex-col gap-gutter-md">
              <div className="flex items-center justify-between">
                <h1 className="font-headline text-headline-md">All Customers Directory</h1>
                <div className="flex items-center gap-4">
                  <label className="sr-only" htmlFor="customer-onboarding-filter">Filter onboarding status</label>
                  <select id="customer-onboarding-filter" value={customerOnboardingFilter} onChange={(event) => setCustomerOnboardingFilter(event.target.value)} className="rounded border fs-input px-3 py-2 text-sm">
                    <option value="all">All onboarding statuses</option>
                    <option value="incomplete">Onboarding incomplete</option>
                    <option value="ready_to_submit">Ready to submit</option>
                    <option value="submitted">Onboarding submitted</option>
                    <option value="completed">Completed onboarding</option>
                  </select>
                  <button
                    type="button"
                    onClick={() => void refreshCustomers(true)}
                    disabled={customersLoading}
                    className="inline-flex items-center gap-1.5 rounded border px-3 py-2 font-label text-label-sm text-[var(--color-link)] disabled:opacity-60"
                  >
                    <span className="material-symbols-outlined text-[16px]" aria-hidden="true">refresh</span>
                    {customersLoading ? 'Refreshing…' : 'Refresh'}
                  </button>
                  <button
                    type="button"
                    onClick={() => setAdminSection('dashboard')}
                    className="font-label text-label-sm text-[var(--color-link)] hover:underline"
                  >
                    Back to Overview
                  </button>
                </div>
              </div>
              <div className="fs-card border overflow-x-auto">
                <table className="w-full text-left border-collapse">
                  <thead className="fs-table-header border-b">
                    <tr>
                      <th className="px-4 py-3 font-label text-label-sm">Customer</th>
                      <th className="px-4 py-3 font-label text-label-sm">Account No.</th>
                      <th className="px-4 py-3 font-label text-label-sm">Branch</th>
                      <th className="px-4 py-3 font-label text-label-sm text-right">Balance</th>
                      <th className="px-4 py-3 font-label text-label-sm">Status</th>
                      <th className="px-4 py-3 font-label text-label-sm text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-light-outline dark:divide-dark-outline">
                    {customersLoading ? (
                      <tr>
                        <td colSpan={6} className="px-4 py-10 text-center font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                          Loading customers from the database…
                        </td>
                      </tr>
                    ) : visibleCustomers.length === 0 ? (
                      <tr>
                        <td colSpan={6} className="px-4 py-10 text-center font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                          {searchQuery.trim() ? 'No customers match your search.' : 'No customers have been registered yet.'}
                        </td>
                      </tr>
                    ) : visibleCustomers.map((c) => (
                      <tr key={c.id} className="fs-table-row">
                        <td className="px-4 py-3">
                          <p className="font-title text-title-md">{c.name}</p>
                          <p className="font-mono text-mono-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                            {c.phone}
                          </p>
                        </td>
                        <td className="px-4 py-3 font-mono text-mono-sm tabular-nums">
                          {c.accountNumber}
                        </td>
                        <td className="px-4 py-3 font-body text-body-md">{c.branch}</td>
                        <td className="px-4 py-3 font-body text-body-md text-right tabular-nums">
                          {formatNaira(c.balance)}
                        </td>
                        <td className="px-4 py-3">
                          <div className="flex flex-col items-start gap-1">
                            <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-sm font-label text-label-sm ${c.status === 'Active' ? 'bg-emerald-500/15 text-[var(--color-success)]' : 'bg-amber-500/15 text-[var(--color-warning)]'}`}>
                              <span className="material-symbols-outlined text-[13px]" aria-hidden="true">{c.status === 'Active' ? 'check_circle' : 'schedule'}</span>
                              Account {c.status}
                            </span>
                            <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Onboarding: {c.onboarding?.onboarding_status?.replaceAll('_', ' ') ?? 'not started'} · {c.onboarding?.completion_percent ?? 0}%</span>
                            <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">KYC: {c.onboarding?.kyc_status?.replaceAll('_', ' ') ?? 'not submitted'}</span>
                          </div>
                        </td>
                        <td className="px-4 py-3 text-right">
                          <div data-customer-action-menu className="inline-flex relative">
                            <button
                              type="button"
                              aria-label={`Actions for ${c.name}`}
                              aria-haspopup="menu"
                              aria-expanded={openCustomerMenu === c.id}
                              onClick={(event) => {
                                const rect = event.currentTarget.getBoundingClientRect();
                                setOpenCustomerMenu((current) => current === c.id ? null : c.id);
                                setCustomerMenuPosition({ top: rect.bottom + 4, left: Math.max(8, rect.right - 192) });
                              }}
                              className="w-8 h-8 rounded border border-light-outline dark:border-dark-outline inline-flex items-center justify-center hover:bg-[var(--color-menu-hover)]"
                            >
                              <span className="material-symbols-outlined text-[18px]" aria-hidden="true">more_vert</span>
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <Pagination page={customerPage} pageCount={customerPageCount} total={filteredCustomers.length} pageSize={customersPerPage} onPageChange={setCustomerPage} />
            </section>
          )}

          {openCustomerMenu && customerMenuPosition && (() => {
            const customer = filteredCustomers.find((item) => item.id === openCustomerMenu);
            if (!customer) return null;
            return (
              <div
                data-customer-action-menu
                role="menu"
                className="fixed z-[65] w-48 rounded-md border fs-modal shadow-xl p-1"
                style={{ top: customerMenuPosition.top, left: customerMenuPosition.left }}
              >
                <button type="button" role="menuitem" onClick={() => { setOpenCustomerMenu(null); setCustomerMenuPosition(null); navigate('admin', { adminSection: 'customers', adminCustomerId: Number(customer.id) }); }} className="w-full flex items-center gap-2 px-3 py-2 rounded text-left font-label text-label-sm hover:bg-[var(--color-menu-hover)]"><span className="material-symbols-outlined text-[17px]">visibility</span>View Details</button>
                <button type="button" role="menuitem" onClick={() => { setOpenCustomerMenu(null); setCustomerMenuPosition(null); navigate('admin', { adminSection: 'customers', adminCustomerId: Number(customer.id), adminCustomerEdit: true }); }} className="w-full flex items-center gap-2 px-3 py-2 rounded text-left font-label text-label-sm hover:bg-[var(--color-menu-hover)]"><span className="material-symbols-outlined text-[17px]">edit</span>Edit Customer</button>
                <button type="button" role="menuitem" onClick={() => { setOpenCustomerMenu(null); setCustomerMenuPosition(null); setDeleteTarget({ id: Number(customer.id), name: customer.name, reference: customer.accountNumber }); }} className="w-full flex items-center gap-2 px-3 py-2 rounded text-left font-label text-label-sm text-[var(--color-danger)] hover:bg-red-500/10"><span className="material-symbols-outlined text-[17px]">delete</span>Delete Customer</button>
              </div>
            );
          })()}

          {['kyc', 'kyc-settings', 'kyc-reports'].includes(adminSection) && (
            <AdminKycPage customerId={adminKycCustomerId} mode={adminSection as 'kyc' | 'kyc-settings' | 'kyc-reports'} queueState={kycQueueState} onQueueStateChange={setKycQueueState} onSummaryChange={handleKycSummaryChange} globalBranch={branchFilter === 'All Branches (6)' ? undefined : branchFilter.startsWith('Lagos HQ') ? 'Lagos HQ' : branchFilter} />
          )}
          {false && adminSection === 'kyc' && (
            <section className="flex flex-col gap-gutter-md">
              <div className="flex items-center justify-between">
                <h1 className="font-headline text-headline-md">KYC Verification Queue</h1>
                <button
                  type="button"
                  onClick={() => setAdminSection('dashboard')}
                  className="font-label text-label-sm text-[var(--color-link)] hover:underline"
                >
                  Back to Overview
                </button>
              </div>
              <div className="grid grid-cols-1 gap-gutter-md">
                {visibleKycQueue.map((item) => (
                  <div
                    key={item.id}
                    className="fs-card border p-gutter-lg flex flex-wrap items-center justify-between gap-gutter-md"
                  >
                    <div>
                      <p className="font-title text-title-lg">{item.customerName}</p>
                      <p className="font-mono text-mono-sm text-light-on-surface-variant dark:text-dark-on-surface-variant tabular-nums">
                        NIN: {item.nin} • {item.phone} • {item.branch} • {item.submittedAt}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {item.status === 'Pending' ? (
                        <>
                          <button
                            type="button"
                            onClick={() => approveKyc(item.id)}
                            className="px-3.5 py-2 rounded fs-btn-primary font-label text-label-sm"
                          >
                            Approve KYC
                          </button>
                          <button
                            type="button"
                            onClick={() => rejectKyc(item.id)}
                            className="px-3.5 py-2 rounded border border-light-outline dark:border-dark-outline font-label text-label-sm text-[var(--color-danger)]"
                          >
                            Reject
                          </button>
                        </>
                      ) : (
                        <span
                          className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-sm font-label text-label-sm ${
                            item.status === 'Approved'
                              ? 'bg-emerald-500/15 text-[var(--color-success)]'
                              : 'bg-red-500/15 text-[var(--color-danger)]'
                          }`}
                        >
                          <span className="material-symbols-outlined text-[14px]" aria-hidden="true">
                            {item.status === 'Approved' ? 'check_circle' : 'cancel'}
                          </span>
                          {item.status}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
              <Pagination page={kycPage} pageCount={kycPageCount} total={kycQueue.length} pageSize={kycPageSize} onPageChange={setKycPage} />
            </section>
          )}

          {adminSection === 'loans' && <AdminLoanOverviewPage />}
          {adminSection === 'loan-products' && <AdminLoanProductsPage />}
          {adminSection === 'loan-product-create' && <AdminLoanProductFormPage />}
          {adminSection === 'loan-product-edit' && adminLoanProductId && <AdminLoanProductFormPage productId={adminLoanProductId} edit />}
          {adminSection === 'loan-product-detail' && adminLoanProductId && <AdminLoanProductDetailsPage productId={adminLoanProductId} />}
          {adminSection === 'loan-applications' && <AdminLoanApplicationsPage />}
          {adminSection === 'loan-approvals' && <AdminLoanApplicationsPage approvalsOnly />}
          {adminSection === 'loan-application-detail' && adminLoanApplicationId && <AdminLoanApplicationDetailsPage applicationId={adminLoanApplicationId} />}
          {adminSection === 'credit-assessment' && <AdminCreditAssessmentPage />}
          {adminSection.startsWith('credit-assessment-') && <AdminCreditAssessmentSettingsPage section={adminSection} />}
          {adminSection === 'offer-letters' && <AdminGeneratedOffersPage />}
          {adminSection === 'offer-letter-templates' && <AdminOfferLetterTemplatesPage />}
          {adminSection === 'offer-letter-template-create' && <AdminOfferLetterTemplateEditorPage />}
          {adminSection === 'offer-letter-template-edit' && adminOfferLetterTemplateId && <AdminOfferLetterTemplateEditorPage templateId={adminOfferLetterTemplateId} />}
          {adminSection === 'loan-disbursements' && <AdminLoanDisbursementPage />}
          {adminSection === 'active-loans' && <AdminActiveLoansPage />}
          {adminSection === 'repayments' && <AdminRepaymentsPage can={can} />}
          {adminSection === 'repayment-bulk' && <AdminBulkRepaymentsPage can={can} />}
          {adminSection === 'repayment-agents' && <AdminCollectionAgentsPage can={can} />}
          {adminSection === 'repayment-agent-remittances' && <AdminRepaymentRemittancesPage can={can} />}
          {adminSection === 'repayment-employer-remittances' && <AdminRepaymentRemittancesPage employer can={can} />}
          {adminSection === 'repayment-reconciliation' && <AdminRepaymentReconciliationPage can={can} />}
          {adminSection === 'repayment-reports' && <AdminRepaymentReportsPage can={can} />}
          {adminSection === 'repayment-settings' && <AdminRepaymentSettingsPage can={can} />}
          {adminSection === 'repayment-detail' && adminLoanId && <AdminRepaymentDetailsPage loanId={adminLoanId} can={can} />}
          {adminSection.startsWith('collection-') && <AdminCollectionWorkspacePage active={adminSection} />}
          {adminSection === 'staff' && <AdminStaffManagementPage />}
          {adminSection === 'administrators' && <AdminAdministrationPage mode="list" />}
          {adminSection === 'administrator-create' && <AdminAdministrationPage mode="create" />}
          {adminSection === 'roles-permissions' && <AdminAdministrationPage mode="roles" />}
          {adminSection === 'loan-recovery' && <AdminLoanRecoveryPage />}
          {adminSection === 'settled-loans' && <AdminSettledLoansPage />}

          {false && (
            <section className="flex flex-col gap-6 pb-8">
              <div className="flex flex-wrap items-end justify-between gap-4">
                <div className="flex items-start gap-3">
                  <span className="material-symbols-outlined mt-1 text-4xl text-emerald-700" aria-hidden="true">layers</span>
                  <div>
                    <h1 className="font-headline text-headline-lg">Loan Approval Queue</h1>
                    <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Review, approve and disburse loan applications, and manage loan products.</p>
                  </div>
                </div>
                <div className="flex flex-wrap justify-end gap-2">
                  <button type="button" onClick={() => setManageProductsModalOpen(true)} className="inline-flex items-center gap-2 rounded-lg border px-4 py-2.5 font-label text-label-md hover:bg-slate-50 dark:hover:bg-white/10">
                    <span className="material-symbols-outlined text-[18px]" aria-hidden="true">layers</span> Manage Loan Products
                  </button>
                  <button ref={createProductButtonRef} type="button" onClick={() => { setProductFormError(''); setCreateProductModalOpen(true); }} className="inline-flex items-center gap-2 rounded-lg bg-emerald-800 px-5 py-2.5 font-label text-label-md text-white shadow-sm hover:bg-emerald-900">
                    <span className="material-symbols-outlined text-[20px]" aria-hidden="true">add</span> Create Loan Product
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-5">
                {[
                  { label: 'Total Applications', value: serverDashboard?.applications ?? serverApplications.length, icon: 'description', style: 'bg-emerald-50 text-emerald-900', iconStyle: 'bg-emerald-100 text-emerald-700' },
                  { label: 'Pending Approval', value: serverDashboard?.pending_applications ?? filteredLoanApplications.filter((application) => ['submitted', 'pending_approval', 'under_review', 'resubmitted'].includes(application.status)).length, icon: 'schedule', style: 'bg-amber-50 text-amber-950', iconStyle: 'bg-amber-100 text-amber-700' },
                  { label: 'Approved', value: serverDashboard?.approved_applications ?? serverApplications.filter((application) => application.status === 'approved').length, icon: 'check_circle', style: 'bg-emerald-50 text-emerald-950', iconStyle: 'bg-emerald-100 text-emerald-700' },
                  { label: 'Rejected', value: serverDashboard?.rejected_applications ?? serverApplications.filter((application) => application.status === 'rejected').length, icon: 'cancel', style: 'bg-red-50 text-red-950', iconStyle: 'bg-red-100 text-red-700' },
                  { label: 'Active Loan Products', value: activeProductCount, icon: 'layers', style: 'bg-blue-50 text-blue-950', iconStyle: 'bg-blue-100 text-blue-700' },
                ].map((metric) => (
                  <div key={metric.label} className={`min-h-[94px] rounded-xl p-4 ${metric.style}`}>
                    <div className="flex items-center gap-3">
                      <span className={`material-symbols-outlined flex h-14 w-14 items-center justify-center rounded-full text-[30px] ${metric.iconStyle}`} aria-hidden="true">{metric.icon}</span>
                      <div><p className="font-label text-label-md">{metric.label}</p><p className="mt-1 font-headline text-3xl font-bold leading-none tabular-nums">{metric.value}</p></div>
                    </div>
                  </div>
                ))}
              </div>

              <div className="fs-card min-w-0 rounded-xl border p-5 shadow-sm">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex items-start gap-3"><span className="material-symbols-outlined text-3xl text-emerald-700" aria-hidden="true">description</span><div><h2 className="font-headline text-headline-sm">Loan Approval Queue</h2><p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Loan applications awaiting review and approval.</p></div></div>
                    <button type="button" onClick={() => { fetchAdminApplications().then(setServerApplications).catch(() => pushToast('Unable to refresh applications.', 'warning')); }} className="inline-flex items-center gap-1 rounded-lg border px-3 py-2 font-label text-label-sm"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">refresh</span> Refresh</button>
                  </div>
                  <div className="mt-5 grid grid-cols-1 gap-2 md:grid-cols-[minmax(180px,1.5fr)_minmax(130px,0.7fr)_minmax(130px,0.7fr)_auto]">
                    <label className="relative"><span className="material-symbols-outlined absolute left-3 top-2.5 text-[20px] text-slate-600" aria-hidden="true">search</span><input value={applicationQuery} onChange={(event) => { setApplicationQuery(event.target.value); setApplicationPage(1); }} placeholder="Search by customer, reference, NIN or phone..." className="w-full rounded-lg border fs-input py-2.5 pl-10 pr-3 text-sm" /></label>
                    <select value={applicationProductFilter} onChange={(event) => { setApplicationProductFilter(event.target.value); setApplicationPage(1); }} className="rounded-lg border fs-input px-3 py-2.5 text-sm"><option value="all">All Products</option>{serverProducts.map((product) => <option key={product.id} value={product.id}>{product.name}</option>)}</select>
                    <select value={applicationStatusFilter} onChange={(event) => { setApplicationStatusFilter(event.target.value); setApplicationPage(1); }} className="rounded-lg border fs-input px-3 py-2.5 text-sm"><option value="all">All Status</option><option value="pending">Pending</option><option value="approved">Approved</option><option value="rejected">Rejected</option></select>
                    <select className="rounded-lg border fs-input px-3 py-2.5 text-sm"><option>Date Range</option><option>Last 30 Days</option><option>Last 90 Days</option></select>
                  </div>
                  <div className="mt-4 overflow-x-auto">
                    <table className="w-full min-w-[860px] text-left"><thead className="bg-emerald-50 text-emerald-950"><tr>{['Application Ref.', 'Customer', 'Loan Product', 'Amount (₦)', 'Tenor', 'Applied On', 'Status', 'Action'].map((heading) => <th key={heading} className="px-3 py-3 font-label text-label-sm">{heading}</th>)}</tr></thead><tbody className="divide-y">
                      {visibleLoanApplications.map((application) => {
                        const customer = serverCustomers.find((item) => item.id === application.applicant_id);
                        const product = serverProducts.find((item) => item.id === application.product_id);
                        const customerName = customer ? `${customer.first_name} ${customer.last_name}` : `Customer #${application.applicant_id}`;
                        const customerInitials = customerName.split(' ').map((part) => part[0]).join('').slice(0, 2).toUpperCase();
                        return <tr key={application.id} className="hover:bg-slate-50"><td className="whitespace-nowrap px-3 py-4 font-label text-label-sm font-semibold text-emerald-800">{application.reference}</td><td className="px-3 py-4"><div className="flex items-center gap-2"><span className="flex h-9 w-9 items-center justify-center rounded-full bg-emerald-100 font-label text-label-sm text-emerald-800">{customerInitials}</span><div><p className="font-label text-label-md">{customerName}</p><p className="text-xs text-slate-500">{customer?.phone ?? 'Applicant record'}</p></div></div></td><td className="whitespace-nowrap px-3 py-4 text-sm">{product?.name ?? `Product #${application.product_id}`}</td><td className="whitespace-nowrap px-3 py-4 text-sm font-semibold">{formatNaira(Number(application.amount), 2)}</td><td className="whitespace-nowrap px-3 py-4 text-sm">{application.term_months} Mths</td><td className="whitespace-nowrap px-3 py-4 text-sm"><p>{new Date(application.created_at).toLocaleDateString('en-NG', { month: 'short', day: 'numeric', year: 'numeric' })}</p><p className="text-xs text-slate-500">{new Date(application.created_at).toLocaleTimeString('en-NG', { hour: '2-digit', minute: '2-digit' })}</p></td><td className="px-3 py-4"><span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-1 font-label text-label-sm ${loanStatusClass(application.status)}`}><span className="material-symbols-outlined text-[15px]" aria-hidden="true">{application.status === 'approved' ? 'check_circle' : application.status === 'rejected' ? 'cancel' : 'schedule'}</span>{loanStatusLabel(application.status)}</span></td><td className="px-3 py-4"><button type="button" onClick={() => pushToast(`Application ${application.reference} is ready for review.`)} aria-label={`Open actions for ${application.reference}`} className="rounded-lg border px-2.5 py-1.5 hover:bg-slate-50"><span className="material-symbols-outlined text-[18px]" aria-hidden="true">more_horiz</span></button></td></tr>;
                      })}
                      {visibleLoanApplications.length === 0 && <tr><td colSpan={8} className="px-4 py-12 text-center text-sm text-slate-500">No loan applications match the selected filters.</td></tr>}
                    </tbody></table>
                  </div>
                  <Pagination page={applicationPage} pageCount={loanApplicationPageCount} total={filteredLoanApplications.length} pageSize={loanApplicationsPerPage} onPageChange={setApplicationPage} />
                </div>
                <CreateLoanProductModal
                  open={createProductModalOpen}
                  product={newProduct}
                  setProduct={setNewProduct}
                  saving={savingProduct}
                  error={productFormError}
                  onSubmit={createProduct}
                  onClose={() => setCreateProductModalOpen(false)}
                  triggerRef={createProductButtonRef}
                />
                <LoanProductManagementModal
                  open={manageProductsModalOpen}
                  products={serverProducts}
                  onClose={() => setManageProductsModalOpen(false)}
                  onStatusChange={updateProductStatus}
                  updatingProductId={updatingProductId}
                />
            </section>
          )}

          {adminSection === 'transactions' && (
            <section className="flex flex-col gap-gutter-lg">
              <div className="flex items-center justify-between">
                <h1 className="font-headline text-headline-md">
                  High-Value Withdrawal Sign-Off &amp; Institutional Ledger
                </h1>
                <button
                  type="button"
                  onClick={() => setAdminSection('dashboard')}
                  className="font-label text-label-sm text-[var(--color-link)] hover:underline"
                >
                  Back to Overview
                </button>
              </div>
              <div className="grid grid-cols-1 gap-gutter-sm">
                {visibleWithdrawalQueue.map((w) => (
                  <div
                    key={w.id}
                    className="fs-card border p-gutter-md flex flex-wrap items-center justify-between gap-gutter-md"
                  >
                    <div>
                      <p className="font-title text-title-md">
                        {w.customerName} — {formatNaira(w.amount)}
                      </p>
                      <p className="font-mono text-mono-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                        {w.bank} ({w.accountNumber}) • {w.requestedAt}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {w.status === 'Pending' ? (
                        <>
                          <button
                            type="button"
                            onClick={() => approveWithdrawal(w.id)}
                            className="px-3 py-1.5 rounded fs-btn-primary font-label text-label-sm"
                          >
                            Release Payout
                          </button>
                          <button
                            type="button"
                            onClick={() => rejectWithdrawal(w.id)}
                            className="px-3 py-1.5 rounded border border-light-outline dark:border-dark-outline font-label text-label-sm text-[var(--color-danger)]"
                          >
                            Hold
                          </button>
                        </>
                      ) : (
                        <span
                          className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-sm font-label text-label-sm ${
                            w.status === 'Approved'
                              ? 'bg-emerald-500/15 text-[var(--color-success)]'
                              : 'bg-red-500/15 text-[var(--color-danger)]'
                          }`}
                        >
                          <span className="material-symbols-outlined text-[14px]" aria-hidden="true">
                            {w.status === 'Approved' ? 'check_circle' : 'cancel'}
                          </span>
                          {w.status}
                        </span>
                      )}
                    </div>
                  </div>
                ))}
              </div>
              <Pagination page={withdrawalPage} pageCount={withdrawalPageCount} total={withdrawalQueue.length} pageSize={withdrawalPageSize} onPageChange={setWithdrawalPage} />
            </section>
          )}

          {adminSection === 'teller' && (
            <section className="max-w-xl fs-card border p-gutter-lg flex flex-col gap-gutter-md">
              <h1 className="font-headline text-headline-md">Teller Cash Deposit Posting</h1>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  fundAccount(Number(tellerAmt) || 0, `Branch Teller (${tellerAcct})`);
                }}
                className="flex flex-col gap-gutter-sm"
              >
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-sm">Customer Account Number</span>
                  <input
                    type="text"
                    value={tellerAcct}
                    onChange={(e) => setTellerAcct(e.target.value)}
                    className="rounded border fs-input px-3 py-2 font-mono text-mono-md tabular-nums"
                  />
                </label>
                <label className="flex flex-col gap-1">
                  <span className="font-label text-label-sm">Cash Deposit Amount (₦)</span>
                  <input
                    type="number"
                    min={500}
                    value={tellerAmt}
                    onChange={(e) => setTellerAmt(e.target.value)}
                    className="rounded border fs-input px-3 py-2 font-mono text-mono-md tabular-nums"
                  />
                </label>
                <button
                  type="submit"
                  className="mt-2 py-2.5 rounded fs-btn-primary font-label text-label-lg"
                >
                  Post Teller Deposit
                </button>
              </form>
            </section>
          )}

          {adminSection === 'appearance' && <AdminThemeManager />}

          {adminSection === 'gl' && <AdminAccountingPage />}
          {adminSection === 'reports' && <AdminAccountingPage reportsOnly />}
          {adminSection === 'accounting-settings' && <AdminAccountingPage settingsOnly />}
          {adminSection === 'module-management' && <AdminModuleManagementPage pushToast={pushToast} refreshModuleAvailability={refreshModuleAvailability} />}
          {adminSection === 'email-providers' && <AdminEmailProvidersPage pushToast={pushToast} />}
          {adminSection === 'communication' && <AdminCommunicationPage pushToast={pushToast} />}
          {adminSection.startsWith('thrift-') && <AdminThriftPages mode={adminSection as Parameters<typeof AdminThriftPages>[0]['mode']} />}
          {(adminSection === 'property' || adminSection.startsWith('property-')) && (
            <AdminPropertyPages mode={adminSection === 'property' ? 'property-dashboard' : adminSection as Parameters<typeof AdminPropertyPages>[0]['mode']} />
          )}

          {(adminSection === 'savings-thrift' ||
            adminSection === 'settings') && (
            <section className="fs-card border p-gutter-lg flex flex-col gap-gutter-md">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h1 className="font-headline text-headline-md">
                    {sectionLabelMap[adminSection]}
                  </h1>
                  <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                    Enterprise administration module for {branchFilter}.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {adminSection === 'settings' && (
                    <>
                      <button
                        type="button"
                        onClick={() => setAdminSection('appearance')}
                        className="px-4 py-2 rounded fs-btn-primary font-label text-label-sm inline-flex items-center gap-1.5"
                      >
                        <span className="material-symbols-outlined text-[16px]" aria-hidden="true">
                          palette
                        </span>
                        Appearance &amp; Theme
                      </button>
                      <button
                        type="button"
                        onClick={resetDemoData}
                        className="px-4 py-2 rounded border border-light-outline dark:border-dark-outline font-label text-label-sm text-[var(--color-danger)]"
                      >
                        Reset Demo State
                      </button>
                    </>
                  )}
                  <button
                    type="button"
                    onClick={handleDownloadReport}
                    className="px-4 py-2 rounded fs-btn-secondary border font-label text-label-sm"
                  >
                    Export CSV
                  </button>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-3 gap-gutter-md">
                  <div className="rounded border border-light-outline dark:border-dark-outline fs-elevated p-gutter-md">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Savings &amp; Thrift Pool
                    </span>
                    <p className="font-headline text-title-lg tabular-nums mt-1">Not available</p>
                  </div>
                  <div className="rounded border border-light-outline dark:border-dark-outline fs-elevated p-gutter-md">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      General Ledger Balanced
                    </span>
                    <p className="font-headline text-title-lg tabular-nums mt-1">Not available</p>
                  </div>
                  <div className="rounded border border-light-outline dark:border-dark-outline fs-elevated p-gutter-md">
                    <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
                      Active Staff Officers
                    </span>
                    <p className="font-headline text-title-lg tabular-nums mt-1">24 Officers</p>
                  </div>
                </div>

              {adminSection === 'settings' && (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-gutter-md pt-2 border-t border-light-outline dark:border-dark-outline">
                  <div className="rounded border border-light-outline dark:border-dark-outline fs-elevated p-gutter-md flex flex-col justify-between gap-3">
                    <div>
                      <h2 className="font-title text-title-md">Appearance &amp; Theme Manager</h2>
                      <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-1">
                        Active Theme: <strong>{activeThemeConfig.name}</strong>. Customise Light
                        and Atbridge Midnight (#0B1220) Dark Mode colours, typography, and branding.
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => setAdminSection('appearance')}
                      className="self-start px-3.5 py-2 rounded fs-btn-primary font-label text-label-sm"
                    >
                      Open Appearance &amp; Theme →
                    </button>
                  </div>

                  <div className="rounded border border-light-outline dark:border-dark-outline fs-elevated p-gutter-md flex flex-col justify-between gap-3">
                    <div>
                      <h2 className="font-title text-title-md">Admin Display Preference</h2>
                      <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-1">
                        Choose your personal viewing mode. User choice never overwrites published
                        theme palettes.
                      </p>
                    </div>
                    <div className="flex gap-2">
                      {(['light', 'dark', 'system'] as ThemeModePreference[]).map((pref) => (
                        <button
                          key={pref}
                          type="button"
                          onClick={() => setThemePreference(pref)}
                          className={`px-3 py-1.5 rounded font-label text-label-sm capitalize border ${
                            themePreference === pref
                              ? 'fs-btn-primary border-transparent'
                              : 'fs-btn-secondary'
                          }`}
                        >
                          {pref}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>
              )}

            </section>
          )}
          </div>
          )}
        </main>
        {deleteTarget && (
          <div className="fixed inset-0 z-[70] bg-slate-950/45 flex items-center justify-center p-4">
            <div role="dialog" aria-modal="true" className="fs-modal border rounded-lg shadow-xl w-full max-w-md p-gutter-lg">
              <div className="flex items-start gap-3">
                <div className="w-10 h-10 rounded-full bg-red-500/10 text-[var(--color-danger)] flex items-center justify-center shrink-0"><span className="material-symbols-outlined">delete</span></div>
                <div><h2 className="font-headline text-title-lg">Archive customer record?</h2><p className="mt-1 font-body text-body-md">{deleteTarget.name}</p><p className="font-mono text-mono-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{deleteTarget.reference}</p></div>
              </div>
              <p className="mt-4 text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">This does not permanently delete financial or audit records. The customer will leave the active directory and can be restored by an authorised administrator.</p>
              <label className="block mt-4 font-label text-label-sm"><span className="block mb-1">Reason for archive</span><textarea autoFocus required minLength={3} value={deleteReason} onChange={(event) => setDeleteReason(event.target.value)} className="w-full rounded border fs-input px-3 py-2" rows={3} /></label>
              <div className="mt-4 flex justify-end gap-2"><button type="button" onClick={() => { setDeleteTarget(null); setDeleteReason(''); }} className="px-3 py-2 rounded fs-btn-secondary border">Cancel</button><button type="button" disabled={deletingCustomer || deleteReason.trim().length < 3} onClick={confirmArchiveCustomer} className="px-3 py-2 rounded bg-[var(--color-danger)] text-white">{deletingCustomer ? 'Archiving…' : 'Confirm Archive'}</button></div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

