import React, { useMemo, useState } from 'react';
import { BrandLogo } from '../components/BrandLogo';
import { useApp } from '../context/AppContext';
import { activateCustomerAccount, ApiError } from '../lib/api';

export const CustomerActivationPage: React.FC = () => {
  const { navigate, activeThemeConfig, pushToast } = useApp();
  const token = useMemo(() => new URLSearchParams(window.location.search).get('token') ?? '', []);
  const [password, setPassword] = useState('');
  const [confirmation, setConfirmation] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    if (!token) { setError('This activation link is missing or invalid.'); return; }
    if (password.length < 8) { setError('Use a password with at least 8 characters.'); return; }
    if (password !== confirmation) { setError('The passwords do not match.'); return; }
    setSubmitting(true);
    try {
      await activateCustomerAccount(token, password);
      pushToast('Your account is ready. Sign in with your new password.');
      navigate('login');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to activate the account.');
    } finally { setSubmitting(false); }
  };

  return <main className="min-h-screen grid place-items-center bg-light-background dark:bg-dark-background px-4 py-10 text-light-on-background dark:text-dark-on-background">
    <section className="w-full max-w-md fs-card border p-6 shadow-lg">
      <button type="button" onClick={() => navigate('home')} className="mb-8 flex items-center gap-3 text-left"><BrandLogo compact /><span className="font-headline text-title-lg">{activeThemeConfig.branding.brandName}</span></button>
      <h1 className="font-headline text-headline-md">Activate your customer account</h1>
      <p className="mt-2 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Choose a password to complete the secure account setup.</p>
      <form onSubmit={submit} className="mt-6 flex flex-col gap-4">
        <label className="flex flex-col gap-1 text-sm font-semibold"><span>New password</span><input type="password" autoComplete="new-password" value={password} onChange={(event) => setPassword(event.target.value)} className="rounded border fs-input px-3 py-2.5" /></label>
        <label className="flex flex-col gap-1 text-sm font-semibold"><span>Confirm password</span><input type="password" autoComplete="new-password" value={confirmation} onChange={(event) => setConfirmation(event.target.value)} className="rounded border fs-input px-3 py-2.5" /></label>
        {error && <p role="alert" className="rounded bg-red-50 px-3 py-2 text-sm text-red-700">{error}</p>}
        <button type="submit" disabled={submitting || !token} className="rounded fs-btn-primary px-4 py-3 font-semibold disabled:opacity-60">{submitting ? 'Activating…' : 'Activate account'}</button>
      </form>
    </section>
  </main>;
};
