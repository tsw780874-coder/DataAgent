import { PageView } from '../types';
import { UserRole } from './authTypes';

export const PUBLIC_VIEWS: PageView[] = ['landing', 'login', 'register'];

export const ADMIN_ONLY_VIEWS: PageView[] = ['admin', 'square', 'dev'];

export const USER_VIEWS: PageView[] = [
  'workspace',
  'chat',
  'analytics',
  'data',
  'profile',
  'settings',
];

export function isPublicView(view: PageView): boolean {
  return PUBLIC_VIEWS.includes(view);
}

export function canAccessView(view: PageView, role: UserRole | null | undefined): boolean {
  if (isPublicView(view)) return true;
  if (!role) return false;
  if (role === 'ADMIN') return true;
  return USER_VIEWS.includes(view);
}

export function isAdminRole(role: UserRole | null | undefined): boolean {
  return role === 'ADMIN';
}
