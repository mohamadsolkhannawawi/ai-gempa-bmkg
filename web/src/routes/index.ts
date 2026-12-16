import { AcceptInvitePage } from '@src/domain/auth/accept-invite-page'
import { SignupPage } from '@src/domain/auth/signup-page'
import { VerifyEmailPage } from '@src/domain/auth/verify-email-page'
import { AccountViewPage } from '@src/domain/config-view/account-view-page'
import { AdminCatalogPage } from '@src/domain/config-view/admin-catalog-page'
import { AuditViewPage } from '@src/domain/config-view/audit-view-page'
import { BillingViewPage } from '@src/domain/config-view/billing-view-page'
import { InvoicePrintPage } from '@src/domain/config-view/invoice-print-page'
import { OrganizationViewPage } from '@src/domain/config-view/organization-view-page'
import { PipelineViewPage } from '@src/domain/config-view/pipeline-view-page'
import { PlanViewPage } from '@src/domain/config-view/plan-view-page'
import { ConfigStationViewPage } from '@src/domain/config-view/station-view-page'
import { UserViewPage } from '@src/domain/config-view/user-view-page'
import { EQViewPage } from '@src/domain/eq-view/eq-view-page'
import { OriginLocatorViewPage } from '@src/domain/origin-locator-view/origin-locator-view-page'
import { TermsPage } from '@src/domain/terms/terms-page'
import { RunDetailPage } from '@src/domain/workbench/run-detail-page'
import { WorkbenchPage } from '@src/domain/workbench/workbench-page'
import { Role } from '@src/types/platform'
import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

import { HomePage } from '../domain/home/home-page'
import { StationViewPage } from '../domain/station-view/station-view-page'
import { TraceViewPage } from '../domain/trace-view/trace-view-page'

declare module 'vue-router' {
  interface RouteMeta {
    title?: string
    /** Roles that may open the page (DESIGN §2.1); absent = every signed-in user. */
    roles?: Role[]
    /** Reachable without signing in. */
    public?: boolean
  }
}

const ADMINS: Role[] = ['superadmin', 'org_admin']
const WRITERS: Role[] = ['superadmin', 'org_admin', 'operator']

// Authentication is decided in App.vue (no profile → login screen on any non-public URL),
// so there is no separate /login page inside the signed-in shell.
const routes: RouteRecordRaw[] = [
  { path: '/', name: 'home', component: HomePage, meta: { title: 'Beranda' } },
  { path: '/login', redirect: '/' },

  { path: '/eq-view', name: 'events', component: EQViewPage, meta: { title: 'Gempa' } },
  { path: '/station-view', name: 'stations', component: StationViewPage, meta: { title: 'Stasiun' } },
  { path: '/trace-view', name: 'trace', component: TraceViewPage, meta: { title: 'Trace' } },

  { path: '/origin-locator-view', redirect: '/origin-locator-view/events' },
  {
    path: '/origin-locator-view/events',
    name: 'locator-events',
    component: OriginLocatorViewPage,
    meta: { title: 'Origin Locator' }
  },
  {
    path: '/origin-locator-view/:tab(location|magnitude|picking)/:id',
    name: 'locator-event',
    component: OriginLocatorViewPage,
    meta: { title: 'Origin Locator' }
  },
  // An event tab without an id has nothing to show: send it to the list.
  { path: '/origin-locator-view/:tab(location|magnitude|picking)', redirect: '/origin-locator-view/events' },

  { path: '/workbench', name: 'workbench', component: WorkbenchPage, meta: { title: 'Workbench', roles: WRITERS } },
  {
    path: '/workbench/runs/:id',
    name: 'workbench-run',
    component: RunDetailPage,
    meta: { title: 'Hasil run', roles: WRITERS }
  },

  { path: '/config', redirect: '/config/plan' },
  { path: '/config/plan', name: 'config-plan', component: PlanViewPage, meta: { title: 'Plan & Kredit' } },
  { path: '/config/pipeline', name: 'config-pipeline', component: PipelineViewPage, meta: { title: 'AI Pipeline' } },
  { path: '/config/station', name: 'config-station', component: ConfigStationViewPage, meta: { title: 'Stasiun' } },
  { path: '/config/user', name: 'config-user', component: UserViewPage, meta: { title: 'Anggota', roles: ADMINS } },
  {
    path: '/config/organization',
    name: 'config-organization',
    component: OrganizationViewPage,
    meta: { title: 'Organisasi', roles: ADMINS }
  },
  { path: '/config/billing', name: 'config-billing', component: BillingViewPage, meta: { title: 'Invoice', roles: ADMINS } },
  {
    path: '/config/billing/print/:id',
    name: 'config-billing-print',
    component: InvoicePrintPage,
    meta: { title: 'Cetak invoice', roles: ADMINS }
  },
  { path: '/config/audit', name: 'config-audit', component: AuditViewPage, meta: { title: 'Log Audit', roles: ADMINS } },
  { path: '/config/account', name: 'config-account', component: AccountViewPage, meta: { title: 'Akun' } },
  {
    path: '/admin/catalog',
    name: 'admin-catalog',
    component: AdminCatalogPage,
    meta: { title: 'Katalog platform', roles: ['superadmin'] }
  },

  { path: '/accept-invite', name: 'accept-invite', component: AcceptInvitePage, meta: { title: 'Terima undangan', public: true } },
  { path: '/verify-email', name: 'verify-email', component: VerifyEmailPage, meta: { title: 'Verifikasi email', public: true } },
  { path: '/signup', name: 'signup', component: SignupPage, meta: { title: 'Daftar', public: true } },
  { path: '/terms', name: 'terms', component: TermsPage, meta: { title: 'Ketentuan Layanan', public: true } },

  { path: '/:pathMatch(.*)*', redirect: '/' }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.afterEach((to) => {
  const title = to.meta.title
  document.title = title ? `${title} · Seisra` : 'Seisra'
})

export default router
