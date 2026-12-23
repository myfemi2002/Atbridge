import React, { useState } from 'react';
import { useApp } from '../context/AppContext';
import { ApiError, getOnboarding, loginCustomer, loginStaff, requestPasswordReset } from '../lib/api';

export const CustomerLoginPage: React.FC<{ adminOnly?: boolean }> = ({ adminOnly = false }) => {
  const { navigate, theme, toggleTheme, activeThemeConfig, pushToast } = useApp();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showPwd, setShowPwd] = useState(false);
  const [rememberDevice, setRememberDevice] = useState(true);
  const [forgotOpen, setForgotOpen] = useState(false);
  const [resetEmail, setResetEmail] = useState('');
  const [resetSubmitting, setResetSubmitting] = useState(false);
  const staffMode = adminOnly;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email.trim() || !password.trim()) {
      pushToast('Please enter your email address and password.', 'warning');
      return;
    }
    setIsSubmitting(true);
    try {
      const user = staffMode ? await loginStaff(email.trim(), password) : await loginCustomer(email.trim(), password);
      pushToast(`Welcome back, ${user.first_name}.`);
      if (user.role === 'customer') {
        // A customer account is created at registration step 1. Do not let that
        // account bypass the remaining onboarding steps after a later login.
        try {
          const onboarding = await getOnboarding();
          if (onboarding.progress.status !== 'submitted') {
            pushToast('Your registration is incomplete. Continue from where you stopped.', 'info');
            navigate('register');
            return;
          }
        } catch {
          // If the progress lookup is temporarily unavailable, retain the
          // normal login path rather than locking the customer out.
        }
        navigate('dashboard', { customerSection: 'dashboard' });
      } else if (['loan_officer', 'credit_officer', 'approving_officer'].includes(user.role)) {
        navigate('admin', { adminSection: 'loan-applications' });
      } else {
        navigate('admin', { adminSection: 'dashboard' });
      }
    } catch (error) {
      pushToast(error instanceof ApiError ? error.message : 'Unable to sign in right now.', 'warning');
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-12 bg-light-background dark:bg-dark-background text-light-on-background dark:text-dark-on-background">
      {/* Left Brand Panel */}
      <aside className="hidden lg:flex lg:col-span-5 fs-brand-panel border-r p-gutter-xl flex-col justify-between">
        <button
          type="button"
          onClick={() => navigate('home')}
          className="flex items-center gap-gutter-sm text-left"
        >
          <div className="w-10 h-10 rounded bg-white text-deep-emerald dark:bg-[var(--color-primary)] dark:text-[var(--color-primary-foreground)] flex items-center justify-center font-headline text-title-lg font-bold">
            <span>{(activeThemeConfig.branding.brandName || 'F')[0]}</span>
          </div>
          <div>
            <span className="font-headline text-title-lg text-[var(--color-brand-panel-text)] block leading-none">
              {activeThemeConfig.branding.brandName}
            </span>
            <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
              {activeThemeConfig.branding.tagline}
            </span>
          </div>
        </button>

        <div className="my-auto flex flex-col gap-gutter-md max-w-sm">
          <h2 className="font-headline text-headline-lg text-[var(--color-brand-panel-text)]">
            Secure access to your Naira accounts, savings &amp; loans.
          </h2>
          <p className="font-body text-body-md text-[var(--color-brand-panel-muted)]">
            Sign in with your registered email and password. Never share your password
            or 6-digit transaction PIN with anyone.
          </p>
        </div>

        <span className="font-label text-label-sm text-[var(--color-brand-panel-muted)]">
          © 2026 Atbridge Loan
        </span>
      </aside>

      {/* Right Login Form */}
      <main className="lg:col-span-7 bg-light-surface dark:bg-dark-surface flex flex-col justify-between p-gutter-lg md:p-gutter-xl">
        <header className="flex items-center justify-between">
          <button
            type="button"
            onClick={() => navigate('home')}
            className="inline-flex items-center gap-1.5 text-light-on-surface-variant dark:text-dark-on-surface-variant hover:text-light-primary dark:hover:text-dark-on-primary-container font-label text-label-lg"
          >
            <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
              arrow_back
            </span>
            <span>Back to Website</span>
          </button>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Switch theme"
              className="w-10 h-10 rounded border border-light-outline dark:border-dark-outline bg-light-background dark:bg-dark-background text-light-on-surface dark:text-dark-on-surface flex items-center justify-center"
            >
              <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
                {theme === 'dark' ? 'light_mode' : 'dark_mode'}
              </span>
            </button>
          </div>
        </header>

        <div className="max-w-md w-full mx-auto my-auto py-gutter-xl flex flex-col gap-gutter-lg">
          <div>
            <h1 className="font-headline text-headline-lg text-light-on-surface dark:text-dark-on-surface">
              Welcome back
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant mt-1">
              Sign in to your {staffMode ? 'Atbridge Loan staff' : 'Atbridge Loan customer'} account.
            </p>
          </div>

          <form className="flex flex-col gap-gutter-md" onSubmit={handleSubmit}>
            <label className="flex flex-col gap-1">
              <span className="font-label text-label-lg text-light-on-surface dark:text-dark-on-surface">
                Email Address
              </span>
              <input
                type="email"
                autoComplete="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                className="w-full rounded border fs-input font-body text-body-md px-3.5 py-2.5"
              />
            </label>

            <label className="flex flex-col gap-1">
              <div className="flex items-center justify-between">
                <span className="font-label text-label-lg text-light-on-surface dark:text-dark-on-surface">
                  Password
                </span>
                <button
                  type="button"
                  onClick={() => setForgotOpen(true)}
                  className="font-label text-label-sm text-[var(--color-link)] hover:underline"
                >
                  Forgot Password?
                </button>
              </div>
              <div className="relative flex items-center">
                <input
                  type={showPwd ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded border fs-input font-body text-body-md px-3.5 py-2.5 pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPwd((v) => !v)}
                  aria-label="Show or hide password"
                  className="absolute right-3 text-light-on-surface-variant dark:text-dark-on-surface-variant"
                >
                  <span className="material-symbols-outlined text-[18px]" aria-hidden="true">
                    {showPwd ? 'visibility_off' : 'visibility'}
                  </span>
                </button>
              </div>
            </label>

            <label className="flex items-center gap-2 cursor-pointer">
              <input
                type="checkbox"
                checked={rememberDevice}
                onChange={(e) => setRememberDevice(e.target.checked)}
                className="rounded border-light-outline dark:border-dark-outline text-[var(--color-primary)]"
              />
              <span className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
                Remember this device
              </span>
            </label>

            <button
              type="submit"
              className="w-full py-3 rounded fs-btn-primary text-center font-label text-label-lg"
            >
              {isSubmitting ? 'Signing in…' : 'Sign In'}
            </button>

            {!staffMode && (
              <p className="font-body text-body-md text-center text-light-on-surface-variant dark:text-dark-on-surface-variant">
                New to {activeThemeConfig.branding.brandName}?{' '}
                <button
                  type="button"
                  onClick={() => navigate('register')}
                  className="font-label text-label-lg text-[var(--color-link)] hover:underline"
                >
                  Create Account
                </button>
              </p>
            )}
          </form>
        </div>

        <footer className="flex items-center justify-between pt-gutter-md border-t border-light-outline dark:border-dark-outline">
          <button
            type="button"
            onClick={() =>
              pushToast('Customer Support: +234 800 ATBRIDGE • support@atbridge.local', 'info')
            }
            className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant hover:underline"
          >
            Help &amp; Support
          </button>
          <span className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">
            Protected Account Access
          </span>
        </footer>
      </main>

      {/* Forgot Password Modal */}
      {forgotOpen && (
        <div
          role="dialog"
          aria-modal="true"
          aria-label="Reset password"
          className="fixed inset-0 z-50 bg-black/60 flex items-center justify-center p-gutter-md"
        >
          <div className="w-full max-w-md rounded-md fs-modal border p-gutter-lg flex flex-col gap-gutter-md shadow-xl">
            <h2 className="font-headline text-title-lg">Reset Password</h2>
            <p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">
              Enter your registered email address to request password recovery instructions.
            </p>
            <input
              type="email"
              value={resetEmail}
              onChange={(e) => setResetEmail(e.target.value)}
              className="rounded border fs-input px-3 py-2 font-mono text-mono-md"
            />
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setForgotOpen(false)}
                className="px-4 py-2 rounded border fs-btn-secondary font-label text-label-lg"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={async () => {
                  if (!resetEmail.trim()) {
                    pushToast('Enter your email address first.', 'warning');
                    return;
                  }
                  setResetSubmitting(true);
                  try {
                    await requestPasswordReset(resetEmail.trim());
                    pushToast('If an account matches, recovery instructions will be sent.', 'info');
                    setForgotOpen(false);
                  } catch {
                    pushToast('Recovery could not be requested right now.', 'warning');
                  } finally {
                    setResetSubmitting(false);
                  }
                }}
                className="px-4 py-2 rounded fs-btn-primary font-label text-label-lg"
              >
                {resetSubmitting ? 'Sending…' : 'Send Instructions'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

