import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useApp } from '../context/AppContext';
import { ApiError, createAdminOfferLetterTemplate, duplicateAdminOfferLetterTemplate, fetchAdminLoanProducts, fetchAdminOfferLetterTemplate, fetchAdminOfferLetterTemplates, archiveAdminOfferLetterTemplate, OfferLetterTemplate, previewAdminOfferLetterTemplate, publishAdminOfferLetterTemplate, updateAdminOfferLetterTemplate } from '../lib/api';

const variables = [
  'company_name', 'company_address', 'offer_date', 'customer_full_name', 'home_address', 'shop_address', 'phone_number',
  'loan_amount', 'loan_purpose', 'loan_tenor', 'interest_rate', 'interest_calculation_method', 'interest_rate_period',
  'management_fee', 'late_repayment_penalty', 'repayment_source', 'repayment_frequency', 'collateral_details',
  'signatory_name', 'signatory_designation', 'offer_validity', 'customer_signature', 'acceptance_date', 'witness_name',
  'witness_signature', 'witness_date', 'witness_address',
];

const statusClass = (status: string) => ({ published: 'bg-emerald-100 text-emerald-800', draft: 'bg-amber-100 text-amber-800', archived: 'bg-slate-200 text-slate-700' }[status] ?? 'bg-slate-100 text-slate-700');
const cleanError = (error: unknown, fallback: string) => error instanceof ApiError ? error.message : fallback;

const TemplateHeader: React.FC<{ title: string; description: string; actions?: React.ReactNode }> = ({ title, description, actions }) => <div className="flex flex-wrap items-start justify-between gap-4"><div><h1 className="font-headline text-headline-lg">{title}</h1><p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{description}</p></div>{actions}</div>;

export const AdminOfferLetterTemplatesPage: React.FC = () => {
  const { navigate, pushToast } = useApp();
  const [templates, setTemplates] = useState<OfferLetterTemplate[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<number | null>(null);
  const load = () => { setLoading(true); fetchAdminOfferLetterTemplates().then(setTemplates).catch((error) => pushToast(cleanError(error, 'Unable to load offer-letter templates.'), 'warning')).finally(() => setLoading(false)); };
  useEffect(load, []);
  const run = async (id: number, action: 'duplicate' | 'publish' | 'archive' | 'preview') => {
    setBusy(id);
    try {
      if (action === 'duplicate') { await duplicateAdminOfferLetterTemplate(id); pushToast('Template duplicated as a draft.'); load(); }
      if (action === 'publish') { await publishAdminOfferLetterTemplate(id); pushToast('Template published and assigned to its product.'); load(); }
      if (action === 'archive') { await archiveAdminOfferLetterTemplate(id); pushToast('Template archived.'); load(); }
      if (action === 'preview') { const popup = window.open('', '_blank'); const blob = await previewAdminOfferLetterTemplate(id); const url = URL.createObjectURL(blob); if (popup) popup.location.href = url; else window.open(url, '_blank'); }
    } catch (error) { pushToast(cleanError(error, 'The template action could not be completed.'), 'warning'); }
    finally { setBusy(null); }
  };
  return <div className="flex flex-col gap-6">
    <TemplateHeader title="Offer Letter Templates" description="Edit, review, version and publish the legal offer-letter content used for approved loans." actions={<button type="button" onClick={() => navigate('admin', { adminSection: 'offer-letter-template-create' })} className="rounded-lg bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white">+ New template</button>} />
    <section className="fs-card rounded-xl border p-5 shadow-sm">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3"><div><h2 className="font-title text-title-lg">Manage Templates</h2><p className="text-sm text-slate-500">Published versions are used for new approved offers. Issued documents remain immutable.</p></div><span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-600">{templates.length} template{templates.length === 1 ? '' : 's'}</span></div>
      {loading ? <p className="py-12 text-center text-sm text-slate-500">Loading templates…</p> : templates.length === 0 ? <div className="rounded-lg border border-dashed p-12 text-center text-sm text-slate-500">No templates yet. Create one to begin.</div> : <div className="overflow-x-auto"><table className="w-full min-w-[780px] text-left text-sm"><thead><tr className="border-b text-xs uppercase tracking-wide text-slate-500"><th className="px-3 py-3">Template</th><th className="px-3 py-3">Assigned product</th><th className="px-3 py-3">Version</th><th className="px-3 py-3">Status</th><th className="px-3 py-3">Updated</th><th className="px-3 py-3 text-right">Actions</th></tr></thead><tbody>{templates.map((template) => <tr key={template.id} className="border-b last:border-0"><td className="px-3 py-4"><p className="font-semibold">{template.name}</p><p className="mt-1 max-w-sm text-xs text-slate-500">{template.description || 'No description'}</p></td><td className="px-3 py-4">{template.assigned_product_name ?? <span className="text-slate-400">Unassigned</span>}</td><td className="px-3 py-4">v{template.current_version ?? '—'}</td><td className="px-3 py-4"><span className={`rounded-full px-2.5 py-1 text-xs font-semibold ${statusClass(template.status)}`}>{template.status}</span></td><td className="px-3 py-4 text-xs text-slate-500">{new Date(template.updated_at).toLocaleString('en-NG')}</td><td className="px-3 py-4"><div className="flex justify-end gap-2"><button type="button" onClick={() => navigate('admin', { adminSection: 'offer-letter-template-edit', adminOfferLetterTemplateId: template.id, adminOfferLetterTemplateEdit: true })} className="rounded-lg border px-2.5 py-1.5 text-xs">Edit</button><button type="button" disabled={busy === template.id} onClick={() => run(template.id, 'preview')} className="rounded-lg border px-2.5 py-1.5 text-xs">Preview PDF</button><button type="button" disabled={busy === template.id} onClick={() => run(template.id, 'duplicate')} className="rounded-lg border px-2.5 py-1.5 text-xs">Duplicate</button>{template.status === 'draft' && <button type="button" disabled={busy === template.id} onClick={() => run(template.id, 'publish')} className="rounded-lg bg-emerald-800 px-2.5 py-1.5 text-xs font-semibold text-white">Publish</button>}{template.status !== 'archived' && <button type="button" disabled={busy === template.id} onClick={() => run(template.id, 'archive')} className="rounded-lg border border-red-200 px-2.5 py-1.5 text-xs text-red-700">Archive</button>}</div></td></tr>)}</tbody></table></div>}
    </section>
  </div>;
};

const initialContent = '<h1>LETTER OF OFFER</h1><p>Enter the approved offer-letter wording here. Use the variable menu to insert mapped customer and loan values.</p>';

export const AdminOfferLetterTemplateEditorPage: React.FC<{ templateId?: number | null }> = ({ templateId }) => {
  const { navigate, pushToast } = useApp();
  const [template, setTemplate] = useState<OfferLetterTemplate | null>(null);
  const [products, setProducts] = useState<Array<{ id: number; name: string }>>([]);
  const [name, setName] = useState('New Offer Letter Template');
  const [description, setDescription] = useState('');
  const [productIds, setProductIds] = useState<number[]>([]);
  const [defaultProductIds, setDefaultProductIds] = useState<number[]>([]);
  const productId = productIds[0] ? String(productIds[0]) : '';
  const setProductId = (value: string) => setProductIds(value ? [Number(value)] : []);
  const [content, setContent] = useState(initialContent);
  const [loading, setLoading] = useState(Boolean(templateId));
  const [saving, setSaving] = useState(false);
  const editorRef = useRef<HTMLDivElement>(null);
  useEffect(() => { fetchAdminLoanProducts().then((items) => setProducts(items.map((item) => ({ id: item.id, name: item.name })))).catch(() => undefined); }, []);
  useEffect(() => { if (!templateId) return; setLoading(true); fetchAdminOfferLetterTemplate(templateId).then((item) => { setTemplate(item); setName(item.name); setDescription(item.description); const assigned = item.assigned_products?.length ? item.assigned_products : (item.assigned_product_id ? [{ id: item.assigned_product_id, name: item.assigned_product_name ?? '', is_default: true }] : []); setProductIds(assigned.map((product) => product.id)); setDefaultProductIds(assigned.filter((product) => product.is_default).map((product) => product.id)); setContent(item.versions[0]?.content_html ?? initialContent); }).catch((error) => pushToast(cleanError(error, 'Unable to load this template.'), 'warning')).finally(() => setLoading(false)); }, [templateId]);
  useEffect(() => { if (editorRef.current && editorRef.current.innerHTML !== content) editorRef.current.innerHTML = content; }, [content]);
  const exec = (command: string, value?: string) => { editorRef.current?.focus(); document.execCommand(command, false, value); setContent(editorRef.current?.innerHTML ?? content); };
  const insertVariable = (value: string) => { if (!value) return; exec('insertText', `{{${value}}}`); };
  const save = async () => {
    const html = editorRef.current?.innerHTML ?? content;
    if (!name.trim() || !html.trim()) { pushToast('Enter a template name and content.', 'warning'); return; }
    setSaving(true);
    try {
      const payload = { name: name.trim(), description: description.trim(), assigned_product_ids: productIds, default_product_ids: defaultProductIds, content_html: html };
      const saved = templateId ? await updateAdminOfferLetterTemplate(templateId, payload) : await createAdminOfferLetterTemplate(payload);
      pushToast(templateId ? 'Template draft saved as a new version.' : 'Template created as a draft.');
      navigate('admin', { adminSection: 'offer-letter-templates', adminOfferLetterTemplateId: null, adminOfferLetterTemplateEdit: false });
      return saved;
    } catch (error) { pushToast(cleanError(error, 'Unable to save the template.'), 'warning'); }
    finally { setSaving(false); }
  };
  const preview = async () => { const popup = window.open('', '_blank'); try { const blob = await previewAdminOfferLetterTemplate(templateId ?? template?.id ?? 0, editorRef.current?.innerHTML ?? content); const url = URL.createObjectURL(blob); if (popup) popup.location.href = url; else window.open(url, '_blank'); } catch (error) { popup?.close(); pushToast(cleanError(error, 'Unable to generate preview. Save the template first.'), 'warning'); } };
  const currentVersion = useMemo(() => template?.versions[0], [template]);
  if (loading) return <div className="fs-card rounded-xl border p-8 text-sm text-slate-500">Loading template…</div>;
  return <div className="flex flex-col gap-5">
    <section className="fs-card rounded-xl border p-4 shadow-sm"><p className="text-sm font-semibold">Template assignments</p><p className="mt-1 text-xs text-slate-500">The legacy product selector below remains available; use these controls to assign this template to multiple products and choose defaults.</p><div className="mt-3 flex flex-wrap gap-3">{products.map((product) => <label key={product.id} className="flex items-center gap-2 text-xs"><input type="checkbox" checked={productIds.includes(product.id)} onChange={(event) => { setProductIds((current) => event.target.checked ? [...current, product.id] : current.filter((id) => id !== product.id)); if (!event.target.checked) setDefaultProductIds((current) => current.filter((id) => id !== product.id)); }} />{product.name}{productIds.includes(product.id) && <input aria-label={`Default for ${product.name}`} title="Default for this product" type="checkbox" checked={defaultProductIds.includes(product.id)} onChange={(event) => setDefaultProductIds((current) => event.target.checked ? [...current, product.id] : current.filter((id) => id !== product.id))} />}</label>)}</div>
    </section>
    <TemplateHeader title={templateId ? 'Edit Offer Letter Template' : 'Create Offer Letter Template'} description="Draft the wording, insert approved variables, and preview the exact A4 document before publishing." actions={<div className="flex gap-2"><button type="button" onClick={() => navigate('admin', { adminSection: 'offer-letters', adminOfferLetterTemplateId: null })} className="rounded-lg border px-4 py-2 text-sm">Cancel</button><button type="button" onClick={preview} className="rounded-lg border px-4 py-2 text-sm">Preview PDF</button><button type="button" onClick={save} disabled={saving} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-60">{saving ? 'Saving…' : 'Save draft'}</button></div>} />
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1fr)_320px]">
      <section className="fs-card rounded-xl border p-5 shadow-sm"><div className="grid gap-4 md:grid-cols-2"><label className="text-sm font-semibold">Template name<input value={name} onChange={(event) => setName(event.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2 font-normal" /></label><label className="text-sm font-semibold">Assigned loan product<select value={productId} onChange={(event) => setProductId(event.target.value)} className="mt-1 w-full rounded-lg border px-3 py-2 font-normal"><option value="">Unassigned draft</option>{products.map((product) => <option key={product.id} value={product.id}>{product.name}</option>)}</select></label></div><label className="mt-4 block text-sm font-semibold">Description<textarea value={description} onChange={(event) => setDescription(event.target.value)} rows={2} className="mt-1 w-full rounded-lg border px-3 py-2 font-normal" placeholder="Explain the product, source and approval notes." /></label><div className="mt-5 flex flex-wrap items-center gap-1 rounded-lg border bg-slate-50 p-2 dark:bg-slate-900"><button type="button" onClick={() => exec('bold')} className="rounded px-2 py-1 text-sm font-bold hover:bg-white">B</button><button type="button" onClick={() => exec('italic')} className="rounded px-2 py-1 text-sm italic hover:bg-white">I</button><button type="button" onClick={() => exec('underline')} className="rounded px-2 py-1 text-sm underline hover:bg-white">U</button><button type="button" onClick={() => exec('insertUnorderedList')} className="rounded px-2 py-1 text-sm hover:bg-white">• List</button><button type="button" onClick={() => exec('insertOrderedList')} className="rounded px-2 py-1 text-sm hover:bg-white">1. List</button><button type="button" onClick={() => exec('formatBlock', 'h2')} className="rounded px-2 py-1 text-sm hover:bg-white">Heading</button><button type="button" onClick={() => exec('justifyLeft')} className="rounded px-2 py-1 text-sm hover:bg-white">Left</button><button type="button" onClick={() => exec('justifyCenter')} className="rounded px-2 py-1 text-sm hover:bg-white">Center</button><button type="button" onClick={() => exec('undo')} className="rounded px-2 py-1 text-sm hover:bg-white">Undo</button><button type="button" onClick={() => exec('redo')} className="rounded px-2 py-1 text-sm hover:bg-white">Redo</button><select defaultValue="" onChange={(event) => { insertVariable(event.target.value); event.currentTarget.value = ''; }} className="ml-auto rounded border px-2 py-1 text-xs"><option value="">Insert variable…</option>{variables.map((item) => <option key={item} value={item}>{`{{${item}}}`}</option>)}</select></div><div className="mt-4 overflow-auto rounded-lg border bg-slate-100 p-4 dark:bg-slate-950"><div ref={editorRef} contentEditable suppressContentEditableWarning onInput={(event) => setContent(event.currentTarget.innerHTML)} className="mx-auto min-h-[1000px] w-full max-w-[794px] bg-white p-10 text-[13px] leading-6 text-slate-900 shadow-lg outline-none [&_h1]:mb-4 [&_h1]:text-2xl [&_h1]:font-bold [&_h2]:mb-2 [&_h2]:mt-5 [&_h2]:text-base [&_h2]:font-bold [&_p]:mb-3 [&_ol]:list-decimal [&_ol]:pl-6 [&_ul]:list-disc [&_ul]:pl-6" /> </div><p className="mt-3 text-xs text-slate-500">HTML is sanitized on the server. Published and issued versions cannot be silently changed.</p></section>
      <aside className="space-y-5"><section className="fs-card rounded-xl border p-5 shadow-sm"><h2 className="font-title text-title-md">Publishing checklist</h2><ul className="mt-3 space-y-2 text-sm text-slate-600 dark:text-slate-300"><li>✓ Use only approved legal wording.</li><li>✓ Assign exactly one loan product.</li><li>✓ Review the A4 PDF preview.</li><li>✓ Publish only after authorization.</li></ul>{currentVersion && <p className="mt-4 rounded-lg bg-slate-50 p-3 text-xs text-slate-500">Current saved version: v{currentVersion.version} · {currentVersion.status}</p>}</section><section className="fs-card rounded-xl border p-5 shadow-sm"><h2 className="font-title text-title-md">Available variables</h2><p className="mt-1 text-xs text-slate-500">Values are populated from the approved application and product records.</p><div className="mt-3 flex max-h-96 flex-wrap gap-1 overflow-auto">{variables.map((item) => <code key={item} className="rounded bg-slate-100 px-2 py-1 text-[10px] text-slate-700 dark:bg-slate-800 dark:text-slate-200">{`{{${item}}}`}</code>)}</div></section></aside>
    </div>
  </div>;
};
