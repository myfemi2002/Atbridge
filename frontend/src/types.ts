export type AppRoute =
  | 'home'
  | 'about'
  | 'services'
  | 'howItWorks'
  | 'faq'
  | 'contact'
  | 'savings'
  | 'loans'
  | 'property'
  | 'calculators'
  | 'welcome'
  | 'login'
  | 'adminLogin'
  | 'activate'
  | 'register'
  | 'dashboard'
  | 'admin';

export type CustomerSection =
  | 'dashboard'
  | 'accounts'
  | 'transactions'
  | 'savings'
  | 'thrift'
  | 'loans'
  | 'loan-overview'
  | 'loan-products'
  | 'loan-product-detail'
  | 'loan-apply'
  | 'loan-applications'
  | 'loan-application-detail'
  | 'offer-letters'
  | 'offer-detail'
  | 'active-loans'
  | 'active-loan-detail'
  | 'repayment-schedule'
  | 'repayment-history'
  | 'loan-history'
  | 'settled-loans'
  | 'property'
  | 'fund'
  | 'withdraw'
  | 'send'
  | 'bills'
  | 'beneficiaries'
  | 'statements'
  | 'security'
  | 'support'
  | 'communication'
  | 'kyc';

export type AdminSection =
  | 'dashboard'
  | 'customers'
  | 'customer-create'
  | 'customer-incomplete'
  | 'kyc'
  | 'kyc-settings'
  | 'kyc-reports'
  | 'transactions'
  | 'teller'
  | 'savings-thrift'
  | 'property-dashboard'
  | 'property-listings'
  | 'property-applications'
  | 'property-purchases'
  | 'property-payments'
  | 'property-financing'
  | 'property-media'
  | 'property-reports'
  | 'thrift-dashboard'
  | 'thrift-packages'
  | 'thrift-individual'
  | 'thrift-groups'
  | 'thrift-members'
  | 'thrift-enrolment'
  | 'thrift-schedule'
  | 'thrift-contributions'
  | 'thrift-outstanding'
  | 'thrift-payouts'
  | 'thrift-completed'
  | 'thrift-reports'
  | 'thrift-settings'
  | 'loans'
  | 'loan-products'
  | 'loan-product-create'
  | 'loan-product-detail'
  | 'loan-product-edit'
  | 'loan-applications'
  | 'loan-application-detail'
  | 'loan-approvals'
  | 'credit-assessment'
  | 'credit-assessment-settings'
  | 'credit-assessment-categories'
  | 'credit-assessment-templates'
  | 'credit-assessment-scoring'
  | 'credit-assessment-risk'
  | 'credit-assessment-eligibility'
  | 'credit-assessment-advisory'
  | 'credit-assessment-verification'
  | 'credit-assessment-policies'
  | 'offer-letters'
  | 'offer-letter-templates'
  | 'offer-letter-template-create'
  | 'offer-letter-template-edit'
  | 'loan-disbursements'
  | 'active-loans'
  | 'repayments'
  | 'repayment-bulk'
  | 'repayment-agents'
  | 'repayment-agent-remittances'
  | 'repayment-employer-remittances'
  | 'repayment-reconciliation'
  | 'repayment-reports'
  | 'repayment-settings'
  | 'repayment-detail'
  | 'collection-dashboard'
  | 'collection-assigned-customers'
  | 'collection-daily'
  | 'collection-record'
  | 'collection-history'
  | 'collection-receipts'
  | 'collection-my-remittances'
  | 'collection-performance'
  | 'loan-recovery'
  | 'settled-loans'
  | 'property'
  | 'gl'
  | 'reports'
  | 'accounting-settings'
  | 'staff'
  | 'administrators'
  | 'administrator-create'
  | 'roles-permissions'
  | 'module-management'
  | 'email-providers'
  | 'communication'
  | 'settings'
  | 'appearance';

export type CalculatorTab = 'savings' | 'loan' | 'thrift' | 'property';

export type ThemeModePreference = 'light' | 'dark' | 'system';

export type ThemePresetKey =
  | 'emerald-navy'
  | 'midnight-blue'
  | 'ocean-teal'
  | 'royal-indigo'
  | 'slate-professional'
  | 'burgundy-luxury'
  | 'custom';

export interface ThemeModePalette {
  primary: string;
  secondary: string;
  accent: string;
  background: string;
  sidebar: string;
  header: string;
  footer: string;
  surface: string;
  surfaceElevated: string;
  modal: string;
  textPrimary: string;
  textSecondary: string;
  border: string;
  input: string;
  inputBorder: string;
  inputFocus: string;
  primaryButton: string;
  primaryButtonText: string;
  secondaryButton: string;
  buttonHover: string;
  activeMenu: string;
  menuHover: string;
  link: string;
  success: string;
  warning: string;
  danger: string;
  info: string;
  chartPrimary: string;
  chartSecondary: string;
  chartTertiary: string;
  tableHeader: string;
  tableRowHover: string;
  scrollbar: string;
}

export interface ThemeTypographySettings {
  displayFont: string;
  bodyFont: string;
  monoFont: string;
  scale: 'compact' | 'standard' | 'comfortable';
  headingWeight: '600' | '700';
}

export interface ThemeBrandingSettings {
  brandName: string;
  tagline: string;
  portalLabel: string;
  logoInitial: string;
  logoShape: 'rounded' | 'square' | 'circle';
}

export interface ThemeGeneralSettings {
  defaultModeForNewUsers: ThemeModePreference;
  allowUserModeSwitch: boolean;
  radius: 'sharp' | 'medium' | 'rounded';
  elevation: 'subtle' | 'elevated' | 'flat';
  smoothTransitions: boolean;
}

export interface ThemeAdvancedSettings {
  enforceWcagContrast: boolean;
  highContrastFocusRing: boolean;
  compactSidebarDefault: boolean;
  showTableHoverHighlight: boolean;
}

export interface ThemeConfiguration {
  id: string;
  name: string;
  presetKey: ThemePresetKey;
  light: ThemeModePalette;
  dark: ThemeModePalette;
  general: ThemeGeneralSettings;
  typography: ThemeTypographySettings;
  branding: ThemeBrandingSettings;
  advanced: ThemeAdvancedSettings;
  updatedAt: string;
  updatedBy: string;
}

export interface AuditLogEntry {
  id: string;
  timestamp: string;
  actor: string;
  action: string;
  details: string;
}

export interface CustomerProfile {
  firstName: string;
  lastName: string;
  gender: string;
  dob: string;
  phone: string;
  email: string;
  nin: string;
  address: string;
  state: string;
  accountNumber: string;
  accountType: string;
  kycTier: string;
  kycVerified: boolean;
  avatarUrl: string;
  twoFactorEnabled: boolean;
  pinSet: boolean;
}

export interface SavingsGoal {
  id: string;
  name: string;
  planType: 'Regular' | 'Target' | 'Fixed';
  saved: number;
  target: number;
  rate: number;
  cadence: 'Daily' | 'Weekly' | 'Monthly' | 'Lump Sum';
  maturityDate: string;
}

export interface ThriftPlan {
  id: string;
  name: string;
  cycle: 'Daily' | 'Weekly' | 'Monthly';
  contributionAmount: number;
  totalContributed: number;
  targetPayout: number;
  completedSlots: number;
  totalSlots: number;
  nextDue: string;
  status: 'On track' | 'Completed';
}

export interface LoanRecord {
  id: string;
  title: string;
  type: 'Personal' | 'Business';
  principal: number;
  totalRepayable: number;
  paidAmount: number;
  nextInstallment: number;
  nextDueDate: string;
  durationMonths: number;
  rate: number;
  status: 'Active' | 'Paid Off' | 'Pending Review';
}

export interface TransactionRecord {
  id: string;
  reference: string;
  title: string;
  counterparty: string;
  category: 'Funding' | 'Thrift' | 'Loan' | 'Transfer' | 'Savings' | 'Bills' | 'Withdrawal';
  amount: number; // positive = credit, negative = debit
  timestamp: string;
  status: 'Successful' | 'Pending' | 'Failed';
  branch?: string;
}

export interface Beneficiary {
  id: string;
  name: string;
  bank: string;
  accountNumber: string;
}

export interface PropertyListing {
  id: string;
  title: string;
  location: string;
  city: 'Lagos' | 'Abuja';
  type: 'Residential' | 'Commercial';
  price: number;
  depositPercent: number;
  durationMonths: number;
  status: 'Available' | 'Commercial';
  imageUrl: string;
  summary: string;
}

export interface KycQueueItem {
  id: string;
  customerName: string;
  phone: string;
  nin: string;
  submittedAt: string;
  branch: string;
  status: 'Pending' | 'Approved' | 'Rejected';
}

export interface LoanQueueItem {
  id: string;
  customerName: string;
  loanType: 'Personal' | 'Business';
  amount: number;
  durationMonths: number;
  creditScore: string;
  branch: string;
  status: 'Pending' | 'Approved' | 'Declined';
}

export interface WithdrawalQueueItem {
  id: string;
  customerName: string;
  bank: string;
  accountNumber: string;
  amount: number;
  requestedAt: string;
  branch: string;
  status: 'Pending' | 'Approved' | 'Rejected';
}

export interface InstitutionalCustomer {
  id: string;
  name: string;
  accountNumber: string;
  phone: string;
  balance: number;
  savingsTotal: number;
  kycTier: string;
  branch: string;
  status: 'Active' | 'Pending KYC';
}
