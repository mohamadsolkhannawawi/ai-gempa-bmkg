import { Role } from '@src/types/platform'

// Order follows the operator workflow and matches the home page cards.
// `roles` limits a menu to some roles (DESIGN §2.1); absent = everyone.
export const NAVBAR_MENUS: Array<{ path: string; label: string; icon: string; roles?: Role[] }> = [
  { path: '/', label: 'Beranda', icon: 'md-home-outlined' },
  { path: '/eq-view', label: 'Gempa', icon: 'la-dot-circle' },
  { path: '/station-view', label: 'Stasiun', icon: 'ri-base-station-line' },
  { path: '/trace-view', label: 'Trace', icon: 'wi-earthquake' },
  { path: '/origin-locator-view/events', label: 'Locator', icon: 'bi-pin-angle' },
  { path: '/workbench', label: 'Workbench', icon: 'ri-flask-line', roles: ['superadmin', 'org_admin', 'operator'] },
  { path: '/config/plan', label: 'Pengaturan', icon: 'md-settings' }
]

export const menusFor = (role?: string) => NAVBAR_MENUS.filter((m) => !m.roles || m.roles.includes(role as Role))
