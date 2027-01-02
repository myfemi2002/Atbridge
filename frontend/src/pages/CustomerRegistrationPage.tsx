import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import { BrandLogo } from '../components/BrandLogo';
import {
  addGuarantor,
  ApiError,
  fetchBanks,
  fetchEmploymentCategories,
  fetchReferenceLgas,
  fetchReferenceStates,
  getOnboarding,
  registerCustomer,
  saveEmploymentStep,
  saveFinancialStep,
  saveIdentityStep,
  saveNextOfKin,
  saveOnboardingDraft,
  savePersonalStep,
  submitOnboarding,
  uploadCustomerDocument,
  captureCustomerIdentityDocument,
  createCustomerIdentityCaptureSession,
} from '../lib/api';
import { IdentityCameraCapture } from '../components/IdentityCameraCapture';

type Step = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8;
type FormValue = string | boolean;

const stepNames = ['Account', 'Personal information', 'Employment', 'Financial information', 'Identity & documents', 'Next of kin & guarantor', 'Review & submit'];
const initialForm: Record<string, FormValue> = {
  first_name: '', last_name: '', email: '', phone: '', password: '', confirm_password: '', terms: false, privacy: false,
  other_names: '', date_of_birth: '', gender: '', marital_status: '', nationality: 'Nigerian', address: '', state: '', local_government: '', city: '',
  employment_category: '', employer: '', state_of_employment: '', local_government_of_employment: '', department: '', staff_id: '', payroll_number: '', job_designation: '', salary_grade_level: '', employment_date: '', employment_status: '', employer_contact: '', business_name: '', business_address: '', business_duration_years: '',
  gross_monthly_salary: '', net_monthly_salary: '', existing_loan_deductions: '0', financial_commitments: '0', other_income: '0', bank_name: '', account_number: '', account_holder_name: '', salary_account: false,
  bvn: '', nin: '', identity_type: '', identity_number: '', identity_expiry_date: '',
  kin_full_name: '', kin_relationship: '', kin_phone: '', kin_alternative_phone: '', kin_email: '', kin_address: '', kin_occupation: '',
  guarantor_enabled: false, guarantor_full_name: '', guarantor_relationship: '', guarantor_phone: '', guarantor_email: '', guarantor_address: '', guarantor_occupation: '', guarantor_employer_or_business: '', guarantor_consent: false,
  accuracy_accepted: false, privacy_acknowledged: false, verification_authorized: false, credit_check_authorized: false,
};

const asText = (value: FormValue | undefined) => String(value ?? '');

const toNationalPhone = (value: string) => {
  const digits = value.replace(/\D/g, '');
  if (digits.startsWith('234')) return digits.slice(3, 13);
  if (digits.startsWith('0')) return digits.slice(1, 11);
  return digits.slice(0, 10);
};

const hasSessionHint = () => {
  if (typeof document === 'undefined') return false;
  if (document.cookie.split('; ').some((item) => item.startsWith('atbridge_csrf='))) return true;
  try {
    return Boolean(sessionStorage.getItem('atbridge_csrf_token'));
  } catch {
    return false;
  }
};

const stepHeading = (step: Step) => ({
  1: ['Create your account', 'Enter your details to get started.'],
  2: ['Personal information', 'Tell us a little more about yourself.'],
  3: ['Employment information', 'Help us understand your work or business.'],
  4: ['Financial information', 'Share the account and income details needed for assessment.'],
  5: ['Identity & documents', 'Provide the information and documents needed for verification.'],
  6: ['Next of kin & guarantor', 'Add your contact and guarantor details where applicable.'],
  7: ['Review & submit', 'Review your information before submitting your onboarding.'],
  8: ['Registration complete', 'Your onboarding has been submitted.'],
}[step] ?? ['Registration complete', 'Your onboarding has been submitted.']);

export const CustomerRegistrationPage: React.FC = () => {
  const { navigate, theme, toggleTheme, activeThemeConfig, pushToast } = useApp();
  const [step, setStep] = useState<Step>(1);
  const [form, setForm] = useState<Record<string, FormValue>>(initialForm);
  const [states, setStates] = useState<Array<{ id?: number; name: string }>>([]);
  const [lgas, setLgas] = useState<Array<{ id?: number; name: string }>>([]);
  const [employmentLgas, setEmploymentLgas] = useState<Array<{ id?: number; name: string }>>([]);
  const [categories, setCategories] = useState<Array<{ code?: string; name: string }>>([]);
  const [banks, setBanks] = useState<Array<{ code?: string; name: string }>>([]);
  const [documents, setDocuments] = useState<Record<string, File | null>>({ government_id_front: null, government_id_back: null, proof_of_address: null, staff_id: null, payslip: null, passport_photo: null });
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [busy, setBusy] = useState(false);
  const [submittedReference, setSubmittedReference] = useState('');
  const [validationError, setValidationError] = useState('');
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const captureIdentity = async (file: File, side: 'front' | 'back') => {
    const session = await createCustomerIdentityCaptureSession('government_id', side);
    await captureCustomerIdentityDocument(session.session_token, file);
    setDocuments((current) => ({ ...current, [`government_id_${side}`]: file }));
    pushToast(`${side === 'front' ? 'Front' : 'Back'} of your identity document was captured.`, 'success');
  };

  const update = (key: string, value: FormValue) => {
    setValidationError('');
    setForm((current) => ({ ...current, [key]: value }));
  };

  const category = asText(form.employment_category);
  const isGovernment = ['local_government', 'state_government', 'federal_government'].includes(category);
  const isBusiness = ['self_employed', 'business_owner'].includes(category);
  const estimatedAvailable = useMemo(() => {
    const net = Number(form.net_monthly_salary) || 0;
    const deductions = (Number(form.existing_loan_deductions) || 0) + (Number(form.financial_commitments) || 0);
    return Math.max(net - deductions, 0);
  }, [form.net_monthly_salary, form.existing_loan_deductions, form.financial_commitments]);

  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'auto' });
    void Promise.all([fetchReferenceStates(), fetchEmploymentCategories(), fetchBanks()]).then(([stateData, categoryData, bankData]) => {
      setStates(stateData); setCategories(categoryData); setBanks(bankData);
    }).catch(() => pushToast('Reference data could not be loaded. Please try again.', 'warning'));
    if (!hasSessionHint()) return;
    void getOnboarding().then((saved) => {
      const profile = saved.user.profile;
      if (!profile) return;
      setIsAuthenticated(true);
      setForm((current) => ({
        ...current,
        first_name: saved.user.first_name,
        last_name: saved.user.last_name,
        email: saved.user.email,
        phone: toNationalPhone(saved.user.phone ?? ''),
        other_names: profile.other_names ?? '', date_of_birth: profile.date_of_birth ?? '', gender: profile.gender ?? '', marital_status: profile.marital_status ?? '', nationality: profile.nationality ?? 'Nigerian', address: profile.address ?? '', state: profile.state ?? '', local_government: profile.local_government ?? '', city: profile.city ?? '',
        employment_category: profile.employment_category ?? '', employer: profile.employer ?? '', state_of_employment: profile.state_of_employment ?? '', local_government_of_employment: profile.local_government_of_employment ?? '', department: profile.department ?? '', staff_id: profile.staff_id ?? '', payroll_number: profile.payroll_number ?? '', job_designation: profile.job_designation ?? '', salary_grade_level: profile.salary_grade_level ?? '', employment_date: profile.employment_date ?? '', employment_status: profile.employment_status ?? '',
        gross_monthly_salary: profile.gross_monthly_salary ?? '', net_monthly_salary: profile.net_monthly_salary ?? '', existing_loan_deductions: profile.existing_loan_deductions ?? '0', financial_commitments: profile.financial_commitments ?? '0', other_income: profile.other_income ?? '0', bank_name: profile.bank_name ?? '', account_holder_name: profile.bank_account_holder_name ?? '',
      }));
      const resumeStep = saved.progress.next_required_step ?? saved.progress.current_step;
      const draft = saved.draft?.[String(resumeStep)] ?? {};
      const safeDraft = Object.fromEntries(Object.entries(draft).filter(([key, value]) => !['password', 'confirm_password'].includes(key) && (typeof value === 'string' || typeof value === 'boolean'))) as Record<string, FormValue>;
      setForm((current) => ({ ...current, ...safeDraft }));
      setStep(Math.min(Math.max(resumeStep, 2), 7) as Step);
    }).catch(() => undefined);
  }, []);

  useEffect(() => {
    if (!asText(form.state)) { setLgas([]); return; }
    void fetchReferenceLgas(asText(form.state)).then(setLgas).catch(() => setLgas([]));
  }, [form.state]);

  useEffect(() => {
    if (!asText(form.state_of_employment)) { setEmploymentLgas([]); return; }
    void fetchReferenceLgas(asText(form.state_of_employment)).then(setEmploymentLgas).catch(() => setEmploymentLgas([]));
  }, [form.state_of_employment]);

  const saveLater = async () => {
    if (!isAuthenticated) { pushToast('Create your account first so your draft can be saved securely.', 'warning'); return; }
    setBusy(true);
    try {
      const safeDraft = Object.fromEntries(Object.entries(form).filter(([key]) => !['password', 'confirm_password'].includes(key)));
      await saveOnboardingDraft(step === 8 ? 7 : step, safeDraft);
      pushToast('Your progress was saved securely. You can return later.', 'success');
      navigate('dashboard');
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Could not save your draft.', 'warning'); }
    finally { setBusy(false); }
  };

  const saveStep = async () => {
    setBusy(true);
    setValidationError('');
    try {
      if (step === 1) {
        if (!asText(form.first_name).trim() || !asText(form.last_name).trim() || !asText(form.email).includes('@') || toNationalPhone(asText(form.phone)).length !== 10) throw new Error('Enter your name, a valid email and a 10-digit Nigerian phone number.');
        if (asText(form.password).length < 12 || form.password !== form.confirm_password) throw new Error('Use a 12-character password and make both passwords match.');
        if (!form.terms || !form.privacy) throw new Error('Accept the Terms and Privacy Policy to continue.');
        await registerCustomer({ first_name: asText(form.first_name).trim(), last_name: asText(form.last_name).trim(), email: asText(form.email).trim(), password: asText(form.password), phone: toNationalPhone(asText(form.phone)), terms_accepted: true, privacy_accepted: true });
        setIsAuthenticated(true); setStep(2); pushToast('Account created securely. Continue your onboarding.', 'success'); return;
      }
      if (step === 2) {
        await savePersonalStep({ other_names: asText(form.other_names) || null, date_of_birth: asText(form.date_of_birth), gender: asText(form.gender), marital_status: asText(form.marital_status) || null, nationality: asText(form.nationality), address: asText(form.address), state: asText(form.state), local_government: asText(form.local_government), city: asText(form.city) });
      } else if (step === 3) {
        await saveEmploymentStep({ employment_category: category, employer: asText(form.employer) || null, state_of_employment: asText(form.state_of_employment) || null, local_government_of_employment: asText(form.local_government_of_employment) || null, department: asText(form.department) || null, staff_id: asText(form.staff_id) || null, payroll_number: asText(form.payroll_number) || null, job_designation: asText(form.job_designation) || null, salary_grade_level: asText(form.salary_grade_level) || null, employment_date: asText(form.employment_date) || null, employment_status: asText(form.employment_status), employer_contact: asText(form.employer_contact) || null, business_name: asText(form.business_name) || null, business_address: asText(form.business_address) || null, business_duration_years: asText(form.business_duration_years) ? Number(form.business_duration_years) : null });
      } else if (step === 4) {
        await saveFinancialStep({ gross_monthly_salary: asText(form.gross_monthly_salary), net_monthly_salary: asText(form.net_monthly_salary), existing_loan_deductions: asText(form.existing_loan_deductions) || '0', financial_commitments: asText(form.financial_commitments) || '0', other_income: asText(form.other_income) || '0', bank_name: asText(form.bank_name), account_number: asText(form.account_number), account_holder_name: asText(form.account_holder_name), salary_account: Boolean(form.salary_account) });
      } else if (step === 5) {
        if (!asText(form.nin) && !asText(form.bvn)) throw new Error('Enter either your 11-digit NIN or BVN.');
        await saveIdentityStep({ nin: asText(form.nin) || null, bvn: asText(form.bvn) || null, identity_type: asText(form.identity_type) || null, identity_number: asText(form.identity_number) || null, identity_expiry_date: asText(form.identity_expiry_date) || null });
        if (!documents.government_id_front) throw new Error('Capture the front of your government ID using the camera before continuing.');
        const requiredDocuments = isGovernment ? ['proof_of_address', 'staff_id', 'payslip'] : ['proof_of_address'];
        for (const type of requiredDocuments) { const file = documents[type]; if (!file) throw new Error(`Upload ${type.replaceAll('_', ' ')} before continuing.`); await uploadCustomerDocument(file, type); }
        for (const type of ['staff_id', 'payslip', 'passport_photo']) if (documents[type] && !requiredDocuments.includes(type)) await uploadCustomerDocument(documents[type]!, type);
      } else if (step === 6) {
        await saveNextOfKin({ full_name: asText(form.kin_full_name), relationship: asText(form.kin_relationship), phone: asText(form.kin_phone), alternative_phone: asText(form.kin_alternative_phone) || null, email: asText(form.kin_email) || null, address: asText(form.kin_address), occupation: asText(form.kin_occupation) || null });
        if (form.guarantor_enabled) await addGuarantor({ full_name: asText(form.guarantor_full_name), relationship: asText(form.guarantor_relationship), phone: asText(form.guarantor_phone), email: asText(form.guarantor_email) || null, address: asText(form.guarantor_address), occupation: asText(form.guarantor_occupation) || null, employer_or_business: asText(form.guarantor_employer_or_business) || null, consent_accepted: Boolean(form.guarantor_consent) });
      }
      setStep((current) => (current < 7 ? (current + 1) as Step : current));
      pushToast(step === 7 ? 'Review your details before submission.' : 'Step saved securely.', 'success');
    } catch (error) {
      const message = error instanceof ApiError || error instanceof Error ? error.message : 'Unable to save this step.';
      setValidationError(message); pushToast(message, 'warning');
    } finally { setBusy(false); }
  };

  const submit = async () => {
    setBusy(true); setValidationError('');
    try { const result = await submitOnboarding({ accuracy_accepted: Boolean(form.accuracy_accepted), privacy_acknowledged: Boolean(form.privacy_acknowledged), verification_authorized: Boolean(form.verification_authorized), credit_check_authorized: Boolean(form.credit_check_authorized), declaration_version: '2026-01' }); setSubmittedReference(result.submission?.reference ?? ''); setStep(8); pushToast('Registration submitted for review.', 'success'); }
    catch (error) { const message = error instanceof ApiError ? error.message : 'Registration could not be submitted.'; setValidationError(message); pushToast(message, 'warning'); }
    finally { setBusy(false); }
  };

  const input = (key: string, label: string, type = 'text', required = false, placeholder = '') => {
    const password = key === 'password' || key === 'confirm_password';
    const inputType = key === 'password' ? (showPassword ? 'text' : 'password') : key === 'confirm_password' ? (showConfirmPassword ? 'text' : 'password') : type;
    const autoComplete: Record<string, string> = { first_name: 'given-name', last_name: 'family-name', email: 'email', password: 'new-password', confirm_password: 'new-password', phone: 'tel', address: 'street-address' };
    return <label className="registration-field"><span className="registration-label">{label}{required ? ' *' : ''}</span><span className="registration-input-wrap"><input required={required} type={inputType} value={asText(form[key])} onChange={(event) => update(key, event.target.value)} placeholder={placeholder} autoComplete={autoComplete[key]} className="registration-input" />{password && <button type="button" className="registration-input-action" aria-label={inputType === 'password' ? `Show ${label.toLowerCase()}` : `Hide ${label.toLowerCase()}`} onClick={() => key === 'password' ? setShowPassword((value) => !value) : setShowConfirmPassword((value) => !value)}><span className={`registration-eye ${inputType === 'password' ? '' : 'is-hidden'}`} aria-hidden="true" /></button>}</span>{key === 'password' && <span className="registration-help">Use at least 12 characters.</span>}</label>;
  };

  const select = (key: string, label: string, options: Array<{ value: string; label: string }>, required = false) => <label className="registration-field"><span className="registration-label">{label}{required ? ' *' : ''}</span><select required={required} value={asText(form[key])} onChange={(event) => update(key, event.target.value)} className="registration-input"><option value="">Select {label.toLowerCase()}</option>{options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label>;

  const phoneField = <label className="registration-field"><span className="registration-label">Phone number *</span><span className="registration-phone-wrap"><span className="registration-country-code">+234 <span className="registration-country-chevron" aria-hidden="true" /></span><input required type="tel" inputMode="numeric" autoComplete="tel-national" value={toNationalPhone(asText(form.phone))} onChange={(event) => update('phone', toNationalPhone(event.target.value))} placeholder="e.g. 801 234 5678" className="registration-input registration-phone-input" /></span></label>;

  const checkbox = (key: string, children: React.ReactNode, className = '') => <label className={`registration-checkbox ${className}`}><input type="checkbox" checked={Boolean(form[key])} onChange={(event) => update(key, event.target.checked)} /><span>{children}</span></label>;
  const policyLink = (label: string, anchor: string) => <button type="button" className="registration-inline-link" onClick={() => navigate('home', { anchor })}>{label}</button>;
  const [heading, subtitle] = stepHeading(step);
  const brandName = 'Atbridge Technologies Limited';
  const isComplete = step === 8;

  if (isComplete) return <div className="registration-page registration-complete"><div className="registration-success-card"><span className="registration-success-icon" aria-hidden="true">✓</span><h1>Registration submitted successfully</h1><p>Thank you, {asText(form.first_name)}. Our team will review your information and supporting documents. KYC remains pending until an authorised review is completed.</p><div className="registration-reference"><span>Customer reference</span><strong>{submittedReference || 'Available in your profile'}</strong><span>Status</span><strong>Submitted · Pending verification</strong></div><div className="registration-success-actions"><button type="button" onClick={() => navigate('dashboard')} className="registration-primary-button">Go to dashboard</button><button type="button" onClick={() => pushToast('Support: Atbridgetech@gmail.com', 'info')} className="registration-secondary-button">Contact support</button></div></div></div>;

  return <div className="registration-page">
    <div className="registration-layout">
      <aside className="registration-sidebar">
        <div className="registration-sidebar-content">
          <button type="button" onClick={() => navigate('home')} className="registration-brand"><BrandLogo compact darkSurface /><span>{brandName}</span></button>
          <div className="registration-sidebar-heading">Registration progress</div>
          <ol className="registration-steps">
            {stepNames.map((name, index) => { const number = index + 1; const completed = step > number; const active = step === number; return <li key={name} className={`registration-step ${active ? 'is-active' : ''} ${completed ? 'is-complete' : ''}`}><button type="button" disabled={number > step} onClick={() => number <= step && setStep(number as Step)}><span className="registration-step-marker">{completed ? '✓' : number}</span><span>{name}</span></button></li>; })}
          </ol>
          <div className="registration-save-note"><span className="registration-lock-icon" aria-hidden="true" /><span>Your progress can be saved after creating your account.</span></div>
        </div>
      </aside>

      <main className="registration-main">
        <header className="registration-topbar"><button type="button" onClick={() => step === 1 ? navigate('home') : setStep((step - 1) as Step)} className="registration-back-link"><span aria-hidden="true">←</span>Back to home</button><div className="registration-top-actions"><span>Already have an account? <button type="button" onClick={() => navigate('login')} className="registration-login-link">Log in</button></span><span className="registration-divider" aria-hidden="true" /><button type="button" onClick={toggleTheme} aria-label="Switch theme" className="registration-theme-toggle" title={theme === 'dark' ? 'Use light theme' : 'Use dark theme'}>{theme === 'dark' ? '☀' : '☾'}</button></div></header>
        <div className="registration-content">
          <div className="registration-progress"><div className="registration-progress-label">STEP {step} OF 7</div><div className="registration-progress-segments" aria-label={`Step ${step} of 7`}>{stepNames.map((name, index) => <span key={name} className={index < step ? 'is-filled' : ''} />)}</div></div>
          <section className="registration-heading"><h1>{heading}</h1><p>{subtitle}</p></section>
          <form className="registration-card" onSubmit={(event) => { event.preventDefault(); void (step === 7 ? submit() : saveStep()); }}>
            {validationError && <div className="registration-alert" role="alert"><span className="registration-alert-icon" aria-hidden="true">!</span><span>{validationError}</span></div>}
            {step === 1 && <div className="registration-form-grid">{input('first_name', 'First name', 'text', true, 'e.g. Ade')}{input('last_name', 'Last name', 'text', true, 'e.g. Omola')}{input('email', 'Email address', 'email', true, 'e.g. example@gmail.com')}{phoneField}{input('password', 'Password', 'password', true, 'Enter your password')}{input('confirm_password', 'Confirm password', 'password', true, 'Re-enter your password')}<div className="registration-consents">{checkbox('terms', <>I accept the {policyLink('Terms and Conditions', 'insights')}.</>)}{checkbox('privacy', <>I acknowledge the {policyLink('Privacy Policy', 'why-atbridge')} and onboarding checks.</>)}</div></div>}
            {step === 2 && <div className="registration-form-grid">{input('other_names', 'Other names')}{input('date_of_birth', 'Date of birth', 'date', true)}{select('gender', 'Gender', ['Female', 'Male', 'Other'].map((value) => ({ value, label: value })), true)}{select('marital_status', 'Marital status', ['Single', 'Married', 'Divorced', 'Widowed'].map((value) => ({ value, label: value })))}{input('nationality', 'Nationality', 'text', true)}{input('city', 'City or town', 'text', true)}<div className="registration-span-two">{input('address', 'Residential address', 'text', true)}</div>{select('state', 'State of residence', states.map((item) => ({ value: item.name, label: item.name })), true)}{select('local_government', 'Local government area', lgas.map((item) => ({ value: item.name, label: item.name })), true)}</div>}
            {step === 3 && <div className="registration-form-grid">{select('employment_category', 'Employment category', categories.map((item) => ({ value: item.code ?? '', label: item.name })), true)}{select('employment_status', 'Employment status', ['Permanent', 'Contract', 'Temporary', 'Probation', 'Retired', 'Other'].map((value) => ({ value, label: value })), true)}{isGovernment && <>{input('employer', 'Participating employer', 'text', true)}{select('state_of_employment', 'State of employment', states.map((item) => ({ value: item.name, label: item.name })), true)}{select('local_government_of_employment', 'Local government employer', employmentLgas.map((item) => ({ value: item.name, label: item.name })), true)}{input('department', 'Department', 'text', true)}{input('staff_id', 'Staff identification number', 'text', true)}{input('payroll_number', 'Payroll number')}{input('job_designation', 'Job designation', 'text', true)}{input('salary_grade_level', 'Salary grade level')}{input('employment_date', 'Employment date', 'date', true)}{input('employer_contact', 'Employer contact')}</>}{!isGovernment && !isBusiness && <>{input('employer', 'Employer name', 'text', true)}{input('job_designation', 'Job designation', 'text', true)}{input('employment_date', 'Employment date', 'date', true)}</>}{isBusiness && <>{input('business_name', 'Business name', 'text', true)}{input('business_address', 'Business address', 'text', true)}{input('business_duration_years', 'Business duration (years)', 'number', true)}{input('employer', 'Occupation', 'text', true)}</>}</div>}
            {step === 4 && <div className="registration-form-stack"><div className="registration-form-grid">{input('gross_monthly_salary', 'Gross monthly salary (NGN)', 'number', true)}{input('net_monthly_salary', 'Net monthly salary (NGN)', 'number', true)}{input('existing_loan_deductions', 'Existing loan deductions (NGN)', 'number')}{input('financial_commitments', 'Other commitments (NGN)', 'number')}{input('other_income', 'Other income (NGN)', 'number')}{select('bank_name', 'Bank', banks.map((item) => ({ value: item.name, label: item.name })), true)}{input('account_number', '10-digit account number', 'text', true)}{input('account_holder_name', 'Account holder name', 'text', true)}</div>{checkbox('salary_account', 'This is my salary account.')}<div className="registration-income-note"><span>Estimated available monthly income</span><strong>₦{estimatedAvailable.toLocaleString('en-NG', { minimumFractionDigits: 2 })}</strong><small>This is an estimate, not a loan eligibility or approval decision.</small></div></div>}
            {step === 5 && <div className="registration-form-stack"><div className="registration-form-grid">{input('nin', 'NIN (11 digits)', 'text', false, 'Enter NIN')}{input('bvn', 'BVN (11 digits)', 'text', false, 'Enter BVN')}{select('identity_type', 'Government ID type', ['National ID', 'International passport', 'Driver licence', 'Voter card'].map((value) => ({ value, label: value })))}{input('identity_number', 'ID number')}{input('identity_expiry_date', 'ID expiry date', 'date')}</div><p className="registration-help-wide">Sensitive identity values are encrypted and masked after saving. Identity images must be captured with your device camera.</p><div className="grid gap-3 md:grid-cols-2"><IdentityCameraCapture label="Government ID front" disabled={busy} onCapture={(file) => captureIdentity(file, 'front')} /><IdentityCameraCapture label="Government ID back (if applicable)" disabled={busy} onCapture={(file) => captureIdentity(file, 'back')} /></div><div className="registration-upload-grid">{['proof_of_address', 'staff_id', 'payslip', 'passport_photo'].map((type) => <label key={type} className="registration-upload"><span>{type.replaceAll('_', ' ')} {type === 'proof_of_address' ? '*' : '(optional)'}</span><input type="file" accept="application/pdf,image/jpeg,image/png" onChange={(event) => setDocuments((current) => ({ ...current, [type]: event.target.files?.[0] ?? null }))} /><small>{documents[type]?.name || 'PDF, JPG or PNG · maximum 10 MB'}</small></label>)}</div></div>}
            {step === 6 && <div className="registration-form-stack"><div className="registration-form-grid">{input('kin_full_name', 'Next of kin full name', 'text', true)}{input('kin_relationship', 'Relationship', 'text', true)}{input('kin_phone', 'Phone number', 'tel', true)}{input('kin_alternative_phone', 'Alternative phone')}{input('kin_email', 'Email address', 'email')}{input('kin_occupation', 'Occupation')}</div>{input('kin_address', 'Residential address', 'text', true)}{checkbox('guarantor_enabled', 'I need to add a guarantor for this onboarding.')}{Boolean(form.guarantor_enabled) && <div className="registration-nested-card registration-form-grid">{input('guarantor_full_name', 'Guarantor full name', 'text', true)}{input('guarantor_relationship', 'Relationship', 'text', true)}{input('guarantor_phone', 'Phone number', 'tel', true)}{input('guarantor_email', 'Email', 'email')}{input('guarantor_address', 'Address', 'text', true)}{input('guarantor_occupation', 'Occupation')}{input('guarantor_employer_or_business', 'Employer or business')}<div className="registration-span-two">{checkbox('guarantor_consent', 'The guarantor has consented to this information being collected.')}</div></div>}</div>}
            {step === 7 && <div className="registration-form-stack"><div className="registration-review-list">{[['Account', `${asText(form.first_name)} ${asText(form.last_name)} · ${asText(form.email)}`], ['Personal', `${asText(form.city)}, ${asText(form.state)} · ${asText(form.local_government)}`], ['Employment', `${asText(form.employment_category)} · ${asText(form.employer || form.business_name)}`], ['Financial', `${asText(form.bank_name)} · account ending ${asText(form.account_number).slice(-4)}`], ['Identity', `NIN/BVN recorded · ${Object.values(documents).filter(Boolean).length} document(s)`], ['Family', `${asText(form.kin_full_name)} · ${asText(form.kin_relationship)}`]].map(([title, value], index) => <div key={title} className="registration-review-row"><div><span>{title}</span><strong>{value}</strong></div><button type="button" onClick={() => setStep((index + 1) as Step)}>Edit</button></div>)}</div><div className="registration-consents registration-review-consents">{checkbox('accuracy_accepted', 'I confirm that the information submitted is accurate.')}{checkbox('privacy_acknowledged', <>I acknowledge the {policyLink('Privacy Policy', 'why-atbridge')} and data handling notice.</>)}{checkbox('verification_authorized', 'I authorize applicable identity and employment checks.')}{checkbox('credit_check_authorized', 'I authorize a credit information check where legally applicable (optional).')}</div></div>}
            <div className="registration-actions"><div className="registration-action-divider" />{step > 1 && <button type="button" onClick={() => void saveLater()} disabled={busy || !isAuthenticated} className="registration-secondary-button">Save and continue later</button>}<button type="submit" disabled={busy} className="registration-primary-button">{busy ? <><span className="registration-spinner" />{step === 7 ? 'Submitting...' : 'Creating account...'}</> : <>{step === 7 ? 'Submit registration' : step === 1 ? 'Create account and continue' : 'Save and continue'} <span aria-hidden="true">→</span></>}</button></div>
          </form>
          <footer className="registration-help-footer"><span className="registration-lock-icon" aria-hidden="true" /><span>Need help? <button type="button" onClick={() => pushToast('Support: Atbridgetech@gmail.com', 'info')}>Contact support</button></span></footer>
        </div>
      </main>
    </div>
  </div>;
};
