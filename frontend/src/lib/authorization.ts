import { ApiUser } from './api';

export function isSuperAdmin(user: ApiUser | null | undefined): boolean {
  return Boolean(user?.is_active && (user.is_super_admin || user.role === 'super_admin'));
}

export function canAccess(user: ApiUser | null | undefined, permission: string): boolean {
  if (!user?.is_active) return false;
  if (isSuperAdmin(user)) return true;
  return Boolean(user.permissions?.includes('*') || user.permissions?.includes(permission));
}
