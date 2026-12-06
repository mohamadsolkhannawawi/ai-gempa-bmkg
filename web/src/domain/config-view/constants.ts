import { Role } from '@src/types/platform'

// `roles` limits a menu to some roles (DESIGN §2.1); absent = every signed-in user.
export const CONFIG_MENU: Array<{
  label: string
  description: string
  icon: string
  routeName: string
  url: string
  roles?: Role[]
}> = [
  {
    label: 'Plan & Kredit',
    description: 'Plan, sisa kredit, top-up',
    icon: 'ri-coins-line',
    routeName: 'config-plan',
    url: '/config/plan'
  },
  {
    label: 'AI Pipeline',
    description: 'Fase dan tier model',
    icon: 'gi-sound-waves',
    routeName: 'config-pipeline',
    url: '/config/pipeline'
  },
  {
    label: 'Stasiun',
    description: 'Stasiun yang dipantau organisasi',
    icon: 'ri-base-station-line',
    routeName: 'config-station',
    url: '/config/station'
  },
  {
    label: 'Anggota',
    description: 'Pengguna, role, undangan',
    icon: 'fa-list',
    routeName: 'config-user',
    url: '/config/user',
    roles: ['superadmin', 'org_admin']
  },
  {
    label: 'Organisasi',
    description: 'Nama, batas run, fallback',
    icon: 'ri-building-line',
    routeName: 'config-organization',
    url: '/config/organization',
    roles: ['superadmin', 'org_admin']
  },
  {
    label: 'Invoice',
    description: 'Tagihan plan dan top-up',
    icon: 'ri-file-list-3-line',
    routeName: 'config-billing',
    url: '/config/billing',
    roles: ['superadmin', 'org_admin']
  },
  {
    label: 'Log Audit',
    description: 'Jejak login dan perubahan admin',
    icon: 'ri-history-line',
    routeName: 'config-audit',
    url: '/config/audit',
    roles: ['superadmin', 'org_admin']
  },
  {
    label: 'Akun',
    description: 'Profil dan password',
    icon: 'ri-user-line',
    routeName: 'config-account',
    url: '/config/account'
  },
  {
    label: 'Katalog platform',
    description: 'Organisasi, plan, bobot tier, model',
    icon: 'ri-settings-3-line',
    routeName: 'admin-catalog',
    url: '/admin/catalog',
    roles: ['superadmin']
  }
]

export const configMenuFor = (role?: string) =>
  CONFIG_MENU.filter((menu) => !menu.roles || menu.roles.includes(role as Role))
