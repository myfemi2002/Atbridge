import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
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
} from '../lib/api';

type Step = 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8;
type FormValue = string | boolean;

const stepNames = ['Account', 'Personal', 'Employment', 'Financial', 'Identity', 'Family', 'Review'];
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

export const CustomerRegistrationPage: React.FC = () => {
  const { navigate, theme, toggleTheme, activeThemeConfig, pushToast } = useApp();
  const [step, setStep] = useState<Step>(1);
  const [form, setForm] = useState<Record<string, FormValue>>(initialForm);
  const [states, setStates] = useState<Array<{ id?: number; name: string }>>([]);
  const [lgas, setLgas] = useState<Array<{ id?: number; name: string }>>([]);
  const [employmentLgas, setEmploymentLgas] = useState<Array<{ id?: number; name: string }>>([]);
  const [categories, setCategories] = useState<Array<{ code?: string; name: string }>>([]);
  const [banks, setBanks] = useState<Array<{ code?: string; name: string }>>([]);
  const [documents, setDocuments] = useState<Record<string, File | null>>({ government_id: null, proof_of_address: null, staff_id: null, payslip: null, passport_photo: null });
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [busy, setBusy] = useState(false);
  const [submittedReference, setSubmittedReference] = useState('');

  const update = (key: string, value: FormValue) => setForm((current) => ({ ...current, [key]: value }));
  const progress = step === 8 ? 100 : Math.round(((step - 1) / 6) * 100);
  const category = asText(form.employment_category);
  const isGovernment = ['local_government', 'state_government', 'federal_government'].includes(category);
  const isBusiness = ['self_employed', 'business_owner'].includes(category);
  const estimatedAvailable = useMemo(() => {
    const net = Number(form.net_monthly_salary) || 0;
    const deductions = (Number(form.existing_loan_deductions) || 0) + (Number(form.financial_commitments) || 0);
    return Math.max(net - deductions, 0);
  }, [form.net_monthly_salary, form.existing_loan_deductions, form.financial_commitments]);

  useEffect(() => {
    void Promise.all([fetchReferenceStates(), fetchEmploymentCategories(), fetchBanks()]).then(([stateData, categoryData, bankData]) => {
      setStates(stateData); setCategories(categoryData); setBanks(bankData);
    }).catch(() => pushToast('Reference data could not be loaded. Please try again.', 'warning'));
    void getOnboarding().then((saved) => {
      const profile = saved.user.profile;
      if (!profile) return;
      setIsAuthenticated(true);
      setForm((current) => ({
        ...current,
        first_name: saved.user.first_name, last_name: saved.user.last_name, email: saved.user.email, phone: saved.user.phone ?? '',
        other_names: profile.other_names ?? '', date_of_birth: profile.date_of_birth ?? '', gender: profile.gender ?? '', marital_status: profile.marital_status ?? '', nationality: profile.nationality ?? 'Nigerian', address: profile.address ?? '', state: profile.state ?? '', local_government: profile.local_government ?? '', city: profile.city ?? '',
        employment_category: profile.employment_category ?? '', employer: profile.employer ?? '', state_of_employment: profile.state_of_employment ?? '', local_government_of_employment: profile.local_government_of_employment ?? '', department: profile.department ?? '', staff_id: profile.staff_id ?? '', payroll_number: profile.payroll_number ?? '', job_designation: profile.job_designation ?? '', salary_grade_level: profile.salary_grade_level ?? '', employment_date: profile.employment_date ?? '', employment_status: profile.employment_status ?? '',
        gross_monthly_salary: profile.gross_monthly_salary ?? '', net_monthly_salary: profile.net_monthly_salary ?? '', existing_loan_deductions: profile.existing_loan_deductions ?? '0', financial_commitments: profile.financial_commitments ?? '0', other_income: profile.other_income ?? '0', bank_name: profile.bank_name ?? '', account_holder_name: profile.bank_account_holder_name ?? '',
      }));
      const draft = saved.draft?.[String(saved.progress.current_step)] ?? {};
      const safeDraft = Object.fromEntries(Object.entries(draft).filter(([, value]) => typeof value === 'string' || typeof value === 'boolean')) as Record<string, FormValue>;
      setForm((current) => ({ ...current, ...safeDraft }));
      setStep(Math.min(Math.max(saved.progress.current_step, 2), 7) as Step);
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
    try { await saveOnboardingDraft(step === 8 ? 7 : step, form); pushToast('Your progress was saved securely. You can return later.', 'success'); navigate('dashboard'); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Could not save your draft.', 'warning'); }
    finally { setBusy(false); }
  };

  const saveStep = async () => {
    setBusy(true);
    try {
      if (step === 1) {
        if (!asText(form.first_name).trim() || !asText(form.last_name).trim() || !asText(form.email).includes('@') || !asText(form.phone).trim()) throw new Error('Enter your name, email and Nigerian phone number.');
        if (asText(form.password).length < 12 || form.password !== form.confirm_password) throw new Error('Use a 12-character password and make both passwords match.');
        if (!form.terms || !form.privacy) throw new Error('Accept the Terms and Privacy Policy to continue.');
        await registerCustomer({ first_name: asText(form.first_name).trim(), last_name: asText(form.last_name).trim(), email: asText(form.email).trim(), password: asText(form.password), phone: asText(form.phone).trim(), terms_accepted: true, privacy_accepted: true });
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
        const requiredDocuments = isGovernment ? ['government_id', 'proof_of_address', 'staff_id', 'payslip'] : ['government_id', 'proof_of_address'];
        for (const type of requiredDocuments) { const file = documents[type]; if (!file) throw new Error(`Upload ${type.replaceAll('_', ' ')} before continuing.`); await uploadCustomerDocument(file, type); }
        if (documents.staff_id) await uploadCustomerDocument(documents.staff_id, 'staff_id');
        if (documents.payslip) await uploadCustomerDocument(documents.payslip, 'payslip');
        if (documents.passport_photo) await uploadCustomerDocument(documents.passport_photo, 'passport_photo');
      } else if (step === 6) {
        await saveNextOfKin({ full_name: asText(form.kin_full_name), relationship: asText(form.kin_relationship), phone: asText(form.kin_phone), alternative_phone: asText(form.kin_alternative_phone) || null, email: asText(form.kin_email) || null, address: asText(form.kin_address), occupation: asText(form.kin_occupation) || null });
        if (form.guarantor_enabled) await addGuarantor({ full_name: asText(form.guarantor_full_name), relationship: asText(form.guarantor_relationship), phone: asText(form.guarantor_phone), email: asText(form.guarantor_email) || null, address: asText(form.guarantor_address), occupation: asText(form.guarantor_occupation) || null, employer_or_business: asText(form.guarantor_employer_or_business) || null, consent_accepted: Boolean(form.guarantor_consent) });
      }
      setStep((current) => (current < 7 ? (current + 1) as Step : current));
      pushToast(step === 7 ? 'Review your details before submission.' : 'Step saved securely.', 'success');
    } catch (error) { pushToast(error instanceof ApiError || error instanceof Error ? error.message : 'Unable to save this step.', 'warning'); }
    finally { setBusy(false); }
  };

  const submit = async () => {
    setBusy(true);
    try { const result = await submitOnboarding({ accuracy_accepted: Boolean(form.accuracy_accepted), privacy_acknowledged: Boolean(form.privacy_acknowledged), verification_authorized: Boolean(form.verification_authorized), credit_check_authorized: Boolean(form.credit_check_authorized), declaration_version: '2026-01' }); setSubmittedReference(result.submission?.reference ?? ''); setStep(8); pushToast('Registration submitted for review.', 'success'); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Registration could not be submitted.', 'warning'); }
    finally { setBusy(false); }
  };

  const input = (key: string, label: string, type = 'text', required = false) => <label className="flex flex-col gap-1"><span className="font-label text-label-lg">{label}{required ? ' *' : ''}</span><input required={required} type={type} value={asText(form[key])} onChange={(event) => update(key, event.target.value)} className="w-full rounded border fs-input px-3.5 py-2.5" /></label>;
  const select = (key: string, label: string, options: Array<{ value: string; label: string }>, required = false) => <label className="flex flex-col gap-1"><span className="font-label text-label-lg">{label}{required ? ' *' : ''}</span><select required={required} value={asText(form[key])} onChange={(event) => update(key, event.target.value)} className="w-full rounded border fs-input px-3.5 py-2.5"><option value="">Select {label.toLowerCase()}</option>{options.map((option) => <option key={option.value} value={option.value}>{option.label}</option>)}</select></label>;

  if (step === 8) return <div className="min-h-screen fs-page flex items-center justify-center p-gutter-lg"><div className="max-w-xl w-full fs-card p-gutter-xl text-center flex flex-col gap-gutter-md"><span className="material-symbols-outlined text-emerald-green text-[56px]">check_circle</span><h1 className="font-headline text-headline-lg">Registration submitted successfully</h1><p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Thank you, {asText(form.first_name)}. Our team will review your information and supporting documents. KYC remains pending until an authorised review is completed.</p><div className="rounded border p-gutter-md text-left"><p className="font-label text-label-sm">Customer reference</p><p className="font-mono text-title-md">{submittedReference || 'Available in your profile'}</p><p className="font-label text-label-sm mt-3">Status</p><p className="font-title text-title-md">Submitted · Pending verification</p></div><div className="flex flex-col sm:flex-row gap-2"><button type="button" onClick={() => navigate('dashboard')} className="flex-1 py-3 rounded fs-btn-primary">Go to Dashboard</button><button type="button" onClick={() => pushToast('Support: support@atbridge.local · +234 800 ATBRIDGE', 'info')} className="flex-1 py-3 rounded fs-btn-secondary">Contact Support</button></div></div></div>;

  return <div className="min-h-screen fs-page text-light-on-background dark:text-dark-on-background"><div className="max-w-7xl mx-auto grid lg:grid-cols-[280px_1fr] min-h-screen"><aside className="hidden lg:flex fs-brand-panel p-gutter-xl flex-col gap-gutter-xl"><button type="button" onClick={() => navigate('home')} className="flex items-center gap-3 text-left"><div className="w-10 h-10 rounded bg-white text-deep-emerald flex items-center justify-center font-bold text-title-lg">{(activeThemeConfig.branding.brandName || 'A')[0]}</div><div><span className="font-headline text-title-lg text-[var(--color-brand-panel-text)] block">{activeThemeConfig.branding.brandName}</span><span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">Secure onboarding</span></div></button><div><p className="font-label text-label-sm text-[var(--color-brand-panel-muted)] mb-3">Registration progress</p><ol className="flex flex-col gap-3">{stepNames.map((name, index) => <li key={name} className={`flex gap-3 items-center ${step === index + 1 ? '' : 'opacity-70'}`}><span className={`w-7 h-7 rounded-full flex items-center justify-center text-label-sm ${step > index + 1 ? 'bg-white text-deep-emerald' : step === index + 1 ? 'bg-emerald-green text-white' : 'border border-white/30 text-white'}`}>{step > index + 1 ? '✓' : index + 1}</span><span className="font-label text-label-md text-[var(--color-brand-panel-text)]">{name}</span></li>)}</ol></div><div className="mt-auto rounded border border-white/20 p-3 text-[var(--color-brand-panel-muted)] font-label text-label-sm">Your information is saved to your secure account. No OTP is required.</div></aside><main className="p-gutter-lg md:p-gutter-xl flex flex-col"><header className="flex justify-between items-center mb-gutter-lg"><button type="button" onClick={() => step === 1 ? navigate('welcome') : setStep((step - 1) as Step)} className="font-label text-label-md">← Back</button><div className="flex items-center gap-3"><span className="font-label text-label-sm">{step} of 7 · {progress}%</span><button type="button" onClick={toggleTheme} aria-label="Switch theme" className="w-10 h-10 rounded border"><span className="material-symbols-outlined">{theme === 'dark' ? 'light_mode' : 'dark_mode'}</span></button></div></header><div className="h-2 rounded bg-light-surface-variant dark:bg-dark-surface-variant mb-gutter-xl"><div className="h-full rounded bg-emerald-green transition-all" style={{ width: `${Math.max(progress, 8)}%` }} /></div><section className="max-w-4xl w-full mx-auto flex flex-col gap-gutter-lg"><div><p className="font-label text-label-sm text-emerald-green">Step {step}: {stepNames[step - 1]}</p><h1 className="font-headline text-headline-lg mt-1">{step === 1 ? 'Create your account' : step === 2 ? 'Tell us about yourself' : step === 3 ? 'Your employment information' : step === 4 ? 'Your financial information' : step === 5 ? 'Identity and documents' : step === 6 ? 'Next of kin and guarantor' : 'Review and submit'}</h1><p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-1">{step === 7 ? 'Review your saved information. You can edit any section before submitting.' : 'Save each section securely and return later if you need more time.'}</p></div>
      {step === 1 && <div className="grid md:grid-cols-2 gap-gutter-md">{input('first_name', 'First name', 'text', true)}{input('last_name', 'Last name', 'text', true)}{input('email', 'Email address', 'email', true)}{input('phone', 'Phone number', 'tel', true)}{input('password', 'Password', 'password', true)}{input('confirm_password', 'Confirm password', 'password', true)}<label className="md:col-span-2 flex gap-2 items-start"><input type="checkbox" checked={Boolean(form.terms)} onChange={(event) => update('terms', event.target.checked)} /><span className="font-body text-body-sm">I accept the Terms and Conditions.</span></label><label className="md:col-span-2 flex gap-2 items-start"><input type="checkbox" checked={Boolean(form.privacy)} onChange={(event) => update('privacy', event.target.checked)} /><span className="font-body text-body-sm">I acknowledge the Privacy Policy and consent to the stated onboarding checks.</span></label></div>}
      {step === 2 && <div className="grid md:grid-cols-2 gap-gutter-md">{input('other_names', 'Other names')}{input('date_of_birth', 'Date of birth', 'date', true)}{select('gender', 'Gender', ['Female', 'Male', 'Other'].map((value) => ({ value, label: value })), true)}{select('marital_status', 'Marital status', ['Single', 'Married', 'Divorced', 'Widowed'].map((value) => ({ value, label: value })))}{input('nationality', 'Nationality', 'text', true)}{input('city', 'City or town', 'text', true)}<div className="md:col-span-2">{input('address', 'Residential address', 'text', true)}</div>{select('state', 'State of residence', states.map((item) => ({ value: item.name, label: item.name })), true)}{select('local_government', 'Local government area', lgas.map((item) => ({ value: item.name, label: item.name })), true)}</div>}
      {step === 3 && <div className="grid md:grid-cols-2 gap-gutter-md">{select('employment_category', 'Employment category', categories.map((item) => ({ value: item.code ?? '', label: item.name })), true)}{select('employment_status', 'Employment status', ['Permanent', 'Contract', 'Temporary', 'Probation', 'Retired', 'Other'].map((value) => ({ value, label: value })), true)}{isGovernment && <>{input('employer', 'Participating employer', 'text', true)}{select('state_of_employment', 'State of employment', states.map((item) => ({ value: item.name, label: item.name })), true)}{select('local_government_of_employment', 'Local government employer', employmentLgas.map((item) => ({ value: item.name, label: item.name })), true)}{input('department', 'Department', 'text', true)}{input('staff_id', 'Staff identification number', 'text', true)}{input('payroll_number', 'Payroll number')}{input('job_designation', 'Job designation', 'text', true)}{input('salary_grade_level', 'Salary grade level')}{input('employment_date', 'Employment date', 'date', true)}{input('employer_contact', 'Employer contact')}</>}{!isGovernment && !isBusiness && <>{input('employer', 'Employer name', 'text', true)}{input('job_designation', 'Job designation', 'text', true)}{input('employment_date', 'Employment date', 'date', true)}</>}{isBusiness && <>{input('business_name', 'Business name', 'text', true)}{input('business_address', 'Business address', 'text', true)}{input('business_duration_years', 'Business duration (years)', 'number', true)}{input('employer', 'Occupation', 'text', true)}</>}</div>}
      {step === 4 && <div className="flex flex-col gap-gutter-md"><div className="grid md:grid-cols-2 gap-gutter-md">{input('gross_monthly_salary', 'Gross monthly salary (NGN)', 'number', true)}{input('net_monthly_salary', 'Net monthly salary (NGN)', 'number', true)}{input('existing_loan_deductions', 'Existing loan deductions (NGN)', 'number')}{input('financial_commitments', 'Other commitments (NGN)', 'number')}{input('other_income', 'Other income (NGN)', 'number')}{select('bank_name', 'Bank', banks.map((item) => ({ value: item.name, label: item.name })), true)}{input('account_number', '10-digit account number', 'text', true)}{input('account_holder_name', 'Account holder name', 'text', true)}</div><label className="flex gap-2 items-center"><input type="checkbox" checked={Boolean(form.salary_account)} onChange={(event) => update('salary_account', event.target.checked)} />This is my salary account.</label><div className="rounded border p-gutter-md"><p className="font-label text-label-md">Estimated available monthly income</p><p className="font-headline text-title-lg">₦{estimatedAvailable.toLocaleString('en-NG', { minimumFractionDigits: 2 })}</p><p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">This is an estimate, not a loan eligibility or approval decision.</p></div></div>}
      {step === 5 && <div className="flex flex-col gap-gutter-md"><div className="grid md:grid-cols-2 gap-gutter-md">{input('nin', 'NIN (11 digits)', 'text')}{input('bvn', 'BVN (11 digits)', 'text')}{select('identity_type', 'Government ID type', ['National ID', 'International passport', 'Driver licence', 'Voter card'].map((value) => ({ value, label: value })))}{input('identity_number', 'ID number')}{input('identity_expiry_date', 'ID expiry date', 'date')}</div><p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Sensitive identity values are encrypted and masked after saving. They are not used as login verification.</p>{['government_id', 'proof_of_address', 'staff_id', 'payslip', 'passport_photo'].map((type) => <label key={type} className="rounded border p-gutter-md flex flex-col gap-1"><span className="font-label text-label-md">{type.replaceAll('_', ' ')} {['government_id', 'proof_of_address'].includes(type) ? '*' : '(optional)'}</span><input type="file" accept="application/pdf,image/jpeg,image/png" onChange={(event) => setDocuments((current) => ({ ...current, [type]: event.target.files?.[0] ?? null }))} /><span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">PDF, JPG or PNG · maximum 10 MB</span></label>)}</div>}
      {step === 6 && <div className="flex flex-col gap-gutter-md"><div className="grid md:grid-cols-2 gap-gutter-md">{input('kin_full_name', 'Next of kin full name', 'text', true)}{input('kin_relationship', 'Relationship', 'text', true)}{input('kin_phone', 'Phone number', 'tel', true)}{input('kin_alternative_phone', 'Alternative phone')}{input('kin_email', 'Email address', 'email')}{input('kin_occupation', 'Occupation')}</div>{input('kin_address', 'Residential address', 'text', true)}<label className="flex gap-2 items-center"><input type="checkbox" checked={Boolean(form.guarantor_enabled)} onChange={(event) => update('guarantor_enabled', event.target.checked)} />I need to add a guarantor for this onboarding.</label>{Boolean(form.guarantor_enabled) && <div className="rounded border p-gutter-md grid md:grid-cols-2 gap-gutter-md">{input('guarantor_full_name', 'Guarantor full name', 'text', true)}{input('guarantor_relationship', 'Relationship', 'text', true)}{input('guarantor_phone', 'Phone number', 'tel', true)}{input('guarantor_email', 'Email', 'email')}{input('guarantor_address', 'Address', 'text', true)}{input('guarantor_occupation', 'Occupation')}{input('guarantor_employer_or_business', 'Employer or business') }<label className="md:col-span-2 flex gap-2 items-start"><input type="checkbox" checked={Boolean(form.guarantor_consent)} onChange={(event) => update('guarantor_consent', event.target.checked)} /><span className="font-body text-body-sm">The guarantor has consented to this information being collected.</span></label></div>}</div>}
      {step === 7 && <div className="flex flex-col gap-gutter-md"><div className="grid md:grid-cols-2 gap-gutter-md">{[['Account', `${asText(form.first_name)} ${asText(form.last_name)} · ${asText(form.email)}`], ['Personal', `${asText(form.city)}, ${asText(form.state)} · ${asText(form.local_government)}`], ['Employment', `${asText(form.employment_category)} · ${asText(form.employer || form.business_name)}`], ['Financial', `${asText(form.bank_name)} · account ending ${asText(form.account_number).slice(-4)}`], ['Identity', `NIN/BVN recorded · ${Object.values(documents).filter(Boolean).length} document(s)`], ['Family', `${asText(form.kin_full_name)} · ${asText(form.kin_relationship)}`]].map(([title, value], index) => <div key={title} className="rounded border p-gutter-md"><div className="flex justify-between gap-2"><div><p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{title}</p><p className="font-title text-title-md">{value}</p></div><button type="button" onClick={() => setStep((index + 1) as Step)} className="font-label text-label-sm text-emerald-green">Edit</button></div></div>)}</div><div className="flex flex-col gap-2">{[['accuracy_accepted', 'I confirm that the information submitted is accurate.'], ['privacy_acknowledged', 'I acknowledge the Privacy Policy and data handling notice.'], ['verification_authorized', 'I authorize applicable identity and employment checks.'], ['credit_check_authorized', 'I authorize a credit information check where legally applicable (optional).']].map(([key, label]) => <label key={key} className="flex gap-2 items-start"><input type="checkbox" checked={Boolean(form[key])} onChange={(event) => update(key, event.target.checked)} /><span className="font-body text-body-sm">{label}</span></label>)}</div></div>}
      <div className="flex flex-col sm:flex-row gap-2 pt-gutter-md"><button type="button" onClick={saveLater} disabled={busy || !isAuthenticated} className="flex-1 py-3 rounded fs-btn-secondary">Save and Continue Later</button><button type="button" onClick={step === 7 ? submit : saveStep} disabled={busy} className="flex-1 py-3 rounded fs-btn-primary">{busy ? 'Saving…' : step === 7 ? 'Submit Registration' : step === 1 ? 'Create Account and Continue' : 'Save and Continue'}</button></div></section><footer className="max-w-4xl w-full mx-auto mt-auto pt-gutter-xl flex justify-between font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant"><span>Atbridge Loan · Secure onboarding</span><button type="button" onClick={() => pushToast('Support: support@atbridge.local · +234 800 ATBRIDGE', 'info')}>Help &amp; Support</button></footer></main></div></div>;
};
