import React, { useEffect, useMemo, useState } from 'react';
import { useApp } from '../context/AppContext';
import {
  AdminRole,
  AdminStaffDetail,
  ApiError,
  assignAdminStaffRoles,
  createAdministrator,
  fetchAdminPermissions,
  fetchAdminRoles,
  fetchCurrentUser,
  fetchAdministratorActivity,
  fetchAdministrators,
  resetAdministratorPassword,
  setAdministratorStatus,
  updateAdminRolePermissions,
} from '../lib/api';
import { isSuperAdmin } from '../lib/authorization';

type Mode = 'list' | 'create' | 'roles';
type Permission = { id: number; code: string; name: string; module: string };

const statusLabel = (row: AdminStaffDetail) => row.profile?.employment_status === 'suspended' ? 'Suspended' : row.user.is_active ? 'Active' : 'Inactive';
const statusClass = (status: string) => status === 'Active' ? 'bg-emerald-100 text-emerald-800' : status === 'Suspended' ? 'bg-amber-100 text-amber-800' : 'bg-red-100 text-red-700';

const PageHeader: React.FC<{ mode: Mode; onNavigate: (mode: Mode) => void }> = ({ mode, onNavigate }) => (
  <header className="flex flex-wrap items-start justify-between gap-3">
    <div>
      <h1 className="font-headline text-headline-lg">{mode === 'create' ? 'Create Admin' : mode === 'roles' ? 'Roles & Permissions' : 'List of Admins'}</h1>
      <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{mode === 'create' ? 'Create an administrator and configure their system access.' : mode === 'roles' ? 'Review the permissions available to each role in the current RBAC configuration.' : 'Manage administrators, account access, roles and permissions.'}</p>
    </div>
    {mode === 'list' && <button type="button" onClick={() => onNavigate('create')} className="rounded-lg bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white">Create Admin</button>}
  </header>
);

const AdministratorList: React.FC<{ onNavigate: (mode: Mode) => void }> = ({ onNavigate }) => {
  const { pushToast } = useApp();
  const [rows, setRows] = useState<AdminStaffDetail[]>([]);
  const [roles, setRoles] = useState<AdminRole[]>([]);
  const [stats, setStats] = useState({ total: 0, active: 0, inactive: 0, suspended: 0 });
  const [query, setQuery] = useState('');
  const [role, setRole] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [busy, setBusy] = useState(false);
  const [menu, setMenu] = useState<number | null>(null);
  const [selected, setSelected] = useState<AdminStaffDetail | null>(null);
  const [selectedRoles, setSelectedRoles] = useState<number[]>([]);
  const pageSize = 10;
  const load = async () => {
    try {
      const [result, roleRows, currentUser] = await Promise.all([fetchAdministrators({ q: query, role, status, skip: (page - 1) * pageSize, limit: pageSize }), fetchAdminRoles(), fetchCurrentUser()]);
      const superAdmin = isSuperAdmin(currentUser);
      setRows(superAdmin ? result.items : result.items.filter((item) => item.user.role !== 'super_admin' && !item.roles.some((assignedRole) => assignedRole.code === 'super_admin')));
      setStats(result.stats); setTotal(result.total); setRoles(superAdmin ? roleRows : roleRows.filter((item) => item.code !== 'super_admin'));
    } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to load administrators.', 'warning'); }
  };
  useEffect(() => { void load(); }, [page, query, role, status]);
  const saveRoles = async () => {
    if (!selected) return;
    setBusy(true);
    try { const updated = await assignAdminStaffRoles(selected.user.id, selectedRoles); setRows((current) => current.map((item) => item.user.id === updated.user.id ? updated : item)); setSelected(updated); pushToast('Administrator roles updated.'); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to update administrator roles.', 'warning'); }
    finally { setBusy(false); }
  };
  const changeStatus = async (row: AdminStaffDetail, nextStatus: 'active' | 'inactive' | 'suspended') => {
    const reason = window.prompt(`Why are you setting ${row.user.first_name} ${row.user.last_name} to ${nextStatus}?`, 'Account access review');
    if (!reason || reason.trim().length < 3) return;
    try { await setAdministratorStatus(row.user.id, nextStatus, reason.trim()); pushToast(`Administrator ${nextStatus}.`); await load(); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to change account status.', 'warning'); }
  };
  const resetPassword = async (row: AdminStaffDetail) => {
    const password = window.prompt('Enter a temporary password of at least 12 characters.');
    if (!password) return;
    try { await resetAdministratorPassword(row.user.id, password); pushToast('Password reset and active sessions revoked.'); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to reset password.', 'warning'); }
  };
  const viewActivity = async (row: AdminStaffDetail) => {
    try { const events = await fetchAdministratorActivity(row.user.id); pushToast(events.length ? `${events.length} activity records found for ${row.user.first_name}.` : 'No activity records found.', 'info'); }
    catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to load activity history.', 'warning'); }
  };
  const pageCount = Math.max(1, Math.ceil(total / pageSize));
  return <>
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{[['Total Administrators', stats.total], ['Active Administrators', stats.active], ['Inactive Administrators', stats.inactive], ['Suspended Administrators', stats.suspended]].map(([label, value]) => <div key={String(label)} className="rounded-xl border bg-white p-4 shadow-sm dark:bg-slate-950"><p className="text-sm text-slate-500">{label}</p><p className="mt-2 text-2xl font-bold">{value}</p></div>)}</div>
    <section className="rounded-xl border bg-white p-5 shadow-sm dark:bg-slate-950">
      <div className="grid gap-3 md:grid-cols-[1fr_180px_160px_auto]"><input value={query} onChange={(event) => { setQuery(event.target.value); setPage(1); }} placeholder="Search name, email or phone" className="rounded-lg border px-3 py-2 text-sm" /><select value={role} onChange={(event) => { setRole(event.target.value); setPage(1); }} className="rounded-lg border px-3 py-2 text-sm"><option value="">All roles</option>{roles.map((item) => <option key={item.id} value={item.code}>{item.name}</option>)}</select><select value={status} onChange={(event) => { setStatus(event.target.value); setPage(1); }} className="rounded-lg border px-3 py-2 text-sm"><option value="">All statuses</option><option value="active">Active</option><option value="inactive">Inactive</option><option value="suspended">Suspended</option></select><button type="button" onClick={() => void load()} className="rounded-lg border px-4 py-2 text-sm">Refresh</button></div>
        <div className="mt-5 overflow-x-auto"><table className="w-full min-w-[900px] text-left text-sm"><thead className="bg-emerald-50 dark:bg-emerald-950/40"><tr>{['Administrator', 'Phone', 'Roles', 'Branch', 'Status', 'Created', 'Actions'].map((heading) => <th key={heading} className="px-3 py-3">{heading}</th>)}</tr></thead><tbody className="divide-y">{rows.map((row) => { const currentStatus = statusLabel(row); return <tr key={row.user.id}><td className="px-3 py-3"><p className="font-semibold">{row.user.first_name} {row.user.last_name}</p><p className="text-xs text-slate-500">{row.user.email}</p></td><td className="px-3 py-3">{row.user.phone || '—'}</td><td className="px-3 py-3">{row.roles.length ? row.roles.map((item) => item.name).join(', ') : <span className="text-amber-700">Role assignment required</span>}</td><td className="px-3 py-3">{row.profile?.branch || '—'}</td><td className="px-3 py-3"><span className={`rounded-full px-2 py-1 text-xs font-semibold ${statusClass(currentStatus)}`}>{currentStatus}</span></td><td className="px-3 py-3 text-xs text-slate-500">{row.user.created_at ? new Date(row.user.created_at).toLocaleDateString('en-NG') : '—'}</td><td className="relative px-3 py-3"><button type="button" aria-label="Administrator actions" onClick={() => setMenu(menu === row.user.id ? null : row.user.id)} className="rounded border px-2 py-1 text-lg leading-none">⋮</button>{menu === row.user.id && <div className="absolute right-3 top-10 z-10 w-44 rounded-lg border bg-white p-1 shadow-xl dark:bg-slate-900"><button type="button" className="block w-full rounded px-3 py-2 text-left text-xs hover:bg-emerald-50" onClick={() => { setSelected(row); setSelectedRoles(row.roles.map((item) => item.id)); setMenu(null); }}>Manage roles</button><button type="button" className="block w-full rounded px-3 py-2 text-left text-xs hover:bg-emerald-50" onClick={() => { void resetPassword(row); setMenu(null); }}>Reset password</button><button type="button" className="block w-full rounded px-3 py-2 text-left text-xs hover:bg-emerald-50" onClick={() => { void viewActivity(row); setMenu(null); }}>View activity</button>{row.user.is_active && <><button type="button" className="block w-full rounded px-3 py-2 text-left text-xs hover:bg-emerald-50" onClick={() => { void changeStatus(row, 'suspended'); setMenu(null); }}>Suspend account</button><button type="button" className="block w-full rounded px-3 py-2 text-left text-xs hover:bg-emerald-50" onClick={() => { void changeStatus(row, 'inactive'); setMenu(null); }}>Deactivate account</button></>}{!row.user.is_active && <button type="button" className="block w-full rounded px-3 py-2 text-left text-xs hover:bg-emerald-50" onClick={() => { void changeStatus(row, 'active'); setMenu(null); }}>Activate account</button>}</div>}</td></tr>; })}</tbody></table>{!rows.length && <p className="py-8 text-center text-sm text-slate-500">No administrators match the current filters.</p>}</div>
      <div className="mt-4 flex items-center justify-between border-t pt-4 text-sm"><span>Showing {rows.length ? (page - 1) * pageSize + 1 : 0}–{Math.min(page * pageSize, total)} of {total}</span><div className="flex gap-2"><button type="button" disabled={page === 1} onClick={() => setPage((value) => value - 1)} className="rounded border px-3 py-1.5 disabled:opacity-40">Previous</button><button type="button" disabled={page >= pageCount} onClick={() => setPage((value) => value + 1)} className="rounded border px-3 py-1.5 disabled:opacity-40">Next</button></div></div>
    </section>
    {selected && <section className="rounded-xl border bg-white p-5 shadow-sm dark:bg-slate-950"><div className="flex items-start justify-between gap-3"><div><h2 className="font-semibold">Manage roles: {selected.user.first_name} {selected.user.last_name}</h2><p className="text-sm text-slate-500">Role changes are checked again by the backend before saving.</p></div><button type="button" onClick={() => setSelected(null)} className="rounded border px-3 py-1.5 text-sm">Close</button></div><div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{roles.map((item) => <label key={item.id} className="flex gap-2 rounded-lg border p-3 text-sm"><input type="checkbox" checked={selectedRoles.includes(item.id)} onChange={(event) => setSelectedRoles((current) => event.target.checked ? [...current, item.id] : current.filter((id) => id !== item.id))} /><span><strong>{item.name}</strong><span className="block text-xs text-slate-500">{item.description}</span></span></label>)}</div><button type="button" disabled={busy} onClick={() => void saveRoles()} className="mt-4 rounded-lg bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">{busy ? 'Saving…' : 'Save roles'}</button></section>}
  </>;
};

const CreateAdministrator: React.FC<{ onNavigate: (mode: Mode) => void }> = ({ onNavigate }) => {
  const { pushToast } = useApp();
  const [roles, setRoles] = useState<AdminRole[]>([]); const [selected, setSelected] = useState<number[]>([]); const [busy, setBusy] = useState(false);
  const [form, setForm] = useState({ full_name: '', phone: '', email: '', password: '', branch: '' });
  useEffect(() => { Promise.all([fetchAdminRoles(), fetchCurrentUser()]).then(([roleRows, currentUser]) => setRoles(isSuperAdmin(currentUser) ? roleRows : roleRows.filter((item) => item.code !== 'super_admin'))).catch((error) => pushToast(error instanceof ApiError ? error.message : 'Unable to load roles.', 'warning')); }, []);
  const submit = async (event: React.FormEvent) => { event.preventDefault(); setBusy(true); try { await createAdministrator({ ...form, role_ids: selected }); pushToast('Administrator created successfully.'); onNavigate('list'); } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to create administrator.', 'warning'); } finally { setBusy(false); } };
  return <form onSubmit={submit} className="rounded-xl border bg-white p-5 shadow-sm dark:bg-slate-950"><div className="grid gap-4 md:grid-cols-2"><label className="text-sm font-semibold">Full name *<input required value={form.full_name} onChange={(event) => setForm({ ...form, full_name: event.target.value })} placeholder="Enter full name" className="mt-1 w-full rounded-lg border px-3 py-2.5 font-normal" /></label><label className="text-sm font-semibold">Phone number *<input required value={form.phone} onChange={(event) => setForm({ ...form, phone: event.target.value })} placeholder="+234..." className="mt-1 w-full rounded-lg border px-3 py-2.5 font-normal" /></label><label className="text-sm font-semibold">Email address *<input required type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} placeholder="admin@example.com" className="mt-1 w-full rounded-lg border px-3 py-2.5 font-normal" /></label><label className="text-sm font-semibold">Password *<input required minLength={12} type="password" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} placeholder="At least 12 characters" className="mt-1 w-full rounded-lg border px-3 py-2.5 font-normal" /></label><label className="text-sm font-semibold">Branch <input value={form.branch} onChange={(event) => setForm({ ...form, branch: event.target.value })} placeholder="Optional branch" className="mt-1 w-full rounded-lg border px-3 py-2.5 font-normal" /></label></div><div className="mt-6 border-t pt-5"><h2 className="font-semibold">Roles and permissions</h2><p className="mt-1 text-sm text-slate-500">Select responsibilities from the roles configured in the database. An account without a role has no privileged access.</p><div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">{roles.map((role) => <label key={role.id} className="flex gap-2 rounded-lg border p-3 text-sm"><input type="checkbox" checked={selected.includes(role.id)} onChange={(event) => setSelected((current) => event.target.checked ? [...current, role.id] : current.filter((id) => id !== role.id))} /><span><strong>{role.name}</strong><span className="block text-xs text-slate-500">{role.description}</span></span></label>)}</div></div><div className="mt-6 flex justify-end gap-3 border-t pt-5"><button type="button" onClick={() => onNavigate('list')} className="rounded-lg border px-4 py-2.5 text-sm">Cancel</button><button disabled={busy} className="rounded-lg bg-emerald-800 px-4 py-2.5 text-sm font-semibold text-white disabled:opacity-50">{busy ? 'Creating…' : 'Create Admin'}</button></div></form>;
};

const RolesPermissions: React.FC = () => {
  const { pushToast } = useApp(); const [roles, setRoles] = useState<AdminRole[]>([]); const [permissions, setPermissions] = useState<Permission[]>([]); const [selected, setSelected] = useState<AdminRole | null>(null); const [ids, setIds] = useState<number[]>([]); const [busy, setBusy] = useState(false);
  useEffect(() => { Promise.all([fetchAdminRoles(), fetchAdminPermissions(), fetchCurrentUser()]).then(([roleRows, permissionRows, currentUser]) => { setRoles(isSuperAdmin(currentUser) ? roleRows : roleRows.filter((item) => item.code !== 'super_admin')); setPermissions(permissionRows); }).catch((error) => pushToast(error instanceof ApiError ? error.message : 'Unable to load permissions.', 'warning')); }, []);
  const grouped = useMemo(() => permissions.reduce<Record<string, Permission[]>>((acc, permission) => { (acc[permission.module] ||= []).push(permission); return acc; }, {}), [permissions]);
  const save = async () => { if (!selected) return; setBusy(true); try { const updated = await updateAdminRolePermissions(selected.id, selected, ids); setRoles((current) => current.map((role) => role.id === updated.id ? updated : role)); setSelected(updated); pushToast('Role permissions updated.'); } catch (error) { pushToast(error instanceof ApiError ? error.message : 'Unable to update permissions.', 'warning'); } finally { setBusy(false); } };
  return <div className="grid gap-5 lg:grid-cols-[280px_1fr]"><section className="rounded-xl border bg-white p-4 shadow-sm dark:bg-slate-950"><h2 className="font-semibold">Configured roles</h2><div className="mt-3 space-y-2">{roles.map((role) => <button type="button" key={role.id} onClick={() => { setSelected(role); setIds(role.permission_ids); }} className={`w-full rounded-lg border p-3 text-left ${selected?.id === role.id ? 'border-emerald-700 bg-emerald-50 dark:bg-emerald-950/40' : ''}`}><strong className="block text-sm">{role.name}</strong><span className="text-xs text-slate-500">{role.permission_ids.length} permissions</span></button>)}</div></section><section className="rounded-xl border bg-white p-5 shadow-sm dark:bg-slate-950">{selected ? <><div className="flex flex-wrap items-start justify-between gap-3"><div><h2 className="font-semibold">{selected.name}</h2><p className="text-sm text-slate-500">{selected.description || 'No description'}</p></div><button type="button" disabled={busy} onClick={() => void save()} className="rounded-lg bg-emerald-800 px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">{busy ? 'Saving…' : 'Save permissions'}</button></div><div className="mt-5 space-y-5">{Object.entries(grouped).map(([module, modulePermissions]) => <div key={module}><h3 className="mb-2 text-sm font-semibold capitalize">{module.replace(/_/g, ' ')}</h3><div className="grid gap-2 sm:grid-cols-2">{modulePermissions.map((permission) => <label key={permission.id} className="flex gap-2 rounded border p-2 text-sm"><input type="checkbox" checked={ids.includes(permission.id)} onChange={(event) => setIds((current) => event.target.checked ? [...current, permission.id] : current.filter((id) => id !== permission.id))} /><span>{permission.name}<span className="block text-xs text-slate-500">{permission.code}</span></span></label>)}</div></div>)}</div></> : <p className="py-12 text-center text-sm text-slate-500">Select a role to review its supported permissions.</p>}</section></div>;
};

export const AdminAdministrationPage: React.FC<{ mode: Mode }> = ({ mode }) => {
  const { navigate } = useApp();
  const onNavigate = (next: Mode) => navigate('admin', { adminSection: next === 'list' ? 'administrators' : next === 'create' ? 'administrator-create' : 'roles-permissions' });
  return <div className="flex flex-col gap-6"><PageHeader mode={mode} onNavigate={onNavigate} />{mode === 'list' && <AdministratorList onNavigate={onNavigate} />}{mode === 'create' && <CreateAdministrator onNavigate={onNavigate} />}{mode === 'roles' && <RolesPermissions />}</div>;
};
