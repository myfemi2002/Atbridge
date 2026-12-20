import React, { useEffect, useState } from 'react';
import { useApp } from '../context/AppContext';
import {
  ApiError,
  CreditAssessmentCategory,
  CreditAssessmentConfiguration,
  CreditAssessmentTemplate,
  LoanProduct,
  archiveAdminCreditAssessmentConfiguration,
  archiveAdminCreditAssessmentTemplate,
  createAdminCreditAssessmentCategory,
  createAdminCreditAssessmentConfiguration,
  createAdminCreditAssessmentTemplate,
  duplicateAdminCreditAssessmentTemplate,
  fetchAdminCreditAssessmentCategories,
  fetchAdminCreditAssessmentConfigurations,
  fetchAdminCreditAssessmentTemplates,
  fetchAdminLoanProducts,
  assignAdminCreditAssessmentTemplate,
  updateAdminCreditAssessmentTemplate,
  publishAdminCreditAssessmentConfiguration,
  publishAdminCreditAssessmentTemplate,
  updateAdminCreditAssessmentCategory,
} from '../lib/api';

type SettingsSection = 'settings' | 'categories' | 'templates' | 'scoring' | 'risk' | 'eligibility' | 'advisory' | 'verification' | 'policies';
const sectionKey = (section: string): SettingsSection => (section.replace('credit-assessment-', '') as SettingsSection) || 'settings';
const configType: Record<Exclude<SettingsSection, 'settings' | 'categories' | 'templates'>, string> = { scoring: 'scoring_rule', risk: 'risk_classification', eligibility: 'eligibility', advisory: 'risk_advisory', verification: 'verification_requirement', policies: 'policy' };
const title: Record<SettingsSection, string> = { settings: 'Credit Assessment Configuration', categories: 'Customer Categories', templates: 'Assessment Templates', scoring: 'Credit Scoring Rules', risk: 'Risk Classification', eligibility: 'Eligibility Criteria', advisory: 'Risk Advisory & Precautions', verification: 'Verification Requirements', policies: 'Policy Version History' };

const emptyCategory = { code: '', name: '', description: '', requirements: '{}', is_active: true };
const emptyConfig = { name: '', description: '', payload: '{}' };

const parseObject = (value: string): Record<string, unknown> => {
  try {
    const parsed = JSON.parse(value);
    return parsed && typeof parsed === 'object' && !Array.isArray(parsed) ? parsed as Record<string, unknown> : {};
  } catch { return {}; }
};

const parseArray = (value: string): Array<Record<string, unknown>> => {
  try {
    const parsed = JSON.parse(value);
    return Array.isArray(parsed) ? parsed.filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object' && !Array.isArray(item)) : [];
  } catch { return []; }
};

const fieldClass = 'rounded-lg border px-3 py-2 text-sm';
const requirementOptions = [
  ['income_source', 'Income source'],
  ['employment_details', 'Employment details'],
  ['identity_documents', 'Identity documents'],
  ['bank_statement', 'Bank statement'],
  ['business_records', 'Business records'],
  ['guarantor_information', 'Guarantor information'],
] as const;

const RequirementEditor: React.FC<{ value: string; onChange: (value: string) => void }> = ({ value, onChange }) => {
  const payload = parseObject(value);
  return <div className="rounded-lg border bg-slate-50 p-4 md:col-span-2"><div className="flex items-center justify-between gap-3"><div><p className="text-sm font-semibold">Category requirements</p><p className="mt-1 text-xs text-slate-500">Select the information this customer category must provide during assessment.</p></div><span className="text-xs text-slate-500">Saved as structured settings</span></div><div className="mt-3 grid gap-2 sm:grid-cols-2">{requirementOptions.map(([key, label]) => <label key={key} className="flex items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm"><input type="checkbox" checked={payload[key] === true} onChange={(event) => onChange(JSON.stringify({ ...payload, [key]: event.target.checked }, null, 2))} />{label}</label>)}</div></div>;
};

const ListEditor: React.FC<{ label: string; description: string; value: string; onChange: (value: string) => void; fields: Array<{ key: string; label: string; type?: 'text' | 'number'; placeholder?: string }>; emptyRow: Record<string, unknown> }> = ({ label, description, value, onChange, fields, emptyRow }) => {
  const rows = parseArray(value);
  const update = (index: number, key: string, nextValue: string) => {
    const updated = rows.map((row, rowIndex) => rowIndex === index ? { ...row, [key]: fields.find((field) => field.key === key)?.type === 'number' && nextValue !== '' ? Number(nextValue) : nextValue } : row);
    onChange(JSON.stringify(updated, null, 2));
  };
  return <div className="rounded-lg border bg-slate-50 p-4"><div className="flex items-start justify-between gap-3"><div><p className="text-sm font-semibold">{label}</p><p className="mt-1 text-xs text-slate-500">{description}</p></div><button type="button" onClick={() => onChange(JSON.stringify([...rows, emptyRow], null, 2))} className="rounded-lg border border-emerald-700 px-3 py-1.5 text-xs font-semibold text-emerald-800">+ Add</button></div>{rows.length === 0 ? <p className="mt-3 rounded-lg border border-dashed bg-white p-3 text-xs text-slate-500">No entries added yet. Click + Add to create one.</p> : <div className="mt-3 space-y-2">{rows.map((row, index) => <div key={index} className="rounded-lg border bg-white p-3"><div className="grid gap-2 sm:grid-cols-3">{fields.map((field) => <label key={field.key} className="text-xs font-semibold text-slate-600"><span>{field.label}</span><input type={field.type ?? 'text'} value={String(row[field.key] ?? '')} onChange={(event) => update(index, field.key, event.target.value)} placeholder={field.placeholder} className={`${fieldClass} mt-1 w-full font-normal`} /></label>)}</div><button type="button" onClick={() => onChange(JSON.stringify(rows.filter((_, rowIndex) => rowIndex !== index), null, 2))} className="mt-2 text-xs text-red-700 hover:underline">Remove entry</button></div>)}</div>}</div>;
};

const configFields: Record<string, Array<{ key: string; label: string; type?: 'text' | 'number' | 'checkbox' | 'textarea'; placeholder?: string; help?: string }>> = {
  scoring: [{ key: 'minimum_score', label: 'Minimum score', type: 'number', placeholder: '0' }, { key: 'maximum_score', label: 'Maximum score', type: 'number', placeholder: '100' }, { key: 'approval_threshold', label: 'Approval threshold', type: 'number', placeholder: '70' }, { key: 'review_threshold', label: 'Manual review threshold', type: 'number', placeholder: '50' }],
  risk: [{ key: 'low_max_score', label: 'Low-risk maximum score', type: 'number', placeholder: '100' }, { key: 'medium_max_score', label: 'Medium-risk maximum score', type: 'number', placeholder: '69' }, { key: 'high_min_score', label: 'High-risk minimum score', type: 'number', placeholder: '0' }, { key: 'default_classification', label: 'Default classification', placeholder: 'medium' }],
  eligibility: [{ key: 'minimum_income', label: 'Minimum income (₦)', type: 'number', placeholder: '0' }, { key: 'minimum_employment_months', label: 'Minimum employment (months)', type: 'number', placeholder: '6' }, { key: 'maximum_debt_to_income_ratio', label: 'Maximum debt-to-income ratio (%)', type: 'number', placeholder: '40' }, { key: 'require_income_source', label: 'Require income source', type: 'checkbox' }],
  advisory: [{ key: 'risk_level', label: 'Risk level', placeholder: 'high' }, { key: 'recommendation', label: 'Recommendation', placeholder: 'Manual review required' }, { key: 'precaution', label: 'Precaution', type: 'textarea', placeholder: 'Describe the precaution for the officer.' }, { key: 'escalation_required', label: 'Require escalation', type: 'checkbox' }],
  verification: [{ key: 'required_documents', label: 'Required documents', placeholder: 'BVN, valid ID, bank statement' }, { key: 'verification_owner', label: 'Verification owner', placeholder: 'Credit officer' }, { key: 'require_bvn', label: 'Require BVN', type: 'checkbox' }, { key: 'require_identity_document', label: 'Require identity document', type: 'checkbox' }],
  policies: [{ key: 'effective_date', label: 'Effective date', type: 'text', placeholder: 'YYYY-MM-DD' }, { key: 'review_period_days', label: 'Review period (days)', type: 'number', placeholder: '90' }, { key: 'policy_owner', label: 'Policy owner', placeholder: 'Credit committee' }, { key: 'notes', label: 'Policy notes', type: 'textarea', placeholder: 'Add approval or review notes.' }],
};

const ConfigPayloadEditor: React.FC<{ section: SettingsSection; value: string; onChange: (value: string) => void }> = ({ section, value, onChange }) => {
  const payload = parseObject(value);
  const fields = configFields[section] ?? [];
  const update = (field: typeof fields[number], nextValue: string | number | boolean) => onChange(JSON.stringify({ ...payload, [field.key]: nextValue }, null, 2));
  return <div className="rounded-lg border bg-slate-50 p-4"><div><p className="text-sm font-semibold">Configuration values</p><p className="mt-1 text-xs text-slate-500">Enter the policy values below. The system stores them in the format used by the assessment engine.</p></div><div className="mt-3 grid gap-3 sm:grid-cols-2">{fields.map((field) => field.type === 'checkbox' ? <label key={field.key} className="flex items-center gap-2 rounded-lg border bg-white px-3 py-2 text-sm"><input type="checkbox" checked={payload[field.key] === true} onChange={(event) => update(field, event.target.checked)} />{field.label}</label> : <label key={field.key} className={field.type === 'textarea' ? 'text-xs font-semibold text-slate-600 sm:col-span-2' : 'text-xs font-semibold text-slate-600'}><span>{field.label}</span>{field.type === 'textarea' ? <textarea value={String(payload[field.key] ?? '')} onChange={(event) => update(field, event.target.value)} placeholder={field.placeholder} className={`${fieldClass} mt-1 min-h-24 w-full font-normal`} /> : <input type={field.type ?? 'text'} value={String(payload[field.key] ?? '')} onChange={(event) => update(field, field.type === 'number' ? (event.target.value === '' ? '' : Number(event.target.value)) : event.target.value)} placeholder={field.placeholder} className={`${fieldClass} mt-1 w-full font-normal`} />}{field.help && <span className="mt-1 block font-normal text-slate-500">{field.help}</span>}</label>)}</div></div>;
};

export const AdminCreditAssessmentSettingsPage: React.FC<{ section: string }> = ({ section }) => {
  const current = sectionKey(section);
  const { navigate, pushToast } = useApp();
  const [categories, setCategories] = useState<CreditAssessmentCategory[]>([]);
  const [templates, setTemplates] = useState<CreditAssessmentTemplate[]>([]);
  const [configs, setConfigs] = useState<CreditAssessmentConfiguration[]>([]);
  const [categoryForm, setCategoryForm] = useState(emptyCategory);
  const [editingCategory, setEditingCategory] = useState<number | null>(null);
  const [configForm, setConfigForm] = useState(emptyConfig);
  const [loading, setLoading] = useState(true);
  const [loanProducts, setLoanProducts] = useState<LoanProduct[]>([]);
  const [editingTemplate, setEditingTemplate] = useState<CreditAssessmentTemplate | null>(null);
  const [templateForm, setTemplateForm] = useState({ name: '', description: '', criteria: '[]', risk_rules: '[]', product_ids: [] as number[], category_ids: [] as number[], default_product_id: '' });

  const load = async () => {
    setLoading(true);
    try {
      if (current === 'categories') setCategories(await fetchAdminCreditAssessmentCategories());
      if (current === 'templates') { setTemplates(await fetchAdminCreditAssessmentTemplates()); if (loanProducts.length === 0) { setLoanProducts(await fetchAdminLoanProducts()); setCategories(await fetchAdminCreditAssessmentCategories()); } }
      if (current !== 'settings' && current !== 'categories' && current !== 'templates') setConfigs(await fetchAdminCreditAssessmentConfigurations(configType[current]));
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to load configuration.', 'warning'); }
    finally { setLoading(false); }
  };
  useEffect(() => { void load(); }, [current]);

  const go = (next: SettingsSection) => navigate('admin', { adminSection: next === 'settings' ? 'credit-assessment-settings' : `credit-assessment-${next}` as never });
  const saveCategory = async (event: React.FormEvent) => {
    event.preventDefault();
    try {
      const payload = { code: categoryForm.code.trim(), name: categoryForm.name.trim(), description: categoryForm.description.trim(), requirements: JSON.parse(categoryForm.requirements || '{}'), is_active: categoryForm.is_active };
      if (editingCategory) await updateAdminCreditAssessmentCategory(editingCategory, payload); else await createAdminCreditAssessmentCategory(payload);
      setCategoryForm(emptyCategory); setEditingCategory(null); pushToast('Customer category saved.'); await load();
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Category JSON or fields are invalid.', 'warning'); }
  };
  const createConfig = async (event: React.FormEvent) => {
    event.preventDefault();
    try { await createAdminCreditAssessmentConfiguration({ config_type: configType[current as Exclude<SettingsSection, 'settings' | 'categories' | 'templates'>], name: configForm.name, description: configForm.description, payload: JSON.parse(configForm.payload || '{}') }); setConfigForm(emptyConfig); pushToast('Configuration draft created.'); await load(); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Configuration JSON or fields are invalid.', 'warning'); }
  };
  const saveTemplate = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!editingTemplate) return;
    try {
      await updateAdminCreditAssessmentTemplate(editingTemplate.id, { name: templateForm.name, description: templateForm.description, criteria: JSON.parse(templateForm.criteria || '[]'), risk_rules: JSON.parse(templateForm.risk_rules || '[]'), assessment_information: [], supporting_documents: [], verification_requirements: [], eligibility_rules: [], precautions: [] });
      await assignAdminCreditAssessmentTemplate(editingTemplate.id, { product_ids: templateForm.product_ids, category_ids: templateForm.category_ids, default_product_id: templateForm.default_product_id ? Number(templateForm.default_product_id) : null });
      setEditingTemplate(null); pushToast('Assessment template updated and assigned.'); await load();
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Template JSON or assignment is invalid.', 'warning'); }
  };
  const action = async (fn: () => Promise<unknown>, message: string) => { try { await fn(); pushToast(message); await load(); } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Configuration action failed.', 'warning'); } };

  if (current === 'settings') return <div className="flex flex-col gap-6"><header><h1 className="font-headline text-headline-lg">Credit Assessment Configuration</h1><p className="mt-1 text-sm text-slate-600">Manage advisory policies separately from the assessment dashboard. Drafts do not affect customers until published.</p></header><div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{(['categories', 'templates', 'scoring', 'risk', 'eligibility', 'advisory', 'verification', 'policies'] as SettingsSection[]).map((item) => <button key={item} type="button" onClick={() => go(item)} className="rounded-xl border bg-white p-5 text-left shadow-sm transition hover:border-emerald-700 hover:shadow-md"><span className="material-symbols-outlined text-emerald-700">{item === 'categories' ? 'groups' : item === 'templates' ? 'description' : item === 'scoring' ? 'analytics' : item === 'risk' ? 'warning' : item === 'verification' ? 'verified_user' : 'tune'}</span><h2 className="mt-3 font-semibold">{title[item]}</h2><p className="mt-1 text-sm text-slate-500">Open dedicated management tools</p></button>)}</div></div>;

  return <div className="flex flex-col gap-5"><header className="flex flex-wrap items-start justify-between gap-3"><div><button type="button" onClick={() => go('settings')} className="text-sm text-emerald-800">← Configuration</button><h1 className="mt-2 font-headline text-headline-lg">{title[current]}</h1><p className="mt-1 text-sm text-slate-600">Changes are versioned and remain advisory until an authorised administrator publishes them.</p></div><button type="button" onClick={() => void load()} className="rounded-lg border px-4 py-2 text-sm">Refresh</button></header>
    {current === 'categories' && <><form onSubmit={saveCategory} className="grid gap-3 rounded-xl border bg-white p-5 shadow-sm md:grid-cols-2"><input required value={categoryForm.code} onChange={(e) => setCategoryForm({ ...categoryForm, code: e.target.value })} placeholder="category_code" className="rounded-lg border px-3 py-2 text-sm" /><input required value={categoryForm.name} onChange={(e) => setCategoryForm({ ...categoryForm, name: e.target.value })} placeholder="Category name" className="rounded-lg border px-3 py-2 text-sm" /><input value={categoryForm.description} onChange={(e) => setCategoryForm({ ...categoryForm, description: e.target.value })} placeholder="Description" className="rounded-lg border px-3 py-2 text-sm md:col-span-2" /><RequirementEditor value={categoryForm.requirements} onChange={(requirements) => setCategoryForm({ ...categoryForm, requirements })} /><button className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white md:col-span-2">{editingCategory ? 'Update category' : 'Create category'}</button></form><div className="overflow-x-auto rounded-xl border bg-white shadow-sm"><table className="w-full min-w-[700px] text-left text-sm"><thead className="bg-emerald-50"><tr><th className="p-3">Category</th><th className="p-3">Code</th><th className="p-3">Status</th><th className="p-3">Action</th></tr></thead><tbody className="divide-y">{categories.map((item) => <tr key={item.id}><td className="p-3 font-semibold">{item.name}<p className="text-xs text-slate-500">{item.description}</p></td><td className="p-3 font-mono text-xs">{item.code}</td><td className="p-3">{item.is_active ? 'Active' : 'Inactive'}</td><td className="p-3"><button type="button" onClick={() => { setEditingCategory(item.id); setCategoryForm({ code: item.code, name: item.name, description: item.description, requirements: JSON.stringify(item.requirements, null, 2), is_active: !item.is_active }); }} className="rounded border px-3 py-1.5 text-xs">Edit / toggle</button></td></tr>)}</tbody></table></div></>}
    {current === 'templates' && <><div className="flex justify-end"><button type="button" onClick={() => action(() => createAdminCreditAssessmentTemplate({ name: `Assessment Policy ${new Date().toISOString().slice(0, 10)}`, description: 'Draft policy requiring institutional configuration.', criteria: [], risk_rules: [], assessment_information: [], supporting_documents: [], verification_requirements: [], eligibility_rules: [], precautions: [] }), 'Draft template created.')} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">Create draft template</button></div>{editingTemplate && <form onSubmit={saveTemplate} className="grid gap-3 rounded-xl border bg-white p-5 shadow-sm"><div className="flex justify-between"><h2 className="font-semibold">Edit draft: {editingTemplate.name}</h2><button type="button" onClick={() => setEditingTemplate(null)}>Cancel</button></div><input required value={templateForm.name} onChange={(e) => setTemplateForm({ ...templateForm, name: e.target.value })} className="rounded border px-3 py-2 text-sm" /><input value={templateForm.description} onChange={(e) => setTemplateForm({ ...templateForm, description: e.target.value })} className="rounded border px-3 py-2 text-sm" placeholder="Description" /><ListEditor label="Scoring criteria" description="Add the factors and weights used by this assessment template." value={templateForm.criteria} onChange={(criteria) => setTemplateForm({ ...templateForm, criteria })} fields={[{ key: 'key', label: 'Factor key', placeholder: 'income' }, { key: 'label', label: 'Display label', placeholder: 'Documented income' }, { key: 'weight', label: 'Weight', type: 'number', placeholder: '30' }]} emptyRow={{ key: '', label: '', weight: 0 }} /><ListEditor label="Risk rules" description="Define conditions that should flag an application for review." value={templateForm.risk_rules} onChange={(risk_rules) => setTemplateForm({ ...templateForm, risk_rules })} fields={[{ key: 'code', label: 'Rule code', placeholder: 'missing_income' }, { key: 'label', label: 'Rule description', placeholder: 'Income information is missing' }, { key: 'severity', label: 'Severity', placeholder: 'high' }]} emptyRow={{ code: '', label: '', severity: 'medium' }} /><div className="grid gap-3 md:grid-cols-2"><label className="text-xs font-semibold text-slate-600"><span>Assigned loan products</span><select multiple value={templateForm.product_ids.map(String)} onChange={(e) => setTemplateForm({ ...templateForm, product_ids: Array.from(e.target.selectedOptions).map((option) => Number(option.value)) })} className="mt-1 min-h-28 w-full rounded border px-3 py-2 text-sm">{loanProducts.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select><span className="mt-1 block font-normal text-slate-500">Hold Ctrl while selecting more than one product.</span></label><label className="text-xs font-semibold text-slate-600"><span>Assigned customer categories</span><select multiple value={templateForm.category_ids.map(String)} onChange={(e) => setTemplateForm({ ...templateForm, category_ids: Array.from(e.target.selectedOptions).map((option) => Number(option.value)) })} className="mt-1 min-h-28 w-full rounded border px-3 py-2 text-sm">{categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select><span className="mt-1 block font-normal text-slate-500">Hold Ctrl while selecting more than one category.</span></label></div><select value={templateForm.default_product_id} onChange={(e) => setTemplateForm({ ...templateForm, default_product_id: e.target.value })} className="rounded border px-3 py-2 text-sm"><option value="">No default product</option>{loanProducts.filter((item) => templateForm.product_ids.includes(item.id)).map((item) => <option key={item.id} value={item.id}>{item.name} default</option>)}</select><button className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">Save template and assignments</button></form>}<div className="grid gap-4">{templates.map((item) => <article key={item.id} className="rounded-xl border bg-white p-5 shadow-sm"><div className="flex flex-wrap justify-between gap-3"><div><h2 className="font-semibold">{item.name}</h2><p className="text-sm text-slate-500">Version {item.version} · {item.status}</p></div><div className="flex flex-wrap gap-2">{item.status === 'draft' && <><button type="button" onClick={() => { setEditingTemplate(item); setTemplateForm({ name: item.name, description: item.description, criteria: JSON.stringify(item.criteria, null, 2), risk_rules: JSON.stringify(item.risk_rules, null, 2), product_ids: item.assignments.flatMap((a) => a.product_id ? [a.product_id] : []), category_ids: item.assignments.flatMap((a) => a.category_id ? [a.category_id] : []), default_product_id: String(item.assignments.find((a) => a.is_default)?.product_id || '') }); }} className="rounded border px-3 py-1.5 text-xs">Edit / assign</button><button type="button" onClick={() => action(() => publishAdminCreditAssessmentTemplate(item.id), 'Template published.')} className="rounded border px-3 py-1.5 text-xs">Publish</button></>}{item.status !== 'archived' && <button type="button" onClick={() => action(() => duplicateAdminCreditAssessmentTemplate(item.id), 'Template duplicated as a draft.')} className="rounded border px-3 py-1.5 text-xs">Duplicate</button>}{item.status !== 'archived' && <button type="button" onClick={() => action(() => archiveAdminCreditAssessmentTemplate(item.id), 'Template archived.')} className="rounded border px-3 py-1.5 text-xs text-red-700">Archive</button>}</div></div><p className="mt-3 text-sm">{item.description || 'No description'}</p><p className="mt-3 text-xs text-slate-500">Assignments: {item.assignments.length} · Scoring criteria: {item.criteria.length} · Risk rules: {item.risk_rules.length}</p></article>)}</div></>}
    {current !== 'categories' && current !== 'templates' && <><form onSubmit={createConfig} className="grid gap-3 rounded-xl border bg-white p-5 shadow-sm"><input required value={configForm.name} onChange={(e) => setConfigForm({ ...configForm, name: e.target.value })} placeholder={`${title[current]} name`} className="rounded-lg border px-3 py-2 text-sm" /><input value={configForm.description} onChange={(e) => setConfigForm({ ...configForm, description: e.target.value })} placeholder="Description" className="rounded-lg border px-3 py-2 text-sm" /><ConfigPayloadEditor section={current} value={configForm.payload} onChange={(payload) => setConfigForm({ ...configForm, payload })} /><button className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">Save draft</button></form><div className="grid gap-3">{loading ? <p>Loading…</p> : configs.map((item) => <article key={item.id} className="rounded-xl border bg-white p-5 shadow-sm"><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-semibold">{item.name}</h2><p className="text-sm text-slate-500">v{item.version} · {item.status}</p></div><div className="flex gap-2">{item.status === 'draft' && <button type="button" onClick={() => action(() => publishAdminCreditAssessmentConfiguration(item.id), 'Configuration published.')} className="rounded border px-3 py-1.5 text-xs">Publish</button>}{item.status !== 'archived' && <button type="button" onClick={() => action(() => archiveAdminCreditAssessmentConfiguration(item.id), 'Configuration archived.')} className="rounded border px-3 py-1.5 text-xs text-red-700">Archive</button>}</div></div><pre className="mt-3 overflow-x-auto rounded bg-slate-50 p-3 text-xs">{JSON.stringify(item.payload, null, 2)}</pre></article>)}</div></>}
  </div>;
};
