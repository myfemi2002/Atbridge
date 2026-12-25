import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import {
  allocateAdminThriftGroup,
  createAdminThriftPackage,
  fetchAdminThriftAccounts,
  fetchAdminThriftContributions,
  fetchAdminThriftDashboard,
  fetchAdminThriftGroups,
  fetchAdminThriftPackages,
  fetchAdminThriftPayouts,
  publishAdminThriftPackage,
  ThriftAccount,
  ThriftContribution,
  ThriftDashboard,
  ThriftGroup,
  ThriftPackage,
  ThriftPayout,
  verifyAdminThriftContribution,
} from '../lib/api';
import { AdminSection } from '../types';

type Mode = Extract<AdminSection, `thrift-${string}`> | 'thrift-dashboard';

const naira = (value: string | number | null | undefined) => `₦${Number(value ?? 0).toLocaleString('en-NG', { minimumFractionDigits: 2 })}`;

const Card: React.FC<{ label: string; value: string | number; tone?: string }> = ({ label, value, tone = 'text-light-on-surface dark:text-dark-on-surface' }) => (
  <div className="fs-card border p-gutter-md">
    <p className="font-label text-label-sm text-light-on-surface-variant dark:text-dark-on-surface-variant">{label}</p>
    <p className={`mt-1 font-headline text-headline-sm ${tone}`}>{value}</p>
  </div>
);

const TableState: React.FC<{ loading: boolean; empty: boolean; children: React.ReactNode }> = ({ loading, empty, children }) => {
  if (loading) return <div className="fs-card border p-gutter-lg text-light-on-surface-variant">Loading thrift records…</div>;
  if (empty) return <div className="fs-card border p-gutter-lg text-light-on-surface-variant">No records have been created yet.</div>;
  return <div className="overflow-x-auto fs-card border"><table className="w-full text-left text-sm">{children}</table></div>;
};

const AdminThriftDashboard: React.FC = () => {
  const [summary, setSummary] = useState<ThriftDashboard | null>(null);
  const [packages, setPackages] = useState<ThriftPackage[]>([]);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    void Promise.all([fetchAdminThriftDashboard(), fetchAdminThriftPackages()]).then(([dashboard, items]) => { setSummary(dashboard); setPackages(items); }).finally(() => setLoading(false));
  }, []);
  return (
    <section className="flex flex-col gap-gutter-lg">
      <div><p className="font-label text-label-sm text-emerald-700">FINANCIAL PRODUCTS</p><h1 className="font-headline text-headline-lg">Thrift Management</h1><p className="font-body text-body-md text-light-on-surface-variant dark:text-dark-on-surface-variant">Manage individual plans, rotation groups, contributions and payouts.</p></div>
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-gutter-md">
        <Card label="Packages" value={loading ? '—' : summary?.packages ?? 0} />
        <Card label="Active accounts" value={loading ? '—' : summary?.active_accounts ?? 0} tone="text-emerald-700" />
        <Card label="Open groups" value={loading ? '—' : summary?.open_groups ?? 0} />
        <Card label="Pending verification" value={loading ? '—' : summary?.pending_contributions ?? 0} tone="text-amber-700" />
        <Card label="Outstanding due" value={loading ? '—' : naira(summary?.outstanding_due)} tone="text-orange-700" />
      </div>
      <div className="fs-card border p-gutter-lg"><h2 className="font-title text-title-lg">Published packages</h2><div className="mt-4 grid gap-3 md:grid-cols-2">{packages.filter((item) => item.status === 'published').map((item) => <div key={item.id} className="rounded border p-4"><div className="flex justify-between gap-3"><strong>{item.name}</strong><span className="text-xs uppercase text-emerald-700">{item.thrift_type}</span></div><p className="mt-1 text-sm text-light-on-surface-variant">{naira(item.default_amount)} · {item.frequency} · {item.contribution_periods} periods</p></div>)}{!packages.some((item) => item.status === 'published') && <p className="text-sm text-light-on-surface-variant">Publish a package to make it available for enrolment.</p>}</div></div>
    </section>
  );
};

const AdminThriftPackages: React.FC = () => {
  const { pushToast } = useApp();
  const [items, setItems] = useState<ThriftPackage[]>([]);
  const [loading, setLoading] = useState(true);
  const [form, setForm] = useState({ name: '', thrift_type: 'individual', default_amount: '', frequency: 'monthly', contribution_periods: '12', participant_capacity: '10', description: '' });
  const reload = () => fetchAdminThriftPackages().then(setItems).finally(() => setLoading(false));
  useEffect(() => { void reload(); }, []);
  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    try {
      await createAdminThriftPackage({ ...form, default_amount: form.default_amount, minimum_amount: form.default_amount, maximum_amount: form.default_amount, contribution_periods: Number(form.contribution_periods), participant_capacity: form.thrift_type === 'rotational' ? Number(form.participant_capacity) : null, allow_custom_amount: false, service_charge_percent: 0, grace_period_days: 0, enrolment_mode: 'automatic', payment_methods: ['cash', 'transfer'], eligibility: {}, terms: '' });
      pushToast('Thrift package created. Publish it when its terms are approved.'); setForm({ ...form, name: '', default_amount: '' }); await reload();
    } catch (error) { pushToast(error instanceof Error ? error.message : 'Unable to create package.', 'warning'); }
  };
  return <section className="flex flex-col gap-gutter-lg"><div><p className="font-label text-label-sm text-emerald-700">THRIFT MANAGEMENT</p><h1 className="font-headline text-headline-lg">Thrift Packages</h1><p className="text-light-on-surface-variant">Package terms are versioned when they are published.</p></div><form onSubmit={submit} className="fs-card border p-gutter-lg grid gap-4 md:grid-cols-2"><label className="flex flex-col gap-1"><span className="font-label text-label-sm">Package name</span><input required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="fs-input rounded border px-3 py-2" /></label><label className="flex flex-col gap-1"><span className="font-label text-label-sm">Type</span><select value={form.thrift_type} onChange={(e) => setForm({ ...form, thrift_type: e.target.value })} className="fs-input rounded border px-3 py-2"><option value="individual">Individual</option><option value="rotational">Rotational</option></select></label><label className="flex flex-col gap-1"><span className="font-label text-label-sm">Contribution amount</span><input required min="1" type="number" value={form.default_amount} onChange={(e) => setForm({ ...form, default_amount: e.target.value })} className="fs-input rounded border px-3 py-2" /></label><label className="flex flex-col gap-1"><span className="font-label text-label-sm">Frequency</span><select value={form.frequency} onChange={(e) => setForm({ ...form, frequency: e.target.value })} className="fs-input rounded border px-3 py-2"><option>daily</option><option>weekly</option><option>fortnightly</option><option>monthly</option></select></label><label className="flex flex-col gap-1"><span className="font-label text-label-sm">Contribution periods</span><input required min="1" type="number" value={form.contribution_periods} onChange={(e) => setForm({ ...form, contribution_periods: e.target.value })} className="fs-input rounded border px-3 py-2" /></label>{form.thrift_type === 'rotational' && <label className="flex flex-col gap-1"><span className="font-label text-label-sm">Group capacity</span><input required min="2" type="number" value={form.participant_capacity} onChange={(e) => setForm({ ...form, participant_capacity: e.target.value })} className="fs-input rounded border px-3 py-2" /></label>}<label className="md:col-span-2 flex flex-col gap-1"><span className="font-label text-label-sm">Description</span><textarea value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} className="fs-input rounded border px-3 py-2" rows={2} /></label><button className="md:col-span-2 fs-btn-primary rounded px-4 py-2 font-label">Create package</button></form><TableState loading={loading} empty={!items.length}><thead><tr className="border-b bg-light-surface-container dark:bg-dark-surface-container"><th className="p-3">Package</th><th className="p-3">Type</th><th className="p-3">Terms</th><th className="p-3">Status</th><th className="p-3">Action</th></tr></thead><tbody>{items.map((item) => <tr key={item.id} className="border-b"><td className="p-3"><strong>{item.name}</strong><div className="text-xs text-light-on-surface-variant">{item.reference} · v{item.version}</div></td><td className="p-3 capitalize">{item.thrift_type}</td><td className="p-3">{naira(item.default_amount)} / {item.frequency}</td><td className="p-3 capitalize">{item.status}</td><td className="p-3">{item.status === 'draft' && <button type="button" onClick={() => publishAdminThriftPackage(item.id).then(reload).then(() => pushToast('Package published.'))} className="text-emerald-700 underline">Publish</button>}</td></tr>)}</tbody></TableState></section>;
};

const AdminThriftOperations: React.FC<{ mode: Mode }> = ({ mode }) => {
  const { pushToast } = useApp();
  const [accounts, setAccounts] = useState<ThriftAccount[]>([]); const [groups, setGroups] = useState<ThriftGroup[]>([]); const [contributions, setContributions] = useState<ThriftContribution[]>([]); const [payouts, setPayouts] = useState<ThriftPayout[]>([]); const [loading, setLoading] = useState(true);
  const load = async () => { setLoading(true); try { if (['thrift-individual', 'thrift-members', 'thrift-schedule', 'thrift-completed', 'thrift-enrolment'].includes(mode)) setAccounts(await fetchAdminThriftAccounts()); if (['thrift-groups'].includes(mode)) setGroups(await fetchAdminThriftGroups()); if (['thrift-contributions', 'thrift-outstanding'].includes(mode)) setContributions(await fetchAdminThriftContributions(mode === 'thrift-outstanding')); if (mode === 'thrift-payouts') setPayouts(await fetchAdminThriftPayouts()); } finally { setLoading(false); } };
  useEffect(() => { void load(); }, [mode]);
  const title = ({ 'thrift-individual': 'Individual Thrift', 'thrift-groups': 'Rotation Groups', 'thrift-members': 'Thrift Members', 'thrift-enrolment': 'Enrol Thrift Member', 'thrift-schedule': 'Rotation Schedule', 'thrift-contributions': 'Contributions', 'thrift-outstanding': 'Outstanding Contributions', 'thrift-payouts': 'Payout Management', 'thrift-completed': 'Completed Plans', 'thrift-reports': 'Thrift Reports', 'thrift-settings': 'Thrift Settings' } as Record<string, string>)[mode] ?? 'Thrift Operations';
  const rows = useMemo(() => mode === 'thrift-groups' ? groups.length : mode === 'thrift-payouts' ? payouts.length : mode.includes('contribution') || mode === 'thrift-outstanding' ? contributions.length : accounts.length, [accounts.length, contributions.length, groups.length, mode, payouts.length]);
  return <section className="flex flex-col gap-gutter-lg"><div><p className="font-label text-label-sm text-emerald-700">THRIFT MANAGEMENT</p><h1 className="font-headline text-headline-lg">{title}</h1><p className="text-light-on-surface-variant">Operational records are protected by permission checks and audit events.</p></div>{mode === 'thrift-groups' ? <TableState loading={loading} empty={!rows}><thead><tr className="border-b"><th className="p-3">Group</th><th className="p-3">Members</th><th className="p-3">Capacity</th><th className="p-3">Status</th><th className="p-3">Allocation</th></tr></thead><tbody>{groups.map((item) => <tr key={item.id} className="border-b"><td className="p-3">{item.reference}</td><td className="p-3">{item.member_count}</td><td className="p-3">{item.capacity}</td><td className="p-3 capitalize">{item.status.replaceAll('_', ' ')}</td><td className="p-3">{item.member_count === item.capacity && item.allocation_status !== 'allocated' ? <button type="button" onClick={() => allocateAdminThriftGroup(item.id).then(load).then(() => pushToast('Rotation positions allocated securely.'))} className="text-emerald-700 underline">Allocate</button> : item.allocation_status}</td></tr>)}</tbody></TableState> : mode === 'thrift-payouts' ? <TableState loading={loading} empty={!rows}><thead><tr className="border-b"><th className="p-3">Reference</th><th className="p-3">Net amount</th><th className="p-3">Status</th></tr></thead><tbody>{payouts.map((item) => <tr key={item.id} className="border-b"><td className="p-3">{item.reference}</td><td className="p-3">{naira(item.net_amount)}</td><td className="p-3 capitalize">{item.status}</td></tr>)}</tbody></TableState> : mode === 'thrift-contributions' || mode === 'thrift-outstanding' ? <TableState loading={loading} empty={!rows}><thead><tr className="border-b"><th className="p-3">Reference</th><th className="p-3">Amount</th><th className="p-3">Status</th><th className="p-3">Action</th></tr></thead><tbody>{contributions.map((item) => <tr key={item.id} className="border-b"><td className="p-3">{item.reference}</td><td className="p-3">{naira(item.amount)}</td><td className="p-3 capitalize">{item.verification_status}</td><td className="p-3">{item.verification_status === 'pending' && <button type="button" onClick={() => verifyAdminThriftContribution(item.id).then(load).then(() => pushToast('Contribution verified.'))} className="text-emerald-700 underline">Verify</button>}</td></tr>)}</tbody></TableState> : <TableState loading={loading} empty={!rows}><thead><tr className="border-b"><th className="p-3">Account</th><th className="p-3">Type</th><th className="p-3">Amount</th><th className="p-3">Status</th></tr></thead><tbody>{accounts.map((item) => <tr key={item.id} className="border-b"><td className="p-3">{item.reference}</td><td className="p-3 capitalize">{item.thrift_type}</td><td className="p-3">{naira(item.contribution_amount)}</td><td className="p-3 capitalize">{item.status}</td></tr>)}</tbody></TableState>}</section>;
};

export const AdminThriftPages: React.FC<{ mode: Mode }> = ({ mode }) => mode === 'thrift-dashboard' ? <AdminThriftDashboard /> : mode === 'thrift-packages' ? <AdminThriftPackages /> : <AdminThriftOperations mode={mode} />;
