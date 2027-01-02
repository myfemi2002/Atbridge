const configuredApiUrl = import.meta.env.VITE_API_URL?.trim().replace(/\/+$/, '');
const isNorthflankPreview = typeof window !== 'undefined' && /^web--.+\.code\.run$/.test(window.location.hostname);
const northflankApiUrl = isNorthflankPreview
  ? `${window.location.protocol}//${window.location.hostname.replace(/^web--(.+)-web-(.+\.code\.run)$/, 'api--$1-api-$2')}`
  : undefined;
const isLocalApiUrl = !configuredApiUrl || /^https?:\/\/(localhost|127\.0\.0\.1)(:\d+)?$/.test(configuredApiUrl);
const localApiUrl = (() => {
  if (typeof window === 'undefined' || !configuredApiUrl || !isLocalApiUrl) return configuredApiUrl;
  const browserHost = window.location.hostname;
  if (!['localhost', '127.0.0.1'].includes(browserHost)) return configuredApiUrl;

  // Keep local frontend and API cookies on the same host. Browsing the app at
  // localhost while calling 127.0.0.1 makes the login request succeed but
  // prevents the Lax session cookie from being sent on the next API request.
  try {
    const configured = new URL(configuredApiUrl);
    if (!['localhost', '127.0.0.1'].includes(configured.hostname)) return configuredApiUrl;
    configured.hostname = browserHost;
    return configured.origin;
  } catch {
    return configuredApiUrl;
  }
})();
const API_URL = isNorthflankPreview && northflankApiUrl
  ? northflankApiUrl
  : localApiUrl || (isLocalApiUrl ? northflankApiUrl : undefined) || 'http://localhost:8000';

export interface ApiUser {
  id: number;
  email: string;
  first_name: string;
  last_name: string;
  phone?: string | null;
  role: string;
  is_active: boolean;
  must_change_password: boolean;
  is_super_admin?: boolean;
  created_at?: string;
  profile?: ApiProfile | null;
  permissions?: string[];
  onboarding?: OnboardingProgress;
}

export interface ApiProfile {
  customer_reference?: string | null;
  branch?: string | null;
  registration_source?: string | null;
  created_by_admin_id?: number | null;
  updated_by_admin_id?: number | null;
  other_names?: string | null;
  date_of_birth?: string | null;
  address?: string | null;
  state?: string | null;
  local_government?: string | null;
  city?: string | null;
  nationality?: string | null;
  nin_last4?: string | null;
  identity_type?: string | null;
  identity_expiry_date?: string | null;
  gender?: string | null;
  marital_status?: string | null;
  employment_category?: string | null;
  employer?: string | null;
  business_name?: string | null;
  business_address?: string | null;
  state_of_employment?: string | null;
  local_government_of_employment?: string | null;
  department?: string | null;
  staff_id?: string | null;
  payroll_number?: string | null;
  job_designation?: string | null;
  salary_grade_level?: string | null;
  employment_date?: string | null;
  employment_status?: string | null;
  gross_monthly_salary?: string | null;
  net_monthly_salary?: string | null;
  existing_loan_deductions?: string | null;
  financial_commitments?: string | null;
  other_income?: string | null;
  bank_name?: string | null;
  bank_account_last4?: string | null;
  bank_account_holder_name?: string | null;
  salary_account?: boolean | null;
  next_of_kin_name?: string | null;
  kyc_status?: string | null;
  onboarding_stage?: number | null;
  onboarding_status?: string | null;
}

export interface ModuleRecord {
  id: number;
  module_key: string;
  module_name: string;
  description: string;
  parent_module_id?: number | null;
  category: string;
  icon: string;
  admin_route?: string | null;
  customer_route?: string | null;
  supports_admin_portal: boolean;
  supports_customer_portal: boolean;
  admin_enabled: boolean;
  customer_enabled: boolean;
  operational_status: 'enabled' | 'restricted' | 'disabled';
  implementation_status: string;
  is_protected: boolean;
  display_order: number;
  version: number;
  updated_at: string;
  created_at: string;
}

export interface ThriftPackage {
  id: number;
  reference: string;
  name: string;
  description: string;
  thrift_type: 'individual' | 'rotational';
  default_amount: string;
  allow_custom_amount: boolean;
  minimum_amount: string;
  maximum_amount: string;
  frequency: string;
  contribution_periods: number;
  participant_capacity?: number | null;
  status: string;
  version: number;
  terms?: string;
}
export interface ThriftAccount {
  id: number;
  reference: string;
  customer_id: number;
  package_id: number;
  group_id?: number | null;
  thrift_type: string;
  contribution_amount: string;
  frequency: string;
  contribution_periods: number;
  target_amount: string;
  start_date: string;
  maturity_date: string;
  status: string;
  verified_contributions: string;
  outstanding_due: string;
  next_due_date?: string | null;
  package_name?: string | null;
  package_reference?: string | null;
  group_reference?: string | null;
  group_status?: string | null;
  group_allocation_status?: string | null;
  required_members?: number | null;
  confirmed_members?: number | null;
  available_members?: number | null;
  group_progress_percent?: number | null;
  group_start_date?: string | null;
  rotation_position?: number | null;
  expected_gross_payout?: string | null;
  approved_charges?: string | null;
  expected_net_payout?: string | null;
  number_of_rotations?: number | null;
  current_rotation?: number | null;
  expected_payout_date?: string | null;
  payout_status?: string | null;
  lifecycle_status?: string;
  next_action?: string;
  can_make_contribution?: boolean;
}
export interface ThriftGroup { id: number; reference: string; package_id: number; capacity: number; member_count: number; contribution_amount: string; frequency: string; status: string; allocation_status: string; allocation_locked: boolean; start_date?: string | null; }
export interface ThriftContribution { id: number; reference: string; customer_id: number; account_id: number; amount: string; payment_date: string; payment_method: string; verification_status: string; notes: string; created_at: string; }
export interface ThriftPayout { id: number; reference: string; customer_id: number; account_id: number; gross_amount: string; service_charge: string; net_amount: string; status: string; created_at: string; }
export interface ThriftScheduleRow { id: number; period_number?: number; rotation_number?: number | null; expected_date?: string; expected_amount?: string; verified_amount?: string; status: string; period_start?: string; due_date?: string; payout_date?: string; expected_per_member?: string; expected_gross?: string; payout_status?: string; is_my_payout?: boolean; }
export interface ThriftAccountDetail { account: ThriftAccount; schedule: ThriftScheduleRow[]; contributions: ThriftContribution[]; rotation_schedule: ThriftScheduleRow[]; payouts: ThriftPayout[]; }
export interface ThriftDashboard { packages: number; active_accounts: number; open_groups: number; pending_contributions: number; outstanding_due: string; }

export interface ModuleAvailability {
  module_key: string;
  module_name: string;
  portal: 'admin' | 'customer';
  available: boolean;
  reason: string;
  operational_status: string;
  implementation_status: string;
  admin_route?: string | null;
  customer_route?: string | null;
  parent_module_id?: number | null;
}

export interface OnboardingDocument { id: number; document_type: string; document_side?: string; submission_source?: string; captured_by_id?: number | null; capture_timestamp?: string | null; original_name: string; mime_type: string; size_bytes: number; status: string; created_at: string; }
export interface OnboardingStep { step: number; label: string; }
export interface OnboardingProgress {
  current_step: number;
  completion_percent: number;
  status: string;
  correction_note?: string | null;
  submitted_at?: string | null;
  onboarding_status: 'not_started' | 'in_progress' | 'ready_to_submit' | 'submitted' | 'completed' | string;
  completed_steps: OnboardingStep[];
  incomplete_steps: OnboardingStep[];
  next_required_step?: number | null;
  missing_requirements: string[];
  onboarding_submitted: boolean;
  kyc_status: string;
  account_status: string;
  available_actions: string[];
}
export interface OnboardingState { user: ApiUser; progress: OnboardingProgress; documents: OnboardingDocument[]; next_of_kin?: Record<string, string | null> | null; guarantors: Array<Record<string, unknown>>; submission?: { reference: string; status: string; submitted_at: string } | null; draft: Record<string, Record<string, unknown>>; }
export interface AdminCustomerDetail {
  user: ApiUser;
  onboarding: OnboardingState['progress'];
  documents: OnboardingDocument[];
  next_of_kin?: Record<string, string | null> | null;
  guarantors: Array<Record<string, unknown>>;
  submission?: { reference: string; status: string; submitted_at: string } | null;
  applications: CustomerLoanApplication[];
  loans: ApiLoan[];
  repayments: Array<{ id: number; loan_id: number; reference: string; amount: string; status: string; received_at: string }>;
  transactions: Array<{ date: string; reference: string; type: string; loan_reference?: string | null; amount: string; status: string }>;
  activity: Array<{ id: number; actor_id?: number | null; action: string; entity_type: string; entity_id?: string | null; outcome: string; details: string; created_at: string }>;
  summary: { active_loans: number; outstanding_balance: string; total_repaid: string; profile_completion: number; kyc_status: string };
  deletion_eligibility: { applications: number; loans: number; repayments: number; disbursements: number; journal_lines: number; outstanding_balance: string; archive_allowed: boolean; permanent_deletion_allowed: boolean; reason: string };
}
export interface KycQueueRow {
  id: number;
  customer: { id: number; name: string; email: string; phone?: string | null; reference?: string | null };
  category?: string | null;
  status: string;
  submitted_at: string;
  assigned_reviewer?: { id: number; name?: string; email?: string; role?: string } | null;
  branch?: string | null;
  progress: { completed: number; required: number; percent: number };
  documents: Array<{ id: number; document_type: string; original_name: string; status: string }>;
}
export interface KycDashboardResponse { items: KycQueueRow[]; total: number; summary: { total: number; pending: number; under_review: number; verified: number; additional_information: number; rejected: number; reverification_required: number } }
export type KycSummary = KycDashboardResponse['summary'];
export interface KycReportResponse { items: KycQueueRow[]; total: number; summary: KycDashboardResponse['summary']; by_category: Record<string, number>; by_branch: Record<string, number>; }
export interface KycReviewDetail extends KycQueueRow {
  profile: Record<string, string | number | boolean | null | undefined>;
  requested_information?: string | null;
  reviewed_at?: string | null;
  information_requests?: Array<{ id: number; reason: string; status: string; response_note?: string | null; created_at: string; responded_at?: string | null }>;
  history?: Array<{ id: number; action: string; from_status?: string | null; to_status?: string | null; reason?: string | null; created_at: string; actor_id?: number | null }>;
  checks: Array<{ id: number; requirement_code: string; label: string; status: string; mandatory?: boolean; verification_method?: string; evidence_required?: boolean; requirement_version?: number; evidence_note?: string | null; reviewed_by_id?: number | null; reviewed_at?: string | null }>;
  documents: Array<{ id: number; document_type: string; document_side?: string; submission_source?: string; captured_by_id?: number | null; original_name: string; mime_type: string; size_bytes: number; status: string; version?: number; created_at: string; reviewed_by_id?: number | null; reviewed_at?: string | null; review_comment?: string | null; expires_at?: string | null }>;
}
export interface KycRequirement { id: number; code: string; name: string; description: string; category_code: string; requirement_type: string; mandatory: boolean; accepted_document_types: string[]; verification_method: string; status: string; version: number; applicable_product_ids?: number[]; evidence_requirements?: string[]; validity_days?: number | null; reverification_days?: number | null; effective_from?: string | null; effective_to?: string | null; published_by_id?: number | null; published_at?: string | null; created_at: string; updated_at: string; }
export interface ReferenceOption { id?: number; code?: string; name: string; state_id?: number; }

export interface LoanProduct {
  id: number;
  name: string;
  slug: string;
  description: string;
  min_amount: string;
  max_amount: string;
  annual_rate: string;
  term_months: number;
  term_days?: number | null;
  min_term_days?: number | null;
  max_term_days?: number | null;
  repayment_frequency: string;
  interest_method: string;
  is_published: boolean;
  status?: string;
  category?: string;
  rate_period?: string;
  min_term_months?: number;
  max_term_months?: number;
  repayment_frequencies?: string[];
  fees?: Array<Record<string, unknown>>;
  penalties?: Array<Record<string, unknown>>;
  eligibility?: Record<string, unknown>;
  security?: Record<string, unknown>;
  approval?: Record<string, unknown>;
  applications_count?: number;
  created_at?: string;
  updated_at?: string;
}

export interface LoanQuote {
  principal: string;
  interest_amount: string;
  total_repayable: string;
  installment_amount: string;
  term_months: number;
  interest_method: string;
}

export interface LoanProductVersion {
  id: number;
  product_id: number;
  version: number;
  snapshot_json: string;
  changed_by_id?: number | null;
  effective_at: string;
  created_at: string;
}

export interface OfferLetterTemplateVersion {
  id: number;
  template_id: number;
  version: number;
  content_html: string;
  content_text: string;
  content_hash: string;
  status: string;
  created_by_id?: number | null;
  created_at: string;
  reviews?: Array<{ id: number; reviewer_id: number; decision: string; reason: string; override: boolean; created_at: string }>;
  published_at?: string | null;
  archived_at?: string | null;
}

export interface OfferLetterTemplate {
  id: number;
  name: string;
  description: string;
  assigned_product_id?: number | null;
  assigned_product_name?: string | null;
  assigned_products: Array<{ id: number; name: string; is_default: boolean }>;
  status: string;
  created_by_id?: number | null;
  updated_by_id?: number | null;
  created_at: string;
  updated_at: string;
  current_version?: number | null;
  versions: OfferLetterTemplateVersion[];
}

export interface AdminOfferLetterTemplateOption {
  id: number;
  name: string;
  version: number;
  is_default: boolean;
}

export interface CreditAssessment {
  id: number;
  reference: string;
  customer_id: number;
  application_id?: number | null;
  product_id?: number | null;
  template_id?: number | null;
  template_version?: number | null;
  mode: string;
  status: string;
  customer_category: string;
  score?: number | null;
  risk_level: string;
  recommendation: string;
  version: number;
  triggered_by: string;
  created_by_id?: number | null;
  created_at: string;
  result: {
    customer?: { id: number; name: string; email: string; reference?: string | null };
    financial_analysis?: Record<string, string | number | null>;
    verification?: Record<string, unknown>;
    score_breakdown?: Array<Record<string, unknown>>;
    risks?: Array<{ code: string; label: string; severity: string; precaution: string }>;
    precautions?: string[];
    missing_information?: string[];
    policy?: Record<string, unknown>;
  };
}

export interface CreditAssessmentListResponse { items: CreditAssessment[]; total: number; stats: Record<string, number>; }
export interface CreditAssessmentTemplate { id: number; name: string; description: string; status: string; version: number; criteria: Array<Record<string, unknown>>; risk_rules: Array<Record<string, unknown>>; assessment_information?: Array<Record<string, unknown>>; supporting_documents?: Array<Record<string, unknown>>; verification_requirements?: Array<Record<string, unknown>>; eligibility_rules?: Array<Record<string, unknown>>; precautions?: Array<Record<string, unknown>>; assignments: Array<{ product_id?: number | null; category_id?: number | null; is_default: boolean }>; published_at?: string | null; updated_at?: string; }
export interface CreditAssessmentCategory { id: number; code: string; name: string; description: string; is_active: boolean; requirements: Record<string, unknown>; }
export interface CreditAssessmentConfiguration { id: number; config_type: string; name: string; description: string; status: string; version: number; payload: Record<string, unknown>; created_at: string; updated_at: string; published_at?: string | null; }
export interface CreditAssessmentCustomer { id: number; name: string; email: string; phone?: string | null; reference?: string | null; category?: string | null; kyc_status?: string | null; }

export interface ApiInstallment {
  installment_number: number;
  due_date: string;
  principal_due: string;
  interest_due: string;
  principal_paid: string;
  interest_paid: string;
  fee_due?: string;
  penalty_due?: string;
  fee_paid?: string;
  penalty_paid?: string;
  status: string;
}

export interface ApiLoan {
  id: number;
  reference: string;
  application_id: number;
  customer_id: number;
  principal: string;
  interest_amount: string;
  total_repayable: string;
  principal_outstanding: string;
  interest_outstanding: string;
  term_months: number;
  term_days?: number | null;
  repayment_frequency?: string;
  status: string;
  disbursed_at: string;
  schedule_version: number;
  installments: ApiInstallment[];
}

export interface SettlementSummary {
  total_settled_loans: number;
  settled_today: number;
  settled_this_month: number;
  total_principal_recovered: string;
  total_interest_recovered: string;
  total_fees_recovered: string;
  normal_settlements: number;
  early_settlements: number;
  recovery_settlements: number;
  pending_closure: number;
}

export interface SettlementRow {
  id: number;
  reference: string;
  loan_id: number;
  loan_reference?: string | null;
  customer_id: number;
  customer_name: string;
  customer_reference?: string | null;
  phone?: string | null;
  product_id?: number | null;
  product_name: string;
  branch?: string | null;
  original_principal: string;
  principal_repaid: string;
  interest_repaid: string;
  fees_repaid: string;
  penalties_repaid: string;
  total_repaid: string;
  excess_payment: string;
  outstanding_balance: string;
  settlement_type: 'normal' | 'early' | 'recovery' | string;
  status: string;
  settlement_date: string;
  statement_status: string;
  clearance_status: string;
  validation: Array<{ code?: string; status?: string; detail?: string; [key: string]: unknown }>;
  calculation: Record<string, unknown>;
  created_at: string;
}

export interface SettlementRequest {
  id: number;
  reference: string;
  loan_id: number;
  customer_id: number;
  proposed_settlement_date: string;
  status: string;
  quoted_amount?: string | null;
  quote_expires_at?: string | null;
  reason?: string | null;
  created_at: string;
  loan_reference?: string | null;
  customer_name?: string;
}

export interface SettlementDetail extends SettlementRow {
  loan: ApiLoan | null;
  installments: ApiInstallment[];
  repayments: RepaymentDashboardRow[];
  documents: Array<{ id: number; reference: string; document_type: string; status: string; generated_at: string }>;
}

export interface CustomerDashboardTransaction {
  date: string;
  reference: string;
  title: string;
  counterparty: string;
  category: string;
  amount: string;
  direction: 'credit' | 'debit';
  status: string;
}

export interface LoanApplicantSummary {
  id: number;
  customer_reference?: string | null;
  full_name: string;
  photo_url?: string | null;
  email: string;
  phone?: string | null;
  account_status: string;
  registration_status?: string | null;
  kyc_status: string;
  onboarding_completion: number;
  registration_date: string;
  employment_category?: string | null;
}

export interface CustomerLoanApplication {
  id: number;
  reference: string;
  applicant_id: number;
  product_id: number;
  purpose: string;
  initiated_by_id?: number | null;
  assigned_to_id?: number | null;
  assigned_by_id?: number | null;
  assigned_at?: string | null;
  amount: string;
  term_months: number;
  term_days?: number | null;
  default_interest_rate?: string | null;
  proposed_interest_rate?: string | null;
  approved_interest_rate?: string | null;
  interest_adjustment_reason?: string | null;
  interest_adjustment_requested_by_id?: number | null;
  interest_adjustment_approved_by_id?: number | null;
  interest_adjustment_requested_at?: string | null;
  interest_adjustment_approved_at?: string | null;
  terms_version?: number;
  status: string;
  created_at: string;
  updated_at: string;
  applicant?: LoanApplicantSummary | null;
  loan_product_name?: string | null;
  forwarded_by_name?: string | null;
  forwarded_at?: string | null;
}

export interface LoanApplicationDraft {
  id: number;
  customer_id: number;
  product_id?: number | null;
  data: Record<string, unknown>;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface LoanApplicationStatusHistory {
  id: number;
  application_id: number;
  from_status?: string | null;
  to_status: string;
  changed_by_id?: number | null;
  reason: string;
  created_at: string;
  actor_name?: string | null;
}

export interface CustomerDashboard {
  user: ApiUser;
  onboarding: {
    current_step: number;
    completion_percent: number;
    status: string;
    correction_note?: string | null;
    submitted_at?: string | null;
    onboarding_status: string;
    completed_steps: OnboardingStep[];
    incomplete_steps: OnboardingStep[];
    next_required_step?: number | null;
    missing_requirements: string[];
    onboarding_submitted: boolean;
    kyc_status: string;
    account_status: string;
    available_actions: string[];
  };
  applications: CustomerLoanApplication[];
  account_balance: string | null;
  total_savings: string;
  total_thrift: string;
  active_savings_plans: number;
  active_thrift_plans: number;
  loans: ApiLoan[];
  transactions: CustomerDashboardTransaction[];
  notifications: Array<{ id: string; text: string; time: string; read: boolean }>;
}

export interface AdminDashboardMetrics {
  customers: number;
  active_customers: number;
  inactive_customers: number;
  verified_customers: number;
  unverified_customers: number;
  incomplete_onboarding: number;
  new_customers: number;
  pending_kyc: number;
  applications: number;
  draft_applications: number;
  submitted_applications: number;
  approved_applications: number;
  rejected_applications: number;
  pending_applications: number;
  published_products: number;
  active_loans: number;
  total_disbursements: string;
  total_repayments: string;
  principal_outstanding: string;
  interest_outstanding: string;
  overdue_loans: number;
  defaulted_loans: number;
  interest_income: string;
  pending_approvals: number;
  recent_transactions: AdminDashboardTransaction[];
}

export interface AdminDashboardTransaction {
  date: string;
  reference: string;
  customer: string;
  title: string;
  amount: string;
  direction: 'credit' | 'debit';
  status: string;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

type ApiRequestInit = RequestInit & { suppressAuthExpiryRedirect?: boolean };

const CSRF_STORAGE_KEY = 'atbridge_csrf_token';
let csrfTokenCache: string | undefined;

function csrfToken(): string | undefined {
  if (csrfTokenCache) return csrfTokenCache;
  const readableCookie = document.cookie.split('; ').find((item) => item.startsWith('atbridge_csrf='))?.split('=')[1];
  if (readableCookie) return readableCookie;
  try {
    const stored = sessionStorage.getItem(CSRF_STORAGE_KEY);
    if (stored) {
      csrfTokenCache = stored;
      return stored;
    }
  } catch {
    // Ignore storage restrictions and fall back to the readable cookie.
  }
  return undefined;
}

function rememberCsrfToken(token: string | null | undefined) {
  if (!token) return;
  csrfTokenCache = token;
  try { sessionStorage.setItem(CSRF_STORAGE_KEY, token); } catch { /* ignore storage restrictions */ }
}

function clearCsrfToken() {
  csrfTokenCache = undefined;
  try { sessionStorage.removeItem(CSRF_STORAGE_KEY); } catch { /* ignore storage restrictions */ }
}

async function bootstrapCsrfToken(): Promise<string | undefined> {
  const response = await fetch(`${API_URL}/api/v1/auth/csrf`, { credentials: 'include', cache: 'no-store' });
  if (!response.ok) return undefined;
  const headerToken = response.headers.get('X-CSRF-Token');
  if (headerToken) {
    rememberCsrfToken(headerToken);
    return headerToken;
  }
  const body = (await response.json().catch(() => null)) as { csrf_token?: string } | null;
  rememberCsrfToken(body?.csrf_token);
  return body?.csrf_token;
}

async function request<T>(path: string, init: ApiRequestInit = {}): Promise<T> {
  const method = (init.method ?? 'GET').toUpperCase();
  const headers = new Headers(init.headers);
  const { suppressAuthExpiryRedirect, ...fetchInit } = init;
  if (init.body && !(init.body instanceof FormData) && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json');
  const isMutation = !['GET', 'HEAD', 'OPTIONS'].includes(method);
  const isAuthBootstrap = /^\/api\/v1\/auth\/(register|login|staff\/login|forgot-password|reset-password)$/.test(path);

  const send = async () => {
    const requestHeaders = new Headers(headers);
    if (isMutation) {
      const csrf = csrfToken() ?? (isAuthBootstrap ? undefined : await bootstrapCsrfToken());
      if (csrf) requestHeaders.set('X-CSRF-Token', decodeURIComponent(csrf));
    }
    return fetch(`${API_URL}${path}`, { ...fetchInit, headers: requestHeaders, credentials: 'include' });
  };

  let response = await send();

  // A tab can retain a CSRF token from a previous deployment/session while
  // the HttpOnly session cookie remains valid. Refresh and retry only this
  // precise CSRF failure; other 403 responses must keep their original error.
  if (isMutation && !isAuthBootstrap && response.status === 403) {
    const body = (await response.clone().json().catch(() => null)) as { detail?: string } | null;
    if (body?.detail === 'CSRF validation failed') {
      clearCsrfToken();
      response = await send();
    }
  }
  rememberCsrfToken(response.headers.get('X-CSRF-Token'));
  if (path === '/api/v1/auth/logout' && response.ok) clearCsrfToken();
  if (!response.ok) {
    if (response.status === 401 && !suppressAuthExpiryRedirect && !path.startsWith('/api/v1/auth/')) {
      window.dispatchEvent(new CustomEvent('atbridge:auth-expired', {
        detail: { admin: window.location.pathname.startsWith('/admin') },
      }));
    }
    const body = (await response.json().catch(() => null)) as { detail?: string | Array<{msg?: string}> } | null;
    const detail = Array.isArray(body?.detail) ? body.detail.map((item) => item.msg).filter(Boolean).join('; ') : body?.detail;
    throw new ApiError(response.status, detail ?? 'The request could not be completed.');
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export function loginCustomer(email: string, password: string) {
  return request<ApiUser>('/api/v1/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
}

export function loginStaff(email: string, password: string) {
  return request<ApiUser>('/api/v1/auth/staff/login', { method: 'POST', body: JSON.stringify({ email, password }) });
}

export function registerCustomer(payload: { first_name: string; last_name: string; email: string; password: string; phone?: string; terms_accepted: boolean; privacy_accepted: boolean }) {
  return request<ApiUser>('/api/v1/auth/register', { method: 'POST', body: JSON.stringify(payload) });
}

export function updateOnboarding(payload: {
  date_of_birth?: string;
  address?: string;
  state?: string;
  nin_last4?: string;
  gender?: string;
  employment_category?: string;
  employer?: string;
  net_monthly_salary?: string;
  next_of_kin_name?: string;
  onboarding_stage: number;
}) {
  return request<ApiUser>('/api/v1/customers/me/onboarding', { method: 'PATCH', body: JSON.stringify(payload) });
}

export function getOnboarding() {
  // A new visitor opens onboarding before an account exists. The endpoint
  // correctly returns 401 in that case, but it must not redirect the visitor
  // away from the registration form. Authenticated users still receive their
  // saved onboarding state normally.
  return request<OnboardingState>('/api/v1/customer/onboarding', { suppressAuthExpiryRedirect: true });
}

export function saveOnboardingDraft(step: number, data: Record<string, unknown>) {
  return request<{ current_step: number; completion_percent: number; status: string }>('/api/v1/customer/onboarding/draft', { method: 'PATCH', body: JSON.stringify({ step, data }) });
}

export function savePersonalStep(payload: Record<string, unknown>) {
  return request<OnboardingState>('/api/v1/customer/onboarding/personal', { method: 'PATCH', body: JSON.stringify(payload) });
}

export function saveEmploymentStep(payload: Record<string, unknown>) {
  return request<OnboardingState>('/api/v1/customer/onboarding/employment', { method: 'PATCH', body: JSON.stringify(payload) });
}

export function saveFinancialStep(payload: Record<string, unknown>) {
  return request<OnboardingState>('/api/v1/customer/onboarding/financial', { method: 'PATCH', body: JSON.stringify(payload) });
}

export function saveIdentityStep(payload: Record<string, unknown>) {
  return request<OnboardingState>('/api/v1/customer/onboarding/identity', { method: 'PATCH', body: JSON.stringify(payload) });
}

export function saveNextOfKin(payload: Record<string, unknown>) {
  return request<OnboardingState>('/api/v1/customer/onboarding/next-of-kin', { method: 'POST', body: JSON.stringify(payload) });
}

export function addGuarantor(payload: Record<string, unknown>) {
  return request<OnboardingState>('/api/v1/customer/onboarding/guarantors', { method: 'POST', body: JSON.stringify(payload) });
}

export function submitOnboarding(payload: Record<string, unknown>) {
  return request<OnboardingState>('/api/v1/customer/onboarding/submit', { method: 'POST', body: JSON.stringify(payload) });
}

export function fetchReferenceStates() { return request<ReferenceOption[]>('/api/v1/reference/states'); }
export function fetchReferenceLgas(state: string | number) { return request<ReferenceOption[]>(`/api/v1/reference/states/${encodeURIComponent(state)}/local-governments`); }
export function fetchEmploymentCategories() { return request<ReferenceOption[]>('/api/v1/reference/employment-categories'); }
export function fetchBanks() { return request<ReferenceOption[]>('/api/v1/reference/banks'); }

export function uploadCustomerDocument(file: File, documentType: string) {
  const body = new FormData();
  body.append('document_type', documentType);
  body.append('file', file);
  return request<OnboardingDocument>('/api/v1/customers/me/documents', { method: 'POST', body });
}

export function createCustomerIdentityCaptureSession(documentType: string, documentSide: 'single' | 'front' | 'back' | 'biodata' = 'front') {
  const body = new FormData(); body.append('document_type', documentType); body.append('document_side', documentSide);
  return request<{ session_token: string; expires_at: string }>('/api/v1/customer/identity/capture-session', { method: 'POST', body });
}

export function captureCustomerIdentityDocument(sessionToken: string, file: File) {
  const body = new FormData(); body.append('session_token', sessionToken); body.append('file', file);
  return request<OnboardingDocument>('/api/v1/customer/identity/capture', { method: 'POST', body });
}

export function createAdminIdentityCaptureSession(customerId: number, documentType: string, documentSide: 'single' | 'front' | 'back' | 'biodata' = 'single') {
  const body = new FormData(); body.append('document_type', documentType); body.append('document_side', documentSide);
  return request<{ session_token: string; expires_at: string }>(`/api/v1/admin/customers/${customerId}/identity/capture-session`, { method: 'POST', body });
}

export function captureAdminIdentityDocument(customerId: number, sessionToken: string, file: File) {
  const body = new FormData(); body.append('session_token', sessionToken); body.append('file', file);
  return request<OnboardingDocument>(`/api/v1/admin/customers/${customerId}/identity/capture`, { method: 'POST', body });
}

export function uploadAdminIdentityDocument(customerId: number, file: File, documentType: string, documentSide: 'single' | 'front' | 'back' | 'biodata' = 'single') {
  const body = new FormData(); body.append('document_type', documentType); body.append('document_side', documentSide); body.append('file', file);
  return request<OnboardingDocument>(`/api/v1/admin/customers/${customerId}/identity/upload`, { method: 'POST', body });
}

export function createAdminCustomer(payload: { first_name: string; last_name: string; email: string; phone: string; branch?: string; employment_category?: string; customer_authorization: boolean }) {
  return request<ApiUser>('/api/v1/admin/customers', { method: 'POST', body: JSON.stringify(payload) });
}

export function fetchIncompleteAdminCustomers(params: { q?: string; branch?: string } = {}) {
  const query = new URLSearchParams(); if (params.q) query.set('q', params.q); if (params.branch) query.set('branch', params.branch);
  return request<ApiUser[]>(`/api/v1/admin/customers/incomplete-onboarding${query.toString() ? `?${query}` : ''}`, { cache: 'no-store' });
}

export function saveAdminCustomerOnboardingDraft(customerId: number, step: number, data: Record<string, unknown>) {
  return request<OnboardingState>(`/api/v1/admin/customers/${customerId}/onboarding/draft`, { method: 'PATCH', body: JSON.stringify({ step, data }) });
}

export function logoutCustomer() {
  return request<void>('/api/v1/auth/logout', { method: 'POST' });
}

export function requestPasswordReset(email: string) {
  return request<{ message: string }>('/api/v1/auth/forgot-password', { method: 'POST', body: JSON.stringify({ email }) });
}

export function activateCustomerAccount(token: string, password: string) {
  return request<void>('/api/v1/auth/reset-password', { method: 'POST', body: JSON.stringify({ token, password }) });
}

export function fetchPublicProducts() {
  return request<LoanProduct[]>('/api/v1/loan-products');
}

export function fetchPublicProductQuote(productId: number, amount: string, termMonths: number) {
  const params = new URLSearchParams({ amount, term_months: String(termMonths) });
  return request<LoanQuote>(`/api/v1/loan-products/${productId}/quote?${params.toString()}`);
}

export function fetchAdminLoanProducts() {
  return request<LoanProduct[]>('/api/v1/admin/loan-products/manage');
}

export function fetchAdminApplications() {
  return request<CustomerLoanApplication[]>('/api/v1/admin/loan-applications');
}

export function fetchAdminApprovals() {
  return request<CustomerLoanApplication[]>('/api/v1/admin/loan-approvals');
}

export function fetchAdminCreditAssessments(params: { search?: string; status?: string; riskLevel?: string; skip?: number; limit?: number } = {}) {
  const query = new URLSearchParams();
  if (params.search) query.set('search', params.search);
  if (params.status) query.set('status_filter', params.status);
  if (params.riskLevel) query.set('risk_level', params.riskLevel);
  if (params.skip !== undefined) query.set('skip', String(params.skip));
  if (params.limit !== undefined) query.set('limit', String(params.limit));
  return request<CreditAssessmentListResponse>(`/api/v1/admin/credit-assessments${query.toString() ? `?${query}` : ''}`);
}

export function fetchAdminCreditAssessment(assessmentId: number) {
  return request<CreditAssessment>(`/api/v1/admin/credit-assessments/${assessmentId}`);
}

export function runAdminCreditAssessment(customerId: number, options: { applicationId?: number; productId?: number; mode?: 'general' | 'loan_specific'; proposedAmount?: string; proposedInterestRate?: string; proposedTermMonths?: number; proposedTermDays?: number; repaymentFrequency?: string } = {}) {
  return request<CreditAssessment>('/api/v1/admin/credit-assessments/run', { method: 'POST', body: JSON.stringify({ customer_id: customerId, application_id: options.applicationId, product_id: options.productId, mode: options.mode ?? (options.applicationId ? 'loan_specific' : 'general'), proposed_amount: options.proposedAmount, proposed_interest_rate: options.proposedInterestRate, proposed_term_months: options.proposedTermMonths, proposed_term_days: options.proposedTermDays, repayment_frequency: options.repaymentFrequency ?? 'monthly' }) });
}

export function recalculateAdminCreditAssessment(assessmentId: number) {
  return request<CreditAssessment>(`/api/v1/admin/credit-assessments/${assessmentId}/recalculate`, { method: 'POST', body: JSON.stringify({}) });
}

export async function downloadAdminCreditAssessmentReport(assessmentId: number): Promise<Blob> {
  const response = await fetch(`${API_URL}/api/v1/admin/credit-assessments/${assessmentId}/report`, { credentials: 'include' });
  if (!response.ok) throw new ApiError(response.status, 'The credit assessment report could not be loaded.');
  return response.blob();
}

export function fetchAdminCreditAssessmentTemplates() {
  return request<CreditAssessmentTemplate[]>('/api/v1/admin/credit-assessment/templates');
}

export function fetchAdminCreditAssessmentCategories() {
  return request<CreditAssessmentCategory[]>('/api/v1/admin/credit-assessment/categories');
}

export function fetchAdminCreditAssessmentCustomers(search = '') {
  const query = search ? `?search=${encodeURIComponent(search)}` : '';
  return request<CreditAssessmentCustomer[]>(`/api/v1/admin/credit-assessments/customers${query}`);
}

export function createAdminCreditAssessmentCategory(payload: { code: string; name: string; description: string; requirements: Record<string, unknown>; is_active: boolean }) {
  return request<CreditAssessmentCategory>('/api/v1/admin/credit-assessment/categories', { method: 'POST', body: JSON.stringify(payload) });
}

export function updateAdminCreditAssessmentCategory(id: number, payload: { code: string; name: string; description: string; requirements: Record<string, unknown>; is_active: boolean }) {
  return request<CreditAssessmentCategory>(`/api/v1/admin/credit-assessment/categories/${id}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export function createAdminCreditAssessmentTemplate(payload: Record<string, unknown>) {
  return request<{ id: number; name: string; status: string; version: number }>('/api/v1/admin/credit-assessment/templates', { method: 'POST', body: JSON.stringify(payload) });
}

export function updateAdminCreditAssessmentTemplate(id: number, payload: Record<string, unknown>) {
  return request<{ id: number; name: string; status: string; version: number }>(`/api/v1/admin/credit-assessment/templates/${id}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export function publishAdminCreditAssessmentTemplate(id: number) {
  return request<{ id: number; status: string; version: number }>(`/api/v1/admin/credit-assessment/templates/${id}/publish`, { method: 'POST', body: JSON.stringify({}) });
}

export function duplicateAdminCreditAssessmentTemplate(id: number) {
  return request<{ id: number; name: string; status: string; version: number }>(`/api/v1/admin/credit-assessment/templates/${id}/duplicate`, { method: 'POST', body: JSON.stringify({}) });
}

export function archiveAdminCreditAssessmentTemplate(id: number) {
  return request<{ id: number; status: string }>(`/api/v1/admin/credit-assessment/templates/${id}/archive`, { method: 'POST', body: JSON.stringify({}) });
}

export function assignAdminCreditAssessmentTemplate(id: number, payload: { product_ids: number[]; category_ids: number[]; default_product_id?: number | null }) {
  return request(`/api/v1/admin/credit-assessment/templates/${id}/assign`, { method: 'POST', body: JSON.stringify(payload) });
}

export function fetchAdminCreditAssessmentConfigurations(configType = '') {
  const query = configType ? `?config_type=${encodeURIComponent(configType)}` : '';
  return request<CreditAssessmentConfiguration[]>(`/api/v1/admin/credit-assessment/configurations${query}`);
}

export function createAdminCreditAssessmentConfiguration(payload: { config_type: string; name: string; description: string; payload: Record<string, unknown> }) {
  return request<CreditAssessmentConfiguration>('/api/v1/admin/credit-assessment/configurations', { method: 'POST', body: JSON.stringify(payload) });
}

export function updateAdminCreditAssessmentConfiguration(id: number, payload: { config_type: string; name: string; description: string; payload: Record<string, unknown> }) {
  return request<CreditAssessmentConfiguration>(`/api/v1/admin/credit-assessment/configurations/${id}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export function publishAdminCreditAssessmentConfiguration(id: number) {
  return request<CreditAssessmentConfiguration>(`/api/v1/admin/credit-assessment/configurations/${id}/publish`, { method: 'POST', body: JSON.stringify({}) });
}

export function archiveAdminCreditAssessmentConfiguration(id: number) {
  return request<CreditAssessmentConfiguration>(`/api/v1/admin/credit-assessment/configurations/${id}/archive`, { method: 'POST', body: JSON.stringify({}) });
}

export function fetchAdminApprovalCount() {
  return request<{ count: number }>('/api/v1/admin/loan-approvals/count');
}

export function fetchAdminApplicationCount() {
  return request<{ count: number }>('/api/v1/admin/loan-applications/count');
}

export function fetchCurrentUser() {
  return request<ApiUser>('/api/v1/auth/me');
}

export function fetchModuleAvailability(portal: 'admin' | 'customer') {
  return request<ModuleAvailability[]>(`/api/v1/modules/availability?portal=${portal}`, { suppressAuthExpiryRedirect: true });
}

export function fetchAdminModules() {
  return request<ModuleRecord[]>('/api/v1/admin/modules');
}

export function updateAdminModule(id: number, payload: { admin_enabled?: boolean; customer_enabled?: boolean; operational_status?: string; reason: string; expected_version?: number }) {
  return request<ModuleRecord>(`/api/v1/admin/modules/${id}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export function bulkUpdateAdminModules(moduleIds: number[], operationalStatus: string, reason: string) {
  return request<ModuleRecord[]>('/api/v1/admin/modules/bulk-update', { method: 'POST', body: JSON.stringify({ module_ids: moduleIds, operational_status: operationalStatus, reason }) });
}

export function fetchAdminModuleHistory(id: number) {
  return request<Array<{ id: number; module_id: number; actor_id?: number | null; action: string; previous_configuration: Record<string, unknown>; new_configuration: Record<string, unknown>; reason: string; created_at: string }>>(`/api/v1/admin/modules/${id}/history`);
}

export function createAdminLoanProduct(payload: Record<string, unknown>) {
  return request<LoanProduct>('/api/v1/admin/loan-products', { method: 'POST', body: JSON.stringify(payload) });
}

export function updateAdminLoanProduct(productId: number, payload: Record<string, unknown>) {
  return request<LoanProduct>(`/api/v1/admin/loan-products/${productId}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export function changeAdminLoanProductStatus(productId: number, action: 'publish' | 'activate' | 'deactivate' | 'archive') {
  return request<LoanProduct>(`/api/v1/admin/loan-products/${productId}/${action}`, { method: 'POST', body: JSON.stringify({}) });
}

export function fetchAdminLoanProduct(productId: number) {
  return request<LoanProduct>(`/api/v1/admin/loan-products/${productId}`);
}

export function fetchAdminLoanProductVersions(productId: number) {
  return request<LoanProductVersion[]>(`/api/v1/admin/loan-products/${productId}/versions`);
}

export function fetchAdminLoanProductApplications(productId: number) {
  return request<CustomerLoanApplication[]>(`/api/v1/admin/loan-products/${productId}/applications`);
}

export function fetchAdminOfferLetterTemplates() {
  return request<OfferLetterTemplate[]>('/api/v1/admin/offer-letter-templates');
}

export function fetchAdminOfferLetterTemplate(templateId: number) {
  return request<OfferLetterTemplate>(`/api/v1/admin/offer-letter-templates/${templateId}`);
}

export function createAdminOfferLetterTemplate(payload: { name: string; description: string; assigned_product_id?: number | null; assigned_product_ids?: number[]; default_product_ids?: number[]; content_html: string }) {
  return request<OfferLetterTemplate>('/api/v1/admin/offer-letter-templates', { method: 'POST', body: JSON.stringify(payload) });
}

export function updateAdminOfferLetterTemplate(templateId: number, payload: { name: string; description: string; assigned_product_id?: number | null; assigned_product_ids?: number[]; default_product_ids?: number[]; content_html: string }) {
  return request<OfferLetterTemplate>(`/api/v1/admin/offer-letter-templates/${templateId}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export function duplicateAdminOfferLetterTemplate(templateId: number) {
  return request<OfferLetterTemplate>(`/api/v1/admin/offer-letter-templates/${templateId}/duplicate`, { method: 'POST', body: JSON.stringify({}) });
}

export function publishAdminOfferLetterTemplate(templateId: number) {
  return request<OfferLetterTemplate>(`/api/v1/admin/offer-letter-templates/${templateId}/publish`, { method: 'POST', body: JSON.stringify({}) });
}

export function archiveAdminOfferLetterTemplate(templateId: number) {
  return request<OfferLetterTemplate>(`/api/v1/admin/offer-letter-templates/${templateId}/archive`, { method: 'POST', body: JSON.stringify({}) });
}

export function updateAdminOfferLetterTemplateAssignments(templateId: number, productIds: number[], defaultProductIds: number[]) {
  return request<OfferLetterTemplate>(`/api/v1/admin/offer-letter-templates/${templateId}/assignments`, { method: 'PATCH', body: JSON.stringify({ product_ids: productIds, default_product_ids: defaultProductIds }) });
}

export async function previewAdminOfferLetterTemplate(templateId: number, contentHtml?: string) {
  const csrf = csrfToken();
  const response = await fetch(`${API_URL}/api/v1/admin/offer-letter-templates/${templateId}/preview`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...(csrf ? { 'X-CSRF-Token': decodeURIComponent(csrf) } : {}) },
    body: JSON.stringify(contentHtml === undefined ? {} : { content_html: contentHtml }),
  });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new ApiError(response.status, body?.detail ?? 'The offer-letter preview could not be generated.');
  }
  return response.blob();
}

export function fetchAdminApplication(applicationId: number) {
  return request<CustomerLoanApplication>(`/api/v1/admin/loan-applications/${applicationId}`);
}

export function fetchAdminApplicationHistory(applicationId: number) {
  return request<LoanApplicationStatusHistory[]>(`/api/v1/admin/loan-applications/${applicationId}/history`);
}

export function fetchAdminApplicationCreditAssessment(applicationId: number) {
  return request<CreditAssessment | null>(`/api/v1/admin/loan-applications/${applicationId}/credit-assessment`);
}

export function requestAdminApplicationCorrection(applicationId: number, reason: string) {
  return request<CustomerLoanApplication>(`/api/v1/admin/loan-applications/${applicationId}/request-correction`, { method: 'POST', body: JSON.stringify({ reason, requested_fields: [] }) });
}

export function submitAdminApplicationForApproval(applicationId: number, reason: string) {
  return request<CustomerLoanApplication>(`/api/v1/admin/loan-applications/${applicationId}/submit-for-approval`, { method: 'POST', body: JSON.stringify({ reason }) });
}

export function fetchAdminApplicationOfferLetterTemplates(applicationId: number) {
  return request<AdminOfferLetterTemplateOption[]>(`/api/v1/admin/loan-applications/${applicationId}/offer-letter-templates`);
}

export interface AdminGeneratedOffer extends LoanOffer {
  customer_name: string;
  customer_id?: number | null;
  application_reference?: string | null;
  product_name: string;
}

export function fetchAdminGeneratedOffers(search?: string, status?: string) {
  const params = new URLSearchParams();
  if (search) params.set('search', search);
  if (status) params.set('status_filter', status);
  return request<AdminGeneratedOffer[]>(`/api/v1/admin/offers${params.toString() ? `?${params}` : ''}`);
}

export function withdrawAdminOffer(offerId: number, reason: string) {
  return request<LoanOffer>(`/api/v1/admin/offers/${offerId}/withdraw`, { method: 'POST', body: JSON.stringify({ reason }) });
}

export function reissueAdminOffer(offerId: number, reason: string, offerTemplateId?: number) {
  return request<LoanOffer>(`/api/v1/admin/offers/${offerId}/reissue`, { method: 'POST', body: JSON.stringify({ reason, ...(offerTemplateId ? { offer_template_id: offerTemplateId } : {}) }) });
}

export async function fetchAdminOfferDocument(applicationId: number, accepted = false): Promise<Blob> {
  const response = await fetch(`${API_URL}/api/v1/admin/loan-applications/${applicationId}/offer/${accepted ? 'accepted-document' : 'document'}`, { credentials: 'include' });
  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new ApiError(response.status, body?.detail ?? 'The offer document could not be loaded.');
  }
  return response.blob();
}

export function approveAdminApplication(applicationId: number, reason: string, assessmentReviewed = false, overrideReason?: string) {
  return request<CustomerLoanApplication>(`/api/v1/admin/loan-applications/${applicationId}/approve`, { method: 'POST', body: JSON.stringify({ reason, assessment_reviewed: assessmentReviewed, ...(overrideReason ? { override_reason: overrideReason } : {}) }) });
}

export function rejectAdminApplication(applicationId: number, reason: string) {
  return request<CustomerLoanApplication>(`/api/v1/admin/loan-applications/${applicationId}/reject`, { method: 'POST', body: JSON.stringify({ reason }) });
}

export function proposeAdminApplicationInterestAdjustment(applicationId: number, proposedRate: string, reason: string) {
  return request<CustomerLoanApplication>(`/api/v1/admin/loan-applications/${applicationId}/interest-adjustment`, { method: 'POST', body: JSON.stringify({ proposed_rate: proposedRate, reason }) });
}


export function fetchCustomerApplications() {
  return request<CustomerLoanApplication[]>('/api/v1/customer/loan-applications');
}

export function fetchCustomerApplication(applicationId: number) {
  return request<CustomerLoanApplication>(`/api/v1/customer/loan-applications/${applicationId}`);
}

export function fetchCustomerApplicationDrafts() {
  return request<LoanApplicationDraft[]>('/api/v1/customer/loan-applications/drafts');
}

export function createCustomerApplicationDraft(productId: number | null, data: Record<string, unknown>) {
  return request<LoanApplicationDraft>('/api/v1/customer/loan-applications/drafts', { method: 'POST', body: JSON.stringify({ product_id: productId, data }) });
}

export function updateCustomerApplicationDraft(draftId: number, productId: number | null, data: Record<string, unknown>) {
  return request<LoanApplicationDraft>(`/api/v1/customer/loan-applications/drafts/${draftId}`, { method: 'PATCH', body: JSON.stringify({ product_id: productId, data }) });
}

export function submitCustomerApplicationDraft(draftId: number) {
  return request<CustomerLoanApplication>(`/api/v1/customer/loan-applications/drafts/${draftId}/submit`, { method: 'POST', body: JSON.stringify({}) });
}

export function resubmitCustomerApplication(applicationId: number, reason: string) {
  return request<CustomerLoanApplication>(`/api/v1/customer/loan-applications/${applicationId}/resubmit`, { method: 'POST', body: JSON.stringify({ reason }) });
}

export function submitCustomerApplication(productId: number, purpose: string, amount: string, termDays: string) {
  const days = Number(termDays);
  return request<CustomerLoanApplication>('/api/v1/loan-applications', {
    method: 'POST',
    body: JSON.stringify({ product_id: productId, purpose, amount, term_months: Math.max(1, Math.ceil(days / 30)), term_days: days }),
  });
}

export function withdrawCustomerApplication(applicationId: number, reason: string) {
  return request<CustomerLoanApplication>(`/api/v1/customer/loan-applications/${applicationId}/withdraw`, { method: 'POST', body: JSON.stringify({ reason }) });
}

export function fetchCustomerApplicationHistory(applicationId: number) {
  return request<LoanApplicationStatusHistory[]>(`/api/v1/customer/loan-applications/${applicationId}/history`);
}

export function fetchLoanOffer(applicationId: number) {
  return request<LoanOffer>(`/api/v1/loan-applications/${applicationId}/offer`);
}

export function fetchCustomerOfferLetters() {
  return request<LoanOffer[]>('/api/v1/customer/offer-letters');
}

export interface OfferAcceptancePayload {
  offer_version: number;
  document_sha256: string;
  signature_method: 'typed' | 'drawn';
  typed_signature?: string;
  signature_data?: string;
  declaration_accepted: boolean;
  acceptance_declaration: string;
}

export function acceptLoanOffer(applicationId: number, payload: OfferAcceptancePayload = {} as OfferAcceptancePayload) {
  return request<LoanOffer>(`/api/v1/loan-applications/${applicationId}/accept-offer`, { method: 'POST', body: JSON.stringify(payload) });
}

export function declineLoanOffer(applicationId: number, reason = 'Customer declined the offer') {
  return request<LoanOffer>(`/api/v1/loan-applications/${applicationId}/decline-offer`, { method: 'POST', body: JSON.stringify({ reason }) });
}

async function fetchOfferDocument(applicationId: number, kind: 'document' | 'download' | 'accepted-document' | 'accepted-download'): Promise<Blob> {
  const path = `/api/v1/customer/loan-applications/${applicationId}/offer/${kind}`;
  const response = await fetch(`${API_URL}${path}`, { credentials: 'include' });
  if (!response.ok) {
    if (response.status === 401) window.dispatchEvent(new CustomEvent('atbridge:auth-expired', { detail: { admin: false } }));
    const body = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new ApiError(response.status, body?.detail ?? 'The offer document could not be loaded.');
  }
  return response.blob();
}

export function previewLoanOfferDocument(applicationId: number) {
  return fetchOfferDocument(applicationId, 'document');
}

export function downloadLoanOfferDocument(applicationId: number) {
  return fetchOfferDocument(applicationId, 'download');
}

export function previewAcceptedLoanOfferDocument(applicationId: number) {
  return fetchOfferDocument(applicationId, 'accepted-document');
}

export function downloadAcceptedLoanOfferDocument(applicationId: number) {
  return fetchOfferDocument(applicationId, 'accepted-download');
}

export interface LoanOffer {
  id: number;
  application_id: number;
  version: number;
  offer_template_id?: number | null;
  offer_template_version?: number | null;
  principal: string;
  interest_amount: string;
  total_repayable: string;
  installment_amount: string;
  status: string;
  issued_at: string;
  expires_at?: string | null;
  accepted_at?: string | null;
  offer_reference?: string | null;
  document_available?: boolean;
  document_sha256?: string | null;
  document_generated_at?: string | null;
  document_status?: string | null;
  document_page_count?: number | null;
  acceptance_reference?: string | null;
  acceptance_declaration?: string | null;
  acceptance_signature_method?: string | null;
  acceptance_user_name?: string | null;
  accepted_document_available?: boolean;
}

export function fetchAdminLoans() {
  return request<ApiLoan[]>('/api/v1/loans');
}

export interface AccountingSummary {
  total_posted_journals: number;
  pending_journal_reviews: number;
  total_debit_entries: string;
  total_credit_entries: string;
  unbalanced_exceptions: number;
  reconciliation_exceptions: number;
  open_periods: number;
  last_posting_date?: string | null;
}
export interface LedgerAccount {
  id: number;
  code: string;
  name: string;
  account_type: string;
  parent_id?: number | null;
  description?: string;
  normal_balance: string;
  branch?: string | null;
  posting_allowed: boolean;
  active: boolean;
  debit_total: string;
  credit_total: string;
  balance: string;
}
export interface AccountingJournalLine { id: number; account_id: number; account_code?: string | null; account_name?: string | null; loan_id?: number | null; debit: string; credit: string; }
export interface AccountingJournal { id: number; reference: string; description: string; source_type: string; source_id: string; status: string; posting_date?: string | null; branch?: string | null; created_at: string; posted_at?: string | null; total_debit: string; total_credit: string; lines: AccountingJournalLine[]; }
export interface AccountingMapping { id: number; event_key: string; version: number; debit_account_id: number; credit_account_id: number; status: string; description?: string; approved_by_id?: number | null; created_at?: string; }
export interface AccountingPeriod { id: number; reference: string; year: number; month: number; starts_on: string; ends_on: string; status: string; closed_at?: string | null; }
export interface BankAccount { id: number; reference: string; name: string; bank_name: string; masked_account_number: string; account_type: string; branch?: string | null; ledger_account_id: number; active: boolean; }
export interface BankReconciliationCandidate { id: number; reference: string; amount: string; payment_date?: string | null; exact_reference: boolean; loan_reference?: string | null; customer_reference?: string | null; customer_name?: string | null; confidence?: string; match_score?: number; reasons?: string[]; }
export interface BankReconciliationRow { id: number; date: string; value_date?: string | null; reference?: string | null; description: string; amount: string; status: string; reference_matches?: Array<{ type: string; reference: string }>; candidates: BankReconciliationCandidate[]; confidence: string; }
export interface BankReconciliationResponse { total_imported: number; matched: number; suggested: number; unmatched: number; duplicates: number; transactions: BankReconciliationRow[]; }
export interface AccountingReadinessCheck { key: string; label: string; status: string; detail: string; category?: string; recommended_action?: string; responsible_role?: string; }
export interface AccountingReadiness { ready: boolean; status: string; blocking_count: number; checks: AccountingReadinessCheck[]; }
export interface AccountingIntegrityReport { generated_at: string; posted_journals: number; unbalanced_journals: Array<Record<string, string | number>>; missing_source_transactions: Array<Record<string, string | number>>; potential_duplicate_journals: Array<Record<string, string | number>>; invalid_account_references: Array<Record<string, string | number>>; unposted_financial_events: Array<Record<string, string | number>>; subledger_discrepancies: Array<Record<string, string>>; correction_policy: string; }
export interface AccountingTrialBalanceRow { account_id: number; code: string; name: string; account_type: string; debit_movement: string; credit_movement: string; closing_debit: string; closing_credit: string; normal_balance: string; }
export interface AccountingTrialBalance { status: string; opening_balances_available: boolean; date_from?: string | null; date_to?: string | null; branch?: string | null; rows: AccountingTrialBalanceRow[]; total_debit: string; total_credit: string; }

export function fetchAccountingSummary() { return request<AccountingSummary>('/api/v1/admin/accounting/summary'); }
export function fetchAccountingReadiness() { return request<AccountingReadiness>('/api/v1/admin/accounting/readiness'); }
export function fetchAccountingIntegrity() { return request<AccountingIntegrityReport>('/api/v1/admin/accounting/integrity'); }
export function fetchAccountingTrialBalance(params: { date_from?: string; date_to?: string; branch?: string } = {}) { const query = new URLSearchParams(); Object.entries(params).forEach(([key, value]) => { if (value) query.set(key, value); }); return request<AccountingTrialBalance>(`/api/v1/admin/accounting/trial-balance${query.toString() ? `?${query}` : ''}`); }
export function fetchAccountingAccounts() { return request<LedgerAccount[]>('/api/v1/admin/accounting/accounts'); }
export function fetchAccountingJournals() { return request<AccountingJournal[]>('/api/v1/admin/accounting/journals'); }
export function fetchAccountingMappings() { return request<AccountingMapping[]>('/api/v1/admin/accounting/mappings'); }
export function fetchAccountingPeriods() { return request<AccountingPeriod[]>('/api/v1/admin/accounting/periods'); }
export function fetchAccountingBankAccounts() { return request<BankAccount[]>('/api/v1/admin/accounting/bank-accounts'); }
export function fetchAccountingReconciliation() { return request<BankReconciliationResponse>('/api/v1/admin/accounting/reconciliation'); }
export function createAccountingAccount(payload: { code: string; name: string; account_type: string; parent_id?: number | null; description?: string; normal_balance?: string; branch?: string | null; posting_allowed?: boolean }) { return request<LedgerAccount>('/api/v1/admin/accounting/accounts', { method: 'POST', body: JSON.stringify(payload) }); }
export function reviewAccountingReconciliation(id: number, payload: { action: 'match' | 'reject'; source_id?: string; notes?: string }) { return request<{ id: number; status: string }>(`/api/v1/admin/accounting/reconciliation/${id}/review`, { method: 'POST', body: JSON.stringify(payload) }); }

export function fetchAdminSettlementSummary() {
  return request<SettlementSummary>('/api/v1/admin/settled-loans/summary');
}

export function fetchAdminSettlements(filters: { q?: string; settlement_type?: string; status_filter?: string; date_from?: string; date_to?: string; skip?: number; limit?: number } = {}) {
  const params = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => { if (value !== undefined && value !== '') params.set(key, String(value)); });
  return request<{ items: SettlementRow[]; total: number; summary: SettlementSummary }>(`/api/v1/admin/settled-loans${params.toString() ? `?${params.toString()}` : ''}`);
}

export function fetchAdminSettlement(id: number) {
  return request<SettlementDetail>(`/api/v1/admin/settled-loans/${id}`);
}

export function fetchAdminSettlementRequests(status?: string) {
  return request<SettlementRequest[]>(`/api/v1/admin/settled-loans/requests${status ? `?status_filter=${encodeURIComponent(status)}` : ''}`);
}

export function reconcileAdminSettlements() {
  return request<{ assessed: number; finalized: number }>('/api/v1/admin/settled-loans/reconcile', { method: 'POST', body: JSON.stringify({}) });
}

export function createSettlementRequest(payload: { loan_id: number; proposed_settlement_date: string; reason: string }) {
  return request<SettlementRequest>('/api/v1/admin/settled-loans/requests', { method: 'POST', body: JSON.stringify(payload) });
}

export function fetchCustomerSettledLoans() {
  return request<SettlementRow[]>('/api/v1/customer/settled-loans');
}

export function fetchCustomerSettlement(id: number) {
  return request<SettlementDetail>(`/api/v1/customer/settled-loans/${id}`);
}

export function createCustomerSettlementRequest(payload: { loan_id: number; proposed_settlement_date: string; reason: string }) {
  return request<SettlementRequest>('/api/v1/customer/settlement-requests', { method: 'POST', body: JSON.stringify(payload) });
}

async function downloadSettlementFile(path: string) {
  const response = await fetch(`${API_URL}${path}`, { credentials: 'include' });
  if (!response.ok) throw new ApiError(response.status, 'Unable to download settlement statement');
  return response.blob();
}

export function downloadAdminSettlementStatement(id: number) { return downloadSettlementFile(`/api/v1/admin/settled-loans/${id}/statement`); }
export function downloadCustomerSettlementStatement(id: number) { return downloadSettlementFile(`/api/v1/customer/settled-loans/${id}/statement`); }

export function disburseAdminApplication(applicationId: number, idempotencyKey: string) {
  return request<ApiLoan>(`/api/v1/admin/loan-applications/${applicationId}/disburse`, { method: 'POST', body: JSON.stringify({ idempotency_key: idempotencyKey }) });
}

export function fetchCustomerLoans() {
  return request<ApiLoan[]>('/api/v1/loans');
}

export function fetchCustomerDashboard() {
  return request<CustomerDashboard>('/api/v1/customers/me/dashboard');
}

export function submitLoanApplication(productId: number, purpose: string, amount: number, termMonths: number) {
  return request('/api/v1/loan-applications', { method: 'POST', body: JSON.stringify({ product_id: productId, purpose, amount: amount.toFixed(2), term_months: termMonths }) });
}

export function recordRepayment(loanId: number, amount: string, idempotencyKey: string) {
  return request(`/api/v1/loans/${loanId}/repayments`, { method: 'POST', body: JSON.stringify({ amount, idempotency_key: idempotencyKey }) });
}

export interface RepaymentDashboardRow {
  id: number;
  loan_id: number;
  reference: string;
  idempotency_key: string;
  amount: string;
  interest_allocated: string;
  principal_allocated: string;
  fee_allocated?: string;
  penalty_allocated?: string;
  unallocated_amount?: string;
  payment_method?: string;
  payment_date?: string | null;
  transaction_reference?: string | null;
  verification_status?: string;
  receipt_reference?: string | null;
  status: string;
  received_at: string;
  customer_name: string;
  customer_reference?: string | null;
  loan_reference: string;
  product_name: string;
}

export interface RepaymentDashboard {
  expected_today: string;
  confirmed_today: string;
  shortfall_today: string;
  expected_week: string;
  expected_month: string;
  total_received: string;
  principal_outstanding: string;
  interest_outstanding: string;
  portfolio_outstanding: string;
  overdue_amount: string;
  pending_verification: number;
  partial_installments: number;
  unremitted_collections: string;
  repayments: RepaymentDashboardRow[];
}

export interface RepaymentLoanSearchResult {
  loan_id: number;
  loan_reference: string;
  customer_id: number;
  customer_name: string;
  customer_reference?: string | null;
  product_name: string;
  status: string;
  principal: string;
  total_repayable: string;
  principal_outstanding: string;
  interest_outstanding: string;
  outstanding_balance: string;
  next_repayment_date?: string | null;
  next_repayment_amount: string;
  overdue_amount: string;
}

export interface RepaymentDetail {
  loan: ApiLoan;
  customer: { id: number; name: string; email?: string | null; phone?: string | null; reference?: string | null };
  product: { id: number; name: string };
  repayments: RepaymentDashboardRow[];
  allocations: Array<{ installment_id?: number | null; installment_number?: number | null; principal_amount: string; interest_amount: string; fee_amount: string; penalty_amount: string }>;
  unapplied_credit: string;
  overdue_amount: string;
}

export function fetchRepaymentDashboard() { return request<RepaymentDashboard>('/api/v1/admin/repayments/dashboard'); }
export function searchRepaymentLoans(query: string) { return request<RepaymentLoanSearchResult[]>(`/api/v1/admin/repayments/loans/search?q=${encodeURIComponent(query)}`); }
export function recordAdminRepayment(payload: { loan_id: number; amount: string; payment_method: string; payment_date: string; transaction_reference?: string; branch?: string; collection_agent_id?: number; narration?: string; idempotency_key: string }) { return request<RepaymentDashboardRow>('/api/v1/admin/repayments', { method: 'POST', body: JSON.stringify(payload) }); }
export function verifyAdminRepayment(id: number, action: 'confirm' | 'reject', reason: string) { return request<RepaymentDashboardRow>(`/api/v1/admin/repayments/${id}/verify`, { method: 'POST', body: JSON.stringify({ action, reason }) }); }
export function reverseAdminRepayment(id: number, reason: string) { return request<RepaymentDashboardRow>(`/api/v1/admin/repayments/${id}/reverse`, { method: 'POST', body: JSON.stringify({ reason }) }); }
export function fetchRepaymentDetails(loanId: number) { return request<RepaymentDetail>(`/api/v1/admin/loans/${loanId}/repayment-details`); }
export async function downloadRepaymentReceipt(id: number) { const response = await fetch(`${API_URL}/api/v1/admin/repayments/${id}/receipt`, { credentials: 'include' }); if (!response.ok) throw new ApiError(response.status, 'Unable to download receipt'); return response.blob(); }

export interface RepaymentImportBatch { id: number; reference: string; filename: string; file_type?: string; branch?: string | null; status: string; total_rows: number; valid_rows: number; invalid_rows: number; duplicate_rows: number; posted_rows: number; total_amount: string; valid_amount: string; uploaded_by?: string; created_at?: string; errors?: Array<{ row_number: number; loan_reference?: string; message: string }>; rows?: Array<Record<string, unknown>>; }
export interface CollectionAgent { id: number; name: string; email: string; phone?: string | null; active: boolean; agent_reference?: string | null; branch?: string | null; authorized_branches?: string[]; supervisor_id?: number | null; assigned_loans: number; confirmed_collections: string; verified_remittances: string; unremitted: string; }
export interface CollectionAssignment { id: number; agent_id: number; agent_name: string; customer_name?: string | null; loan_id?: number | null; loan_reference?: string | null; branch?: string | null; collection_area?: string | null; expected_amount: string; status: string; assigned_at: string; }
export interface CollectionDashboard { date: string; assigned_customers: number; assigned_loans: number; expected_today: string; actual_today: string; outstanding_today: string; pending_verifications: number; collections_this_week: string; collections_this_month: string; unremitted_funds: string; pending_remittances: number; verified_remittances: string; performance_percent: string; }
export interface AssignedCollectionCustomer { assignment_id: number; customer_id: number; customer_name: string; customer_reference: string; phone?: string | null; loan_id?: number; loan_reference?: string | null; loan_product?: string | null; repayment_frequency?: string | null; outstanding_balance: string; next_repayment_date?: string | null; amount_due: string; overdue_amount: string; collection_status: string; branch?: string | null; }
export interface CollectionHistoryRow { id: number; reference: string; customer_name: string; loan_reference?: string | null; amount: string; payment_method: string; payment_date: string; status: string; verification_status: string; receipt_reference?: string | null; }

export function downloadRepaymentImportTemplate() { return fetch(`${API_URL}/api/v1/admin/repayments/import-template`, { credentials: 'include' }).then(async (response) => { if (!response.ok) throw new ApiError(response.status, 'Unable to download import template'); return response.blob(); }); }
export function previewRepaymentImport(file: File) { const body = new FormData(); body.append('file', file); return request<RepaymentImportBatch & { rows: Array<Record<string, unknown>> }>('/api/v1/admin/repayments/imports/preview', { method: 'POST', body }); }
export function createRepaymentImport(file: File, branch?: string) { const body = new FormData(); body.append('file', file); if (branch) body.append('branch', branch); return request<RepaymentImportBatch>('/api/v1/admin/repayments/imports', { method: 'POST', body }); }
export function fetchRepaymentImports() { return request<RepaymentImportBatch[]>('/api/v1/admin/repayments/imports'); }
export function fetchRepaymentImport(id: number) { return request<RepaymentImportBatch>(`/api/v1/admin/repayments/imports/${id}`); }
export function postRepaymentImport(id: number) { return request<RepaymentImportBatch>(`/api/v1/admin/repayments/imports/${id}/post`, { method: 'POST', body: JSON.stringify({}) }); }
export function fetchCollectionAgents() { return request<CollectionAgent[]>('/api/v1/admin/repayments/collection-agents'); }
export function fetchDailyCollections(collectionDate?: string) { return request<{ date: string; expected_total: string; actual_total: string; collections: Array<Record<string, string | number>> }>(`/api/v1/admin/repayments/daily-collections${collectionDate ? `?collection_date=${encodeURIComponent(collectionDate)}` : ''}`); }
export function createCollectionAgent(payload: Record<string, unknown>) { return request<CollectionAgent>('/api/v1/admin/repayments/collection-agents', { method: 'POST', body: JSON.stringify(payload) }); }
export function fetchCollectionAssignments() { return request<CollectionAssignment[]>('/api/v1/admin/repayments/assignments'); }
export function createCollectionAssignment(payload: Record<string, unknown>) { return request('/api/v1/admin/repayments/assignments', { method: 'POST', body: JSON.stringify(payload) }); }
export function fetchAgentRemittances() { return request<Array<Record<string, string | number>>>('/api/v1/admin/repayments/agent-remittances'); }
export function createAgentRemittance(payload: Record<string, unknown>) { return request('/api/v1/admin/repayments/agent-remittances', { method: 'POST', body: JSON.stringify(payload) }); }
export function verifyAgentRemittance(id: number, action = 'verify') { return request(`/api/v1/admin/repayments/agent-remittances/${id}/verify`, { method: 'POST', body: JSON.stringify({ action }) }); }
export function fetchEmployerRemittances() { return request<Array<Record<string, string | number>>>('/api/v1/admin/repayments/employer-remittances'); }
export function createEmployerRemittance(payload: Record<string, unknown>) { return request('/api/v1/admin/repayments/employer-remittances', { method: 'POST', body: JSON.stringify(payload) }); }
export function fetchRepaymentReconciliation() { return request<{ total_recorded: string; total_reconciled: string; unreconciled: string; records: Array<Record<string, string | number>> }>('/api/v1/admin/repayments/reconciliation'); }
export function createRepaymentReconciliation(payload: Record<string, unknown>) { return request('/api/v1/admin/repayments/reconciliation', { method: 'POST', body: JSON.stringify(payload) }); }
export function fetchCollectionReport() { return request<{ count: number; total: string; principal: string; interest: string; by_payment_method: Record<string, string> }>('/api/v1/admin/repayments/reports/collections'); }
export function fetchRepaymentSettings() { return request<Record<string, unknown>>('/api/v1/admin/repayments/settings'); }
export function updateRepaymentSettings(payload: Record<string, unknown>) { return request<Record<string, unknown>>('/api/v1/admin/repayments/settings', { method: 'PUT', body: JSON.stringify(payload) }); }

export interface RecoveryCaseRow {
  id: number;
  reference: string;
  loan_id: number;
  loan_reference: string;
  customer_id: number;
  customer_name: string;
  customer_reference?: string | null;
  phone?: string | null;
  product_name: string;
  branch?: string | null;
  overdue_amount: string;
  days_overdue: number;
  earliest_due_date: string;
  overdue_installments: Array<{ number: number; due_date: string; amount: string; status: string }>;
  outstanding_balance: string;
  status: string;
  assigned_officer?: { id: number; name: string } | null;
  opened_at?: string | null;
}
export interface RecoverySummary { overdue_loans: number; overdue_amount: string; active_cases: number; promises_to_pay: number; recovered_this_month: string; recovery_rate: string; aging: Record<string, number>; as_of: string; recovery_rate_definition?: string; }
export interface RecoveryQueueResponse { items: RecoveryCaseRow[]; total: number; summary: RecoverySummary; }
export interface RecoveryCaseDetail extends RecoveryCaseRow { installments: Array<Record<string, unknown>>; activities: Array<{ id: number; activity_type: string; outcome?: string | null; remarks: string; next_follow_up_date?: string | null; created_at: string }>; promises: Array<{ id: number; promised_amount: string; promised_date: string; status: string; remarks: string; created_at: string }>; }
export function fetchLoanRecovery(params: { q?: string; status?: string; branch?: string; aging?: string; skip?: number; limit?: number; signal?: AbortSignal } = {}) { const query = new URLSearchParams(); if (params.q) query.set('q', params.q); if (params.status) query.set('status_filter', params.status); if (params.branch) query.set('branch', params.branch); if (params.aging) query.set('aging', params.aging); if (params.skip !== undefined) query.set('skip', String(params.skip)); if (params.limit !== undefined) query.set('limit', String(params.limit)); return request<RecoveryQueueResponse>(`/api/v1/admin/loan-recovery${query.toString() ? `?${query}` : ''}`, { cache: 'no-store', signal: params.signal }); }
export function fetchLoanRecoveryCase(id: number) { return request<RecoveryCaseDetail>(`/api/v1/admin/loan-recovery/${id}`); }
export function addLoanRecoveryActivity(id: number, payload: { activity_type: string; outcome?: string; remarks: string; next_follow_up_date?: string }) { return request<RecoveryCaseDetail>(`/api/v1/admin/loan-recovery/${id}/activities`, { method: 'POST', body: JSON.stringify(payload) }); }
export function addLoanRecoveryPromise(id: number, payload: { promised_amount: string; promised_date: string; remarks: string }) { return request<RecoveryCaseDetail>(`/api/v1/admin/loan-recovery/${id}/promises`, { method: 'POST', body: JSON.stringify(payload) }); }
export interface AdminRole { id: number; code: string; name: string; description: string; permission_ids: number[]; is_active: boolean; is_system: boolean; created_at?: string; }
export interface AdminStaffDetail { user: ApiUser; profile?: { staff_reference: string; branch?: string | null; job_designation?: string | null; employment_status: string } | null; roles: AdminRole[]; }
export interface AdminAdministratorList { items: AdminStaffDetail[]; total: number; stats: { total: number; active: number; inactive: number; suspended: number }; }
export function fetchAdminStaff() { return request<AdminStaffDetail[]>('/api/v1/admin/staff'); }
export interface EmailProviderStatus { code: string; name: string; proposed_role: string; configured: boolean; enabled: boolean; primary: boolean; priority: number; status: string; last_error?: string | null; last_success_at?: string | null; last_checked_at?: string | null; }
export interface EmailProvidersResponse { providers: EmailProviderStatus[]; active_provider?: string | null; sandbox: boolean; }
export function fetchEmailProviders() { return request<EmailProvidersResponse>('/api/v1/admin/email/providers', { cache: 'no-store' }); }
export function updateEmailProviders(providers: Array<Pick<EmailProviderStatus, 'code' | 'enabled' | 'priority' | 'primary'>>) { return request<EmailProvidersResponse>('/api/v1/admin/email/providers', { method: 'PUT', body: JSON.stringify({ providers }) }); }
export function sendEmailTest(email: string, provider_code?: string) { return request<{ status: string; provider?: string | null; message_id?: string | null; error?: string | null }>('/api/v1/admin/email/test', { method: 'POST', body: JSON.stringify({ email, provider_code }) }); }
export function fetchAdminRoles() { return request<AdminRole[]>('/api/v1/admin/roles'); }
export function fetchAdminPermissions() { return request<Array<{ id: number; code: string; name: string; module: string }>>('/api/v1/admin/permissions'); }
export function updateAdminRolePermissions(roleId: number, role: AdminRole, permissionIds: number[]) { return request<AdminRole>(`/api/v1/admin/roles/${roleId}/permissions`, { method: 'PUT', body: JSON.stringify({ code: role.code, name: role.name, description: role.description, permission_ids: permissionIds }) }); }
export function fetchAdministrators(params: { q?: string; role?: string; branch?: string; status?: string; skip?: number; limit?: number } = {}) {
  const query = new URLSearchParams();
  if (params.q) query.set('q', params.q);
  if (params.role) query.set('role', params.role);
  if (params.branch) query.set('branch', params.branch);
  if (params.status) query.set('status_filter', params.status);
  if (params.skip !== undefined) query.set('skip', String(params.skip));
  if (params.limit !== undefined) query.set('limit', String(params.limit));
  return request<AdminAdministratorList>(`/api/v1/admin/administrators${query.toString() ? `?${query}` : ''}`, { cache: 'no-store' });
}
export function createAdministrator(payload: { full_name: string; phone: string; email: string; password: string; role_ids: number[]; branch?: string }) { return request<AdminStaffDetail>('/api/v1/admin/administrators', { method: 'POST', body: JSON.stringify(payload) }); }
export function assignAdminStaffRoles(staffId: number, roleIds: number[]) { return request<AdminStaffDetail>(`/api/v1/admin/staff/${staffId}/roles`, { method: 'PATCH', body: JSON.stringify({ role_ids: roleIds }) }); }
export function updateAdministratorStatus(userId: number, isActive: boolean, reason: string) { return request<ApiUser>(`/api/v1/admin/users/${userId}/status`, { method: 'PATCH', body: JSON.stringify({ is_active: isActive, reason }) }); }
export function setAdministratorStatus(userId: number, status: 'active' | 'inactive' | 'suspended', reason: string) { return request<ApiUser>(`/api/v1/admin/administrators/${userId}/status`, { method: 'PATCH', body: JSON.stringify({ status, reason }) }); }
export function resetAdministratorPassword(userId: number, password: string) { return request<ApiUser>(`/api/v1/admin/administrators/${userId}/reset-password`, { method: 'POST', body: JSON.stringify({ password }) }); }
export function fetchAdministratorActivity(userId: number) { return request<Array<{ id: number; action: string; entity_type: string; entity_id?: string | null; details: string; created_at: string }>>(`/api/v1/admin/administrators/${userId}/activity`); }
export function fetchEligibleCollectionStaff() { return request<Array<{ id: number; name: string; email: string; phone?: string | null; role: string }>>('/api/v1/admin/collections/eligible-staff'); }
export function fetchCollectionDashboard(collectionDate?: string) { return request<CollectionDashboard>(`/api/v1/admin/collections/dashboard${collectionDate ? `?collection_date=${encodeURIComponent(collectionDate)}` : ''}`); }
export function fetchAssignedCollectionCustomers() { return request<AssignedCollectionCustomer[]>('/api/v1/admin/collections/assigned-customers'); }
export function fetchCollectionHistory() { return request<CollectionHistoryRow[]>('/api/v1/admin/collections/history'); }
export function fetchCollectionReceipts() { return request<Array<{ id: number; reference: string; receipt_reference?: string | null; amount: string; payment_date: string; status: string; loan_id: number }>>('/api/v1/admin/collections/receipts'); }

export function saveThemeConfiguration(payload: { name: string; light: Record<string, string>; dark: Record<string, string>; published: boolean }) {
  return request('/api/v1/admin/theme', { method: 'POST', body: JSON.stringify(payload) });
}

export function fetchAdminDashboard() {
  return request<AdminDashboardMetrics>('/api/v1/admin/dashboard');
}

export function fetchAdminThriftDashboard() { return request<ThriftDashboard>('/api/v1/admin/thrift/dashboard', { cache: 'no-store' }); }
export function fetchAdminThriftPackages() { return request<ThriftPackage[]>('/api/v1/admin/thrift/packages', { cache: 'no-store' }); }
export function createAdminThriftPackage(payload: Record<string, unknown>) { return request<ThriftPackage>('/api/v1/admin/thrift/packages', { method: 'POST', body: JSON.stringify(payload) }); }
export function publishAdminThriftPackage(id: number) { return request<ThriftPackage>(`/api/v1/admin/thrift/packages/${id}/publish`, { method: 'POST' }); }
export function fetchAdminThriftGroups() { return request<ThriftGroup[]>('/api/v1/admin/thrift/groups', { cache: 'no-store' }); }
export function allocateAdminThriftGroup(id: number) { return request<{ group: ThriftGroup }>(`/api/v1/admin/thrift/groups/${id}/allocate`, { method: 'POST' }); }
export function fetchAdminThriftAccounts(search = '') { return request<ThriftAccount[]>(`/api/v1/admin/thrift/accounts${search ? `?search=${encodeURIComponent(search)}` : ''}`, { cache: 'no-store' }); }
export function fetchAdminThriftContributions(pendingOnly = false) { return request<ThriftContribution[]>(`/api/v1/admin/thrift/contributions${pendingOnly ? '?pending_only=true' : ''}`, { cache: 'no-store' }); }
export function verifyAdminThriftContribution(id: number) { return request<ThriftContribution>(`/api/v1/admin/thrift/contributions/${id}/verify`, { method: 'POST' }); }
export function fetchAdminThriftPayouts() { return request<ThriftPayout[]>('/api/v1/admin/thrift/payouts', { cache: 'no-store' }); }
export function fetchCustomerThriftPackages() { return request<ThriftPackage[]>('/api/v1/customer/thrift/packages', { cache: 'no-store' }); }
export function fetchCustomerThriftAccounts() { return request<ThriftAccount[]>('/api/v1/customer/thrift/accounts', { cache: 'no-store' }); }
export function fetchCustomerThriftAccount(accountId: number) { return request<ThriftAccountDetail>(`/api/v1/customer/thrift/accounts/${accountId}`, { cache: 'no-store' }); }
export function enrolCustomerThrift(payload: { package_id: number; contribution_amount?: string; start_date?: string; group_id?: number; accept_terms: boolean }) { return request<ThriftAccount>('/api/v1/customer/thrift/enrol', { method: 'POST', body: JSON.stringify(payload) }); }
export function submitCustomerThriftContribution(payload: { account_id: number; amount: string; payment_date?: string; payment_method: 'cash' | 'transfer' | 'card' | 'direct_debit' | 'wallet'; idempotency_key: string; transaction_reference?: string; supporting_evidence?: string; notes?: string }) { return request<ThriftContribution>('/api/v1/customer/thrift/contributions', { method: 'POST', body: JSON.stringify(payload) }); }

export interface PropertyMedia { id: number; property_id?: number; media_type: 'image' | 'video' | 'panorama' | 'rotation' | 'floor_plan'; category: string; url: string; title: string; caption?: string; alt_text?: string; is_cover: boolean; sort_order: number; is_enabled?: boolean; }
export interface PropertyFinancingOption { id: number; property_id?: number; loan_product_id: number; product_name: string; minimum_deposit: string; maximum_financing?: string | null; minimum_term_months?: number | null; maximum_term_months?: number | null; required_documents: string[]; active?: boolean; }
export interface PropertyRecord { id: number; reference: string; title: string; description: string; category: string; status: string; location: string; city: string; state: string; price: string; deposit_percent: string; duration_months: number; image_url: string; media?: PropertyMedia[]; financing_options?: PropertyFinancingOption[]; }
export interface PropertyPurchase { id: number; reference: string; status: string; purchase_model: string; agreed_price: string; initial_deposit: string; verified_paid: string; financing_funded?: string; loan_application_id?: number | null; awaiting_verification?: string; outstanding: string; progress_percent?: number; property?: PropertyRecord | null; payments: Array<{ id: number; reference: string; amount: string; status: string; payment_method: string; payment_date?: string; receipt_reference?: string | null; rejection_reason?: string | null; created_at: string }>; schedule?: Array<{ id: number; installment_number: number; due_date: string; amount: string; status: string }>; documents?: Array<{ id: number; name: string; document_type: string; status: string; customer_visible: boolean; issued_at?: string | null }>; handover?: { status: string; checklist: Record<string, boolean>; notes: string; completed_at?: string | null } | null; }
export interface PropertyDocumentRecord { id: number; name: string; document_type: string; status: string; customer_visible: boolean; issued_at?: string | null; }
export interface PropertyDashboard { total_properties: number; available: number; reserved: number; payment_in_progress: number; fully_paid: number; sold: number; active_purchases?: number; financing_applications?: number; financed_purchases?: number; pending_handovers?: number; pending_documents?: number; total_payments_received: string; outstanding_payments: string; pending_verification: number; }
export function fetchAdminPropertyDashboard() { return request<PropertyDashboard>('/api/v1/admin/properties/dashboard', { cache: 'no-store' }); }
export function fetchAdminProperties() { return request<PropertyRecord[]>('/api/v1/admin/properties', { cache: 'no-store' }); }
export function createAdminProperty(payload: Record<string, unknown>) { return request<PropertyRecord>('/api/v1/admin/properties', { method: 'POST', body: JSON.stringify(payload) }); }
export function updateAdminProperty(id: number, payload: Record<string, unknown>) { return request<PropertyRecord>(`/api/v1/admin/properties/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function fetchAdminPropertyMedia(propertyId: number) { return request<PropertyMedia[]>(`/api/v1/admin/properties/${propertyId}/media`, { cache: 'no-store' }); }
export function uploadAdminPropertyMedia(propertyId: number, file: File, metadata: { category: string; media_type: string; title?: string; caption?: string; alt_text?: string; is_cover?: boolean; sort_order?: number }) { const form = new FormData(); form.append('file', file); Object.entries(metadata).forEach(([key, value]) => { if (value !== undefined) form.append(key, String(value)); }); return request<PropertyMedia>(`/api/v1/admin/properties/${propertyId}/media/upload`, { method: 'POST', body: form }); }
export function updateAdminPropertyMedia(id: number, payload: Partial<PropertyMedia>) { return request<PropertyMedia>(`/api/v1/admin/property-media/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function deleteAdminPropertyMedia(id: number) { return request<void>(`/api/v1/admin/property-media/${id}`, { method: 'DELETE' }); }
export function fetchAdminPropertyReports() { return request<Record<string, unknown>>('/api/v1/admin/properties/reports', { cache: 'no-store' }); }
export function fetchAdminPropertyFinancingOptions(propertyId: number) { return request<PropertyFinancingOption[]>(`/api/v1/admin/properties/${propertyId}/financing-options`, { cache: 'no-store' }); }
export function configureAdminPropertyFinancing(propertyId: number, payload: Record<string, unknown>) { return request<PropertyFinancingOption>(`/api/v1/admin/properties/${propertyId}/financing-options`, { method: 'POST', body: JSON.stringify(payload) }); }
export function verifyAdminProperty(id: number) { return request<PropertyRecord>(`/api/v1/admin/properties/${id}/verify`, { method: 'PATCH', body: JSON.stringify({}) }); }
export function publishAdminProperty(id: number) { return request<PropertyRecord>(`/api/v1/admin/properties/${id}/publish`, { method: 'PATCH' }); }
export function fetchCustomerProperties() { return request<PropertyRecord[]>('/api/v1/customer/properties', { cache: 'no-store' }); }
export function fetchCustomerProperty(id: number) { return request<PropertyRecord>(`/api/v1/customer/properties/${id}`, { cache: 'no-store' }); }
export function submitPropertyApplication(id: number, payload: { purchase_model: string; initial_deposit: string; notes?: string }) { return request<{ id: number; reference: string; status: string }>(`/api/v1/customer/properties/${id}/applications`, { method: 'POST', body: JSON.stringify(payload) }); }
export function submitPropertyFinancingApplication(id: number, payload: { loan_product_id: number; initial_deposit: string; term_months: number; notes?: string }) { return request<{ id: number; reference: string; status: string; loan_application_id: number; loan_application_reference: string; requested_financing: string }>(`/api/v1/customer/properties/${id}/financing-application`, { method: 'POST', body: JSON.stringify(payload) }); }
export function fetchCustomerPropertyPurchases() { return request<PropertyPurchase[]>('/api/v1/customer/property-purchases', { cache: 'no-store' }); }
export function submitPropertyPayment(id: number, payload: { amount: string; payment_method: string; transaction_reference?: string; evidence_url?: string }) { return request(`/api/v1/customer/property-purchases/${id}/payments`, { method: 'POST', body: JSON.stringify(payload) }); }
export function fetchAdminPropertyApplications() { return request<Array<{ id: number; reference: string; property_id: number; customer_id: number; purchase_model: string; proposed_price: string; initial_deposit: string; status: string; notes: string; created_at: string }>>('/api/v1/admin/property-applications', { cache: 'no-store' }); }
export function approveAdminPropertyApplication(id: number) { return request<PropertyPurchase>(`/api/v1/admin/property-applications/${id}/approve`, { method: 'PATCH' }); }
export function rejectAdminPropertyApplication(id: number, reason: string) { return request(`/api/v1/admin/property-applications/${id}/reject`, { method: 'PATCH', body: JSON.stringify({ reason }) }); }
export function fetchAdminPropertyPurchases() { return request<PropertyPurchase[]>('/api/v1/admin/property-purchases', { cache: 'no-store' }); }
export function fetchAdminPropertyPayments() { return request<Array<{ id: number; reference: string; purchase_id: number; amount: string; status: string; payment_method: string; transaction_reference?: string | null; payment_date?: string; created_at: string }>>('/api/v1/admin/property-payments', { cache: 'no-store' }); }
export function verifyAdminPropertyPayment(id: number) { return request<PropertyPurchase>(`/api/v1/admin/property-payments/${id}/verify`, { method: 'PATCH' }); }
export function rejectAdminPropertyPayment(id: number, reason: string) { return request(`/api/v1/admin/property-payments/${id}/reject`, { method: 'PATCH', body: JSON.stringify({ reason }) }); }
export function createAdminPropertyDocument(purchaseId: number, payload: { name: string; document_type: string; url?: string }) { return request<PropertyDocumentRecord>(`/api/v1/admin/property-purchases/${purchaseId}/documents`, { method: 'POST', body: JSON.stringify(payload) }); }
export function issueAdminPropertyDocument(id: number) { return request<PropertyDocumentRecord>(`/api/v1/admin/property-documents/${id}/issue`, { method: 'PATCH' }); }
export function completeAdminPropertyHandover(purchaseId: number, checklist: Record<string, boolean>, notes = '') { return request<PropertyPurchase>(`/api/v1/admin/property-purchases/${purchaseId}/handover/complete`, { method: 'POST', body: JSON.stringify({ checklist, notes }) }); }
export function finaliseAdminPropertySale(purchaseId: number) { return request<PropertyPurchase>(`/api/v1/admin/property-purchases/${purchaseId}/finalise`, { method: 'POST' }); }
export async function downloadCustomerPropertyReceipt(paymentId: number): Promise<Blob> { const response = await fetch(`${API_URL}/api/v1/customer/property-payments/${paymentId}/receipt`, { credentials: 'include' }); if (!response.ok) throw new ApiError(response.status, 'Receipt is unavailable until payment verification'); return response.blob(); }
export async function downloadCustomerPropertyStatement(purchaseId: number): Promise<Blob> { const response = await fetch(`${API_URL}/api/v1/customer/property-purchases/${purchaseId}/statement`, { credentials: 'include' }); if (!response.ok) throw new ApiError(response.status, 'Statement is unavailable'); return response.blob(); }

export interface CommunicationRule {
  id: number;
  code: string;
  name: string;
  description: string;
  kind: string;
  enabled: boolean;
  days_offset: number;
  repeat_interval_days: number;
  send_time: string;
  timezone: string;
  channels: string[];
  template_code: string;
  live_outbound_enabled: boolean;
  updated_at?: string;
}

export interface CommunicationDashboard {
  upcoming_count: number;
  overdue_count: number;
  paid_count: number;
  total_obligations: number;
  upcoming: Array<Record<string, string | number>>;
  overdue: Array<Record<string, string | number>>;
  categories: Record<string, number>;
  automation: {
    status: string;
    automation_enabled: boolean;
    emergency_paused: boolean;
    scheduler_status: string;
    worker_status: string;
    last_heartbeat_at?: string | null;
    last_successful_evaluation_at?: string | null;
    last_job_processed_at?: string | null;
    next_evaluation_at?: string | null;
    pending_job_count: number;
    failed_job_count: number;
    messages_sent_today: number;
    messages_delivered_today: number;
    messages_suppressed_today: number;
    business_timezone: string;
    last_error?: string | null;
    providers?: Array<{ code: string; name: string; configured: boolean; enabled: boolean; status: string; last_error?: string | null; last_success_at?: string | null }>;
  };
}

export function fetchCommunicationDashboard() { return request<CommunicationDashboard>('/api/v1/admin/communication/dashboard', { cache: 'no-store' }); }
export function fetchCommunicationRules() { return request<CommunicationRule[]>('/api/v1/admin/communication/rules', { cache: 'no-store' }); }
export function updateCommunicationRule(id: number, payload: Partial<Pick<CommunicationRule, 'enabled' | 'days_offset' | 'repeat_interval_days' | 'send_time' | 'timezone' | 'channels' | 'live_outbound_enabled'>>) { return request<CommunicationRule>(`/api/v1/admin/communication/rules/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function fetchCommunicationHistory() { return request<Array<Record<string, unknown>>>('/api/v1/admin/communication/history', { cache: 'no-store' }); }
export function updateCommunicationAutomation(payload: { automation_enabled?: boolean; emergency_paused?: boolean }) { return request<Record<string, unknown>>('/api/v1/admin/communication/automation', { method: 'PATCH', body: JSON.stringify(payload) }); }
export function fetchCommunicationSpecialDays() { return request<Array<{ id: number; code: string; name: string; occasion_date: string; send_time: string; timezone: string; template_code: string; channels: string[]; recurrence: string; enabled: boolean }>>('/api/v1/admin/communication/special-days', { cache: 'no-store' }); }
export function createCommunicationSpecialDay(payload: { code: string; name: string; occasion_date: string; send_time?: string; timezone?: string; template_code?: string; channels?: string[]; recurrence?: string; enabled?: boolean }) { return request('/api/v1/admin/communication/special-days', { method: 'POST', body: JSON.stringify(payload) }); }
export function updateCommunicationSpecialDay(id: number, payload: { code: string; name: string; occasion_date: string; send_time?: string; timezone?: string; template_code?: string; channels?: string[]; recurrence?: string; enabled?: boolean }) { return request(`/api/v1/admin/communication/special-days/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function fetchCommunicationPreferences() { return request<Record<string, unknown>>('/api/v1/customer/communication/preferences', { cache: 'no-store' }); }
export function updateCommunicationPreferences(payload: Record<string, unknown>) { return request<Record<string, unknown>>('/api/v1/customer/communication/preferences', { method: 'PATCH', body: JSON.stringify(payload) }); }

export function fetchAdminCustomers() {
  return request<ApiUser[]>('/api/v1/admin/customers', { cache: 'no-store' });
}

export function fetchAdminKyc(params: { q?: string; status?: string; category?: string; branch?: string; reviewer_id?: number | null; date_from?: string; date_to?: string; missing_documents?: boolean; verification_method?: string; skip?: number; limit?: number; signal?: AbortSignal } = {}) {
  const query = new URLSearchParams();
  if (params.q) query.set('q', params.q);
  if (params.status) query.set('status_filter', params.status);
  if (params.category) query.set('category', params.category);
  if (params.branch) query.set('branch', params.branch);
  if (params.reviewer_id) query.set('reviewer_id', String(params.reviewer_id));
  if (params.date_from) query.set('date_from', params.date_from);
  if (params.date_to) query.set('date_to', params.date_to);
  if (params.missing_documents) query.set('missing_documents', 'true');
  if (params.verification_method) query.set('verification_method', params.verification_method);
  if (params.skip !== undefined) query.set('skip', String(params.skip));
  if (params.limit !== undefined) query.set('limit', String(params.limit));
  return request<KycDashboardResponse>(`/api/v1/admin/kyc${query.toString() ? `?${query}` : ''}`, { cache: 'no-store', signal: params.signal });
}
export function fetchAdminKycSummary(params: { branch?: string; signal?: AbortSignal } = {}) {
  const query = params.branch ? `?branch=${encodeURIComponent(params.branch)}` : '';
  return request<KycSummary>(`/api/v1/admin/kyc/summary${query}`, { cache: 'no-store', signal: params.signal });
}

export function fetchAdminKycReview(customerId: number) { return request<KycReviewDetail>(`/api/v1/admin/kyc/${customerId}`); }
export function fetchAdminKycReviewers() { return request<Array<{ id: number; name: string; email: string; role: string }>>('/api/v1/admin/kyc/reviewers'); }
export function assignAdminKycReviewer(customerId: number, reviewerId: number | null) { return request<KycReviewDetail>(`/api/v1/admin/kyc/${customerId}/assign`, { method: 'POST', body: JSON.stringify({ reviewer_id: reviewerId }) }); }
export function reviewAdminKycCheck(customerId: number, checkId: number, payload: { status: string; evidence_note: string }) { return request<KycReviewDetail>(`/api/v1/admin/kyc/${customerId}/checks/${checkId}`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function requestAdminKycInformation(customerId: number, reason: string) { return request<KycReviewDetail>(`/api/v1/admin/kyc/${customerId}/request-information`, { method: 'POST', body: JSON.stringify({ reason }) }); }
export function decideAdminKyc(customerId: number, status: 'verified' | 'rejected' | 'pending', reason: string) { return request<KycReviewDetail>(`/api/v1/admin/kyc/${customerId}/decision`, { method: 'POST', body: JSON.stringify({ status, reason }) }); }
export function requestAdminKycReverification(customerId: number, reason: string) { return request<KycReviewDetail>(`/api/v1/admin/kyc/${customerId}/reverify`, { method: 'POST', body: JSON.stringify({ reason }) }); }
export function reviewAdminKycDocument(documentId: number, payload: { status: string; reason?: string; expires_at?: string | null }) { return request(`/api/v1/admin/kyc/documents/${documentId}`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function fetchAdminKycRequirements() { return request<KycRequirement[]>('/api/v1/admin/kyc/configuration'); }
export function fetchAdminKycReports(params: { status?: string; category?: string; branch?: string; reviewer_id?: number | null; date_from?: string; date_to?: string } = {}) { const query = new URLSearchParams(); if (params.status) query.set('status_filter', params.status); if (params.category) query.set('category', params.category); if (params.branch) query.set('branch', params.branch); if (params.reviewer_id) query.set('reviewer_id', String(params.reviewer_id)); if (params.date_from) query.set('date_from', params.date_from); if (params.date_to) query.set('date_to', params.date_to); return request<KycReportResponse>(`/api/v1/admin/kyc/reports${query.toString() ? `?${query}` : ''}`, { cache: 'no-store' }); }
export function adminKycReportExportUrl(params: { status?: string; category?: string; branch?: string; reviewer_id?: number | null; date_from?: string; date_to?: string } = {}) { const query = new URLSearchParams(); if (params.status) query.set('status_filter', params.status); if (params.category) query.set('category', params.category); if (params.branch) query.set('branch', params.branch); if (params.reviewer_id) query.set('reviewer_id', String(params.reviewer_id)); if (params.date_from) query.set('date_from', params.date_from); if (params.date_to) query.set('date_to', params.date_to); return `${API_URL}/api/v1/admin/kyc/reports/export${query.toString() ? `?${query}` : ''}`; }
export function createAdminKycRequirement(payload: Omit<KycRequirement, 'id' | 'version' | 'created_at' | 'updated_at'>) { return request<KycRequirement>('/api/v1/admin/kyc/configuration', { method: 'POST', body: JSON.stringify(payload) }); }
export function updateAdminKycRequirement(id: number, payload: Omit<KycRequirement, 'id' | 'version' | 'created_at' | 'updated_at'>) { return request<KycRequirement>(`/api/v1/admin/kyc/configuration/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }); }
export function fetchAdminKycRequirementVersions(id: number) { return request<Array<{ id: number; version: number; snapshot: Record<string, unknown>; changed_by_id?: number | null; created_at: string }>>(`/api/v1/admin/kyc/configuration/${id}/versions`); }

export function fetchCustomerKyc() { return request<KycReviewDetail | { status: string; onboarding: OnboardingProgress; review: null; message: string }>('/api/v1/customer/kyc'); }
export function resubmitCustomerKyc(note: string) { return request<KycReviewDetail>('/api/v1/customer/kyc/resubmit', { method: 'POST', body: JSON.stringify({ note }) }); }

export function fetchAdminCustomer(customerId: number) {
  return request<AdminCustomerDetail>(`/api/v1/admin/customers/${customerId}`);
}

export function updateAdminCustomer(customerId: number, payload: Record<string, unknown>) {
  return request<ApiUser>(`/api/v1/admin/customers/${customerId}`, { method: 'PATCH', body: JSON.stringify(payload) });
}

export function suspendAdminCustomer(customerId: number, reason: string) {
  return request<ApiUser>(`/api/v1/admin/customers/${customerId}/suspend`, { method: 'POST', body: JSON.stringify({ is_active: false, reason }) });
}

export function activateAdminCustomer(customerId: number, reason: string) {
  return request<ApiUser>(`/api/v1/admin/customers/${customerId}/activate`, { method: 'POST', body: JSON.stringify({ is_active: true, reason }) });
}

export function archiveAdminCustomer(customerId: number, reason: string) {
  return request<ApiUser>(`/api/v1/admin/customers/${customerId}`, { method: 'DELETE', body: JSON.stringify({ is_active: false, reason }) });
}

export function restoreAdminCustomer(customerId: number, reason: string) {
  return request<ApiUser>(`/api/v1/admin/customers/${customerId}/restore`, { method: 'POST', body: JSON.stringify({ is_active: true, reason }) });
}

export function adminCustomerDocumentUrl(documentId: number) {
  return `${API_URL}/api/v1/customers/me/documents/${documentId}`;
}

export function submitContactForm(payload: { name: string; email?: string; phone?: string; message: string }) {
  return request('/api/v1/contact-submissions', { method: 'POST', body: JSON.stringify(payload) });
}
