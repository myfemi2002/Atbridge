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
    {current === 'categories' && <><form onSubmit={saveCategory} className="grid gap-3 rounded-xl border bg-white p-5 shadow-sm md:grid-cols-2"><input required value={categoryForm.code} onChange={(e) => setCategoryForm({ ...categoryForm, code: e.target.value })} placeholder="category_code" className="rounded-lg border px-3 py-2 text-sm" /><input required value={categoryForm.name} onChange={(e) => setCategoryForm({ ...categoryForm, name: e.target.value })} placeholder="Category name" className="rounded-lg border px-3 py-2 text-sm" /><input value={categoryForm.description} onChange={(e) => setCategoryForm({ ...categoryForm, description: e.target.value })} placeholder="Description" className="rounded-lg border px-3 py-2 text-sm md:col-span-2" /><textarea value={categoryForm.requirements} onChange={(e) => setCategoryForm({ ...categoryForm, requirements: e.target.value })} placeholder='{"required_income_source":true}' className="min-h-20 rounded-lg border px-3 py-2 font-mono text-xs md:col-span-2" /><button className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white md:col-span-2">{editingCategory ? 'Update category' : 'Create category'}</button></form><div className="overflow-x-auto rounded-xl border bg-white shadow-sm"><table className="w-full min-w-[700px] text-left text-sm"><thead className="bg-emerald-50"><tr><th className="p-3">Category</th><th className="p-3">Code</th><th className="p-3">Status</th><th className="p-3">Action</th></tr></thead><tbody className="divide-y">{categories.map((item) => <tr key={item.id}><td className="p-3 font-semibold">{item.name}<p className="text-xs text-slate-500">{item.description}</p></td><td className="p-3 font-mono text-xs">{item.code}</td><td className="p-3">{item.is_active ? 'Active' : 'Inactive'}</td><td className="p-3"><button type="button" onClick={() => { setEditingCategory(item.id); setCategoryForm({ code: item.code, name: item.name, description: item.description, requirements: JSON.stringify(item.requirements, null, 2), is_active: !item.is_active }); }} className="rounded border px-3 py-1.5 text-xs">Edit / toggle</button></td></tr>)}</tbody></table></div></>}
    {current === 'templates' && <><div className="flex justify-end"><button type="button" onClick={() => action(() => createAdminCreditAssessmentTemplate({ name: `Assessment Policy ${new Date().toISOString().slice(0, 10)}`, description: 'Draft policy requiring institutional configuration.', criteria: [], risk_rules: [], assessment_information: [], supporting_documents: [], verification_requirements: [], eligibility_rules: [], precautions: [] }), 'Draft template created.')} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">Create draft template</button></div>{editingTemplate && <form onSubmit={saveTemplate} className="grid gap-3 rounded-xl border bg-white p-5 shadow-sm"><div className="flex justify-between"><h2 className="font-semibold">Edit draft: {editingTemplate.name}</h2><button type="button" onClick={() => setEditingTemplate(null)}>Cancel</button></div><input required value={templateForm.name} onChange={(e) => setTemplateForm({ ...templateForm, name: e.target.value })} className="rounded border px-3 py-2 text-sm" /><input value={templateForm.description} onChange={(e) => setTemplateForm({ ...templateForm, description: e.target.value })} className="rounded border px-3 py-2 text-sm" placeholder="Description" /><textarea required value={templateForm.criteria} onChange={(e) => setTemplateForm({ ...templateForm, criteria: e.target.value })} className="min-h-24 rounded border px-3 py-2 font-mono text-xs" placeholder='[{"key":"income","weight":100}]' /><textarea required value={templateForm.risk_rules} onChange={(e) => setTemplateForm({ ...templateForm, risk_rules: e.target.value })} className="min-h-20 rounded border px-3 py-2 font-mono text-xs" placeholder='[{"code":"missing_income","severity":"high","precaution":"Request evidence"}]' /><div className="grid gap-3 md:grid-cols-2"><select multiple value={templateForm.product_ids.map(String)} onChange={(e) => setTemplateForm({ ...templateForm, product_ids: Array.from(e.target.selectedOptions).map((option) => Number(option.value)) })} className="min-h-28 rounded border px-3 py-2 text-sm">{loanProducts.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select><select multiple value={templateForm.category_ids.map(String)} onChange={(e) => setTemplateForm({ ...templateForm, category_ids: Array.from(e.target.selectedOptions).map((option) => Number(option.value)) })} className="min-h-28 rounded border px-3 py-2 text-sm">{categories.map((item) => <option key={item.id} value={item.id}>{item.name}</option>)}</select></div><select value={templateForm.default_product_id} onChange={(e) => setTemplateForm({ ...templateForm, default_product_id: e.target.value })} className="rounded border px-3 py-2 text-sm"><option value="">No default product</option>{loanProducts.filter((item) => templateForm.product_ids.includes(item.id)).map((item) => <option key={item.id} value={item.id}>{item.name} default</option>)}</select><button className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">Save template and assignments</button></form>}<div className="grid gap-4">{templates.map((item) => <article key={item.id} className="rounded-xl border bg-white p-5 shadow-sm"><div className="flex flex-wrap justify-between gap-3"><div><h2 className="font-semibold">{item.name}</h2><p className="text-sm text-slate-500">Version {item.version} · {item.status}</p></div><div className="flex flex-wrap gap-2">{item.status === 'draft' && <><button type="button" onClick={() => { setEditingTemplate(item); setTemplateForm({ name: item.name, description: item.description, criteria: JSON.stringify(item.criteria, null, 2), risk_rules: JSON.stringify(item.risk_rules, null, 2), product_ids: item.assignments.flatMap((a) => a.product_id ? [a.product_id] : []), category_ids: item.assignments.flatMap((a) => a.category_id ? [a.category_id] : []), default_product_id: String(item.assignments.find((a) => a.is_default)?.product_id || '') }); }} className="rounded border px-3 py-1.5 text-xs">Edit / assign</button><button type="button" onClick={() => action(() => publishAdminCreditAssessmentTemplate(item.id), 'Template published.')} className="rounded border px-3 py-1.5 text-xs">Publish</button></>}{item.status !== 'archived' && <button type="button" onClick={() => action(() => duplicateAdminCreditAssessmentTemplate(item.id), 'Template duplicated as a draft.')} className="rounded border px-3 py-1.5 text-xs">Duplicate</button>}{item.status !== 'archived' && <button type="button" onClick={() => action(() => archiveAdminCreditAssessmentTemplate(item.id), 'Template archived.')} className="rounded border px-3 py-1.5 text-xs text-red-700">Archive</button>}</div></div><p className="mt-3 text-sm">{item.description || 'No description'}</p><p className="mt-3 text-xs text-slate-500">Assignments: {item.assignments.length} · Scoring criteria: {item.criteria.length} · Risk rules: {item.risk_rules.length}</p></article>)}</div></>}
    {current !== 'categories' && current !== 'templates' && <><form onSubmit={createConfig} className="grid gap-3 rounded-xl border bg-white p-5 shadow-sm"><input required value={configForm.name} onChange={(e) => setConfigForm({ ...configForm, name: e.target.value })} placeholder={`${title[current]} name`} className="rounded-lg border px-3 py-2 text-sm" /><input value={configForm.description} onChange={(e) => setConfigForm({ ...configForm, description: e.target.value })} placeholder="Description" className="rounded-lg border px-3 py-2 text-sm" /><textarea required value={configForm.payload} onChange={(e) => setConfigForm({ ...configForm, payload: e.target.value })} placeholder='{"minimum_score":0,"maximum_score":100}' className="min-h-28 rounded-lg border px-3 py-2 font-mono text-xs" /><button className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white">Save draft</button></form><div className="grid gap-3">{loading ? <p>Loading…</p> : configs.map((item) => <article key={item.id} className="rounded-xl border bg-white p-5 shadow-sm"><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-semibold">{item.name}</h2><p className="text-sm text-slate-500">v{item.version} · {item.status}</p></div><div className="flex gap-2">{item.status === 'draft' && <button type="button" onClick={() => action(() => publishAdminCreditAssessmentConfiguration(item.id), 'Configuration published.')} className="rounded border px-3 py-1.5 text-xs">Publish</button>}{item.status !== 'archived' && <button type="button" onClick={() => action(() => archiveAdminCreditAssessmentConfiguration(item.id), 'Configuration archived.')} className="rounded border px-3 py-1.5 text-xs text-red-700">Archive</button>}</div></div><pre className="mt-3 overflow-x-auto rounded bg-slate-50 p-3 text-xs">{JSON.stringify(item.payload, null, 2)}</pre></article>)}</div></>}
  </div>;
};
