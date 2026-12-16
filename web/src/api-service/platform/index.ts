// Organizations, plans & credits, pipeline, stations of the organization, Workbench and the
// superadmin catalog (docs/DESIGN.md §4). Every number about credits or money comes from here:
// the frontend never computes them itself.
import {
  AdminOrg,
  AdminPlan,
  AlertItem,
  AuditChainCheck,
  AuditEntry,
  CatalogRow,
  CatalogStation,
  CompileResult,
  ImportPreview,
  Invite,
  Invoice,
  Member,
  ModelCard,
  NotificationItem,
  OrgSettings,
  PipelineCatalog,
  PipelineEstimate,
  PipelineSpec,
  PipelineSummary,
  Plan,
  PlatformConfig,
  Profile,
  Quote,
  Role,
  Run,
  RunEstimate,
  RunResults,
  RunTrace,
  TopupConfig,
  UploadSummary,
  UsagePoint,
  WeatherNear
} from '@src/types/platform'
import api from '@src/utils/api'

type Data<T> = { data: T }
const unwrap = <T>(promise: Promise<{ data: Data<T> }>) => promise.then((r) => r.data.data)

// ---- account
export const changePassword = (userId: string, oldPassword: string, newPassword: string) =>
  api.put<{ status: boolean; message: string }>('/user/updatepassword', {
    user_id: userId,
    old_password: oldPassword,
    new_password: newPassword
  }).then((r) => r.data)

export const acceptInvite = (body: { token: string; username: string; password: string }) =>
  api.post<{ status: boolean; message: string }>('/auth/accept-invite', body).then((r) => r.data)
export const verifyEmail = (token: string) =>
  api.post<{ status: boolean; message: string }>('/auth/verify-email', { token }).then((r) => r.data)
export const signup = (body: { org_name: string; username: string; email: string; password: string }) =>
  api.post<{ status: boolean; message: string }>('/auth/signup', body).then((r) => r.data)

// ---- organization
export const getMembers = () => unwrap(api.get<Data<Member[]>>('/org/members'))
export const updateMember = (id: string, body: { role?: Role; is_active?: boolean }) =>
  unwrap(api.put<Data<Member>>(`/org/members/${id}`, body))
export const deactivateMember = (id: string) => api.delete(`/org/members/${id}`)
export const resetMemberPassword = (id: string) =>
  unwrap(api.post<Data<{ temporary_password: string }>>(`/org/members/${id}/reset-password`))
export const getInvites = () => unwrap(api.get<Data<Invite[]>>('/org/invites'))
export const createInvite = (body: { email_or_username: string; role: Role }) =>
  unwrap(api.post<Data<{ _id: string; link: string; expires_at: string }>>('/org/invites', body))
export const revokeInvite = (id: string) => api.delete(`/org/invites/${id}`)
export const getOrgSettings = () => unwrap(api.get<Data<OrgSettings>>('/org/settings'))
export const updateOrgSettings = (body: { name?: string; settings?: OrgSettings['settings'] }) =>
  api.put('/org/settings', body)

// ---- plans and credits
export const getBillingSummary = () =>
  unwrap(api.get<Data<Pick<Profile, 'plan' | 'credits' | 'pipeline'>>>('/billing/summary'))
export const getPlans = () => unwrap(api.get<Data<Plan[]>>('/billing/plans'))
export const getTopupConfig = () => unwrap(api.get<Data<TopupConfig>>('/billing/topup'))
export const getUsage = (days = 30) => unwrap(api.get<Data<UsagePoint[]>>('/billing/usage', { params: { days } }))
export const createQuote = (body: { plan_id?: string; topup_credits?: number }) =>
  unwrap(api.post<Data<Quote>>('/billing/quote', body))
export const checkout = (quoteId: string) =>
  unwrap(api.post<Data<Invoice>>('/billing/checkout', { quote_id: quoteId }))
export const syncInvoice = (id: string) => unwrap(api.post<Data<Invoice>>(`/billing/invoices/${id}/sync`))
export async function openSandbox(id: string) {
  const { redirect_url } = await unwrap(api.post<Data<{ redirect_url: string }>>(`/billing/invoices/${id}/pay`))
  const url = new URL(redirect_url)
  if (url.origin !== 'https://app.sandbox.midtrans.com') throw new Error('Invalid Snap destination')
  window.location.assign(url.href)
}
export const getInvoices = () => unwrap(api.get<Data<Invoice[]>>('/billing/invoices'))
export const markInvoice = (id: string, status: 'paid' | 'void') => api.post(`/billing/invoices/${id}/mark`, { status })
export const getNotifications = () => unwrap(api.get<Data<NotificationItem[]>>('/billing/notifications'))
export const readNotification = (id: string) => api.post(`/billing/notifications/${id}/read`)

// ---- pipeline
export const getPipelineCatalog = () => unwrap(api.get<Data<PipelineCatalog>>('/pipeline/catalog'))
export const getPipelineProfile = () => unwrap(api.get<Data<PipelineSummary>>('/pipeline/profile'))
export const compilePipeline = (stages: PipelineSpec, context: 'live' | 'workbench' = 'live') =>
  unwrap(api.post<Data<CompileResult>>('/pipeline/compile', { stages, context }))
/** `stationCount` asks for the estimate with that many stations instead of the active ones. */
export const estimatePipeline = (stages: PipelineSpec, stationCount?: number) =>
  unwrap(api.post<Data<PipelineEstimate>>('/pipeline/estimate', { stages, station_count: stationCount }))
export const applyPipeline = (body: { mode: 'default'; preset: string } | { mode: 'custom'; stages: PipelineSpec }) =>
  unwrap(api.post<Data<PipelineSummary>>('/pipeline/apply', body))
export const revertPipeline = () => unwrap(api.post<Data<PipelineSummary>>('/pipeline/revert-default'))

// ---- stations of the organization
export const getStationCatalog = (params: { q?: string; network?: string; page?: number; limit?: number }) =>
  unwrap(api.get<Data<{ stations: CatalogStation[]; total: number }>>('/station/catalog', { params }))
export const getOrgStations = () => unwrap(api.get<Data<CatalogStation[]>>('/station/org'))
export const setOrgStation = (stationId: string, enabled: boolean) =>
  unwrap(api.put<Data<{ used: number }>>(`/station/org/${stationId}`, { enabled }))
export const createOrgStation = (body: Partial<CatalogStation>) => unwrap(api.post<Data<CatalogStation>>('/station', body))
export const updateOrgStation = (id: string, body: Partial<CatalogStation>) =>
  unwrap(api.put<Data<CatalogStation>>(`/station/${id}`, body))
export const deleteOrgStation = (id: string) => api.delete(`/station/${id}`)
export const testStationConnection = (body: Partial<CatalogStation>) =>
  unwrap(
    api.post<Data<{ seedlink?: string; fdsn?: string; seedlink_message?: string; fdsn_message?: string; channels: string[] }>>(
      '/station/test-connection',
      body
    )
  )
export const previewStationImport = (body: { format: 'csv' | 'stationxml' | 'url'; content?: string; url?: string }) =>
  unwrap(api.post<Data<ImportPreview>>('/station/import/preview', body))
export const commitStationImport = (previewId: string) =>
  unwrap(api.post<Data<{ added: number; enabled: number }>>('/station/import/commit', { preview_id: previewId }))

// ---- Workbench
export const uploadRunFile = (file: File) => {
  const form = new FormData()
  form.append('file', file)
  return unwrap(
    api.post<Data<{ upload_id: string; summary: UploadSummary; unknown_stations: string[] }>>('/runs/upload', form)
  )
}
export interface RunSource {
  source_type: 'upload' | 'fdsn' | 'snapshot'
  inputs: Record<string, unknown>
}
export const estimateRuns = (source: RunSource, specs: PipelineSpec[]) =>
  unwrap(api.post<Data<{ runs: RunEstimate[]; credits_left: number }>>('/runs/estimate', { ...source, specs }))
export const createRuns = (source: RunSource, specs: PipelineSpec[], label?: string) =>
  unwrap(
    api.post<Data<Array<{ run_id: string; status: string; credits: number; compare_group_id: string | null }>>>('/runs', {
      ...source,
      specs,
      label
    })
  )
export const getRuns = (compareGroup?: string) =>
  unwrap(api.get<Data<Run[]>>('/runs', { params: compareGroup ? { compare_group: compareGroup } : {} }))
export const getRun = (id: string) => unwrap(api.get<Data<Run>>(`/runs/${id}`))
export const getRunResults = (id: string) => unwrap(api.get<Data<RunResults>>(`/runs/${id}/results`))
export const getRunWaveform = (id: string) => unwrap(api.get<Data<RunTrace[]>>(`/runs/${id}/waveform`))
export const deleteRun = (id: string) => api.delete(`/runs/${id}`)

// ---- superadmin catalog
export const getAdminOrgs = () => unwrap(api.get<Data<AdminOrg[]>>('/admin/orgs'))
export const createAdminOrg = (name: string) => unwrap(api.post<Data<{ _id: string }>>('/admin/orgs', { name }))
export const updateAdminOrg = (id: string, body: { status?: 'active' | 'frozen'; plan_id?: string }) =>
  api.put(`/admin/orgs/${id}`, body)
export const getAdminPlans = () => unwrap(api.get<Data<AdminPlan[]>>('/admin/plans'))
export const updateAdminPlan = (planId: string, body: Partial<AdminPlan>) => api.put(`/admin/plans/${planId}`, body)
export const getAdminCatalog = () => unwrap(api.get<Data<CatalogRow[]>>('/admin/catalog'))
export const updateAdminCatalog = (stage: string, tier: string, body: { weight?: number; status?: string }) =>
  api.put(`/admin/catalog/${stage}/${tier}`, body)
export const getAdminModels = () =>
  unwrap(api.get<Data<Array<ModelCard & { _id: string; stage: string; tier: string; status: string }>>>('/admin/models'))
export const createAdminModel = (body: Record<string, unknown>) => api.post('/admin/models', body)
export const getAdminAlerts = () => unwrap(api.get<Data<AlertItem[]>>('/admin/alerts'))
export const resolveAdminAlert = (id: string) => api.put(`/admin/alerts/${id}`)

// ---- audit log (superadmin: every organization; org_admin: own organization)
export const getAuditLog = (params: { limit?: number; before?: string; action?: string }) =>
  unwrap(api.get<Data<{ items: AuditEntry[]; next_before: string | null }>>('/admin/audit', { params }))
export const verifyAuditChain = () => unwrap(api.get<Data<AuditChainCheck>>('/admin/audit/verify'))

// ---- partner platform (Synerra)
export const getPlatformConfig = () => unwrap(api.get<Data<PlatformConfig>>('/platform/config'))
export const getWeatherNear = (lat: number, lon: number) =>
  unwrap(api.get<Data<WeatherNear>>('/weather/near', { params: { lat, lon } }))
