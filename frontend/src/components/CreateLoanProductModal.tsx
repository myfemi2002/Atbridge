import React, { useEffect, useRef, useState } from 'react';
import type { LoanProduct } from '../lib/api';

export interface LoanProductFormState {
  name: string;
  slug: string;
  min_amount: string;
  max_amount: string;
  annual_rate: string;
  term_months: string;
  description: string;
}

interface CreateLoanProductModalProps {
  open: boolean;
  product: LoanProductFormState;
  setProduct: React.Dispatch<React.SetStateAction<LoanProductFormState>>;
  saving: boolean;
  error: string;
  onSubmit: (event: React.FormEvent<HTMLFormElement>) => void;
  onClose: () => void;
  triggerRef: React.RefObject<HTMLButtonElement | null>;
}

export const CreateLoanProductModal: React.FC<CreateLoanProductModalProps> = ({
  open,
  product,
  setProduct,
  saving,
  error,
  onSubmit,
  onClose,
  triggerRef,
}) => {
  const [confirmDiscard, setConfirmDiscard] = useState(false);
  const dialogRef = useRef<HTMLDivElement>(null);
  const firstFieldRef = useRef<HTMLInputElement>(null);
  const hasChanges = Object.values(product).some((value) => value.trim() !== '');

  useEffect(() => {
    if (!open) return undefined;
    const previousBodyOverflow = document.body.style.overflow;
    const content = document.querySelector<HTMLElement>('.dashboard-content');
    const previousContentOverflow = content?.style.overflow;
    document.body.style.overflow = 'hidden';
    if (content) content.style.overflow = 'hidden';
    firstFieldRef.current?.focus();

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape' && !saving) requestClose();
      if (event.key === 'Tab' && dialogRef.current) {
        const focusable = Array.from(dialogRef.current.querySelectorAll<HTMLElement>('button, input, textarea'))
          .filter((element) => !element.hasAttribute('disabled'));
        if (focusable.length === 0) return;
        const first = focusable[0];
        const last = focusable[focusable.length - 1];
        if (event.shiftKey && document.activeElement === first) {
          event.preventDefault();
          last.focus();
        } else if (!event.shiftKey && document.activeElement === last) {
          event.preventDefault();
          first.focus();
        }
      }
    };
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.body.style.overflow = previousBodyOverflow;
      if (content) content.style.overflow = previousContentOverflow ?? '';
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open, saving]);

  useEffect(() => {
    if (!open) {
      setConfirmDiscard(false);
      return;
    }
    firstFieldRef.current?.focus();
  }, [open]);

  const requestClose = () => {
    if (saving) return;
    if (hasChanges) {
      setConfirmDiscard(true);
      return;
    }
    onClose();
    triggerRef.current?.focus();
  };

  const discardAndClose = () => {
    setConfirmDiscard(false);
    onClose();
    triggerRef.current?.focus();
  };

  if (!open) return null;

  const update = (field: keyof LoanProductFormState, value: string) => {
    setProduct((current) => ({ ...current, [field]: value }));
  };

  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center bg-slate-950/55 p-4 sm:p-6" role="presentation">
      <div
        ref={dialogRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="create-loan-product-title"
        className="flex max-h-[90vh] w-full max-w-[700px] flex-col overflow-hidden rounded-2xl border fs-modal shadow-2xl"
      >
        <div className="flex shrink-0 items-start justify-between border-b px-5 py-4 sm:px-6">
          <div className="flex items-start gap-3">
            <span className="material-symbols-outlined mt-0.5 text-3xl text-emerald-700" aria-hidden="true">layers</span>
            <div>
              <h2 id="create-loan-product-title" className="font-headline text-headline-md">Create Loan Product</h2>
              <p className="font-body text-body-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Configure a new lending product.</p>
            </div>
          </div>
          <button type="button" onClick={requestClose} disabled={saving} aria-label="Close create loan product dialog" className="rounded-lg p-2 hover:bg-slate-100 disabled:opacity-40 dark:hover:bg-white/10">
            <span className="material-symbols-outlined" aria-hidden="true">close</span>
          </button>
        </div>

        <form onSubmit={onSubmit} className="flex min-h-0 flex-1 flex-col">
          <div className="min-h-0 flex-1 overflow-y-auto px-5 py-5 sm:px-6">
            {error && <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3 py-2.5 text-sm text-red-800" role="alert">{error}</div>}
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <label className="font-label text-label-sm">Product Name <span className="text-red-600">*</span>
                <input ref={firstFieldRef} required value={product.name} onChange={(event) => update('name', event.target.value)} placeholder="e.g. Business Loan" className="mt-1 w-full rounded-lg border fs-input px-3 py-2.5" />
              </label>
              <label className="font-label text-label-sm">Product Code <span className="text-red-600">*</span>
                <input required pattern="[a-z0-9-]+" value={product.slug} onChange={(event) => update('slug', event.target.value)} placeholder="e.g. business-loan" className="mt-1 w-full rounded-lg border fs-input px-3 py-2.5 font-mono" />
              </label>
              <label className="font-label text-label-sm sm:col-span-2">Short Description
                <textarea value={product.description} onChange={(event) => update('description', event.target.value)} placeholder="Brief description of the loan product..." className="mt-1 min-h-24 w-full rounded-lg border fs-input px-3 py-2.5" />
              </label>
              <label className="font-label text-label-sm">Minimum Amount (₦) <span className="text-red-600">*</span>
                <input required type="number" min="1" value={product.min_amount} onChange={(event) => update('min_amount', event.target.value)} className="mt-1 w-full rounded-lg border fs-input px-3 py-2.5" />
              </label>
              <label className="font-label text-label-sm">Maximum Amount (₦) <span className="text-red-600">*</span>
                <input required type="number" min="1" value={product.max_amount} onChange={(event) => update('max_amount', event.target.value)} className="mt-1 w-full rounded-lg border fs-input px-3 py-2.5" />
              </label>
              <label className="font-label text-label-sm">Tenor (Months) <span className="text-red-600">*</span>
                <input required type="number" min="1" max="120" value={product.term_months} onChange={(event) => update('term_months', event.target.value)} className="mt-1 w-full rounded-lg border fs-input px-3 py-2.5" />
              </label>
              <label className="font-label text-label-sm">Interest Rate (%) <span className="text-red-600">*</span>
                <input required type="number" min="0" step="0.01" value={product.annual_rate} onChange={(event) => update('annual_rate', event.target.value)} className="mt-1 w-full rounded-lg border fs-input px-3 py-2.5" />
              </label>
            </div>
            <p className="mt-5 rounded-lg bg-slate-50 px-3 py-2.5 text-xs text-slate-600 dark:bg-white/5 dark:text-slate-300">Saving will make this product active and available for customer loan applications immediately.</p>
          </div>

          <div className="flex shrink-0 justify-end gap-3 border-t px-5 py-4 sm:px-6">
            <button type="button" onClick={requestClose} disabled={saving} className="rounded-lg border px-4 py-2.5 font-label text-label-md disabled:opacity-40">Cancel</button>
            <button type="submit" disabled={saving} className="rounded-lg bg-emerald-800 px-4 py-2.5 font-label text-label-md text-white hover:bg-emerald-900 disabled:opacity-60"><span className="material-symbols-outlined mr-1 align-middle text-[18px]" aria-hidden="true">{saving ? 'progress_activity' : 'save'}</span>{saving ? 'Saving…' : 'Save'}</button>
          </div>
        </form>

        {confirmDiscard && (
          <div className="absolute inset-0 flex items-center justify-center bg-slate-950/35 p-5" role="alertdialog" aria-modal="true" aria-labelledby="discard-loan-product-title">
            <div className="w-full max-w-sm rounded-xl border fs-modal p-5 shadow-xl">
              <h3 id="discard-loan-product-title" className="font-headline text-title-lg">Discard unsaved changes?</h3>
              <p className="mt-2 text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Your loan product details will be lost.</p>
              <div className="mt-5 flex justify-end gap-2"><button type="button" onClick={() => setConfirmDiscard(false)} className="rounded-lg border px-3 py-2 font-label text-label-sm">Keep editing</button><button type="button" onClick={discardAndClose} className="rounded-lg bg-red-700 px-3 py-2 font-label text-label-sm text-white">Discard</button></div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

interface LoanProductManagementModalProps {
  open: boolean;
  products: LoanProduct[];
  onClose: () => void;
  onStatusChange: (productId: number, action: 'publish' | 'activate' | 'deactivate' | 'archive') => void;
  updatingProductId: number | null;
}

export const LoanProductManagementModal: React.FC<LoanProductManagementModalProps> = ({ open, products, onClose, onStatusChange, updatingProductId }) => {
  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[80] flex items-center justify-center bg-slate-950/55 p-4" role="presentation">
      <div role="dialog" aria-modal="true" aria-labelledby="manage-loan-products-title" className="flex max-h-[85vh] w-full max-w-[760px] flex-col overflow-hidden rounded-2xl border fs-modal shadow-2xl">
        <div className="flex shrink-0 items-start justify-between border-b px-5 py-4 sm:px-6">
          <div><h2 id="manage-loan-products-title" className="font-headline text-headline-md">Manage Loan Products</h2><p className="text-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">Review product status and lifecycle actions.</p></div>
          <button type="button" onClick={onClose} aria-label="Close loan product management" className="rounded-lg p-2 hover:bg-slate-100 dark:hover:bg-white/10"><span className="material-symbols-outlined" aria-hidden="true">close</span></button>
        </div>
        <div className="min-h-0 flex-1 overflow-y-auto p-5 sm:p-6">
          {products.length === 0 ? <p className="py-10 text-center text-sm text-slate-500">No loan products have been created yet.</p> : <div className="space-y-3">{products.map((product) => { const updating = updatingProductId === product.id; const disabled = updatingProductId !== null; return <article key={product.id} className="rounded-xl border p-4"><div className="flex flex-wrap items-start justify-between gap-3"><div><h3 className="font-title text-title-lg">{product.name}</h3><p className="font-mono text-mono-sm">{product.slug}</p></div><span className="rounded-full bg-emerald-50 px-2.5 py-1 text-xs font-semibold capitalize text-emerald-800">{product.status ?? (product.is_published ? 'published' : 'draft')}</span></div><p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{product.description || 'No description provided.'}</p><div className="mt-3 flex flex-wrap gap-2"><button type="button" disabled={disabled} onClick={() => onStatusChange(product.id, 'publish')} className="rounded-lg bg-emerald-800 px-3 py-2 text-xs font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60">{updating ? 'Saving…' : 'Publish'}</button><button type="button" disabled={disabled} onClick={() => onStatusChange(product.id, product.status === 'active' ? 'deactivate' : 'activate')} className="rounded-lg border px-3 py-2 text-xs font-semibold disabled:cursor-not-allowed disabled:opacity-60">{updating ? 'Saving…' : product.status === 'active' ? 'Deactivate' : 'Activate'}</button><button type="button" disabled={disabled} onClick={() => onStatusChange(product.id, 'archive')} className="rounded-lg border border-red-200 px-3 py-2 text-xs font-semibold text-red-700 disabled:cursor-not-allowed disabled:opacity-60">{updating ? 'Saving…' : 'Archive'}</button></div></article>; })}</div>}
        </div>
      </div>
    </div>
  );
};
