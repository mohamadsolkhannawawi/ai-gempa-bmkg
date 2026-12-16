// Preview stand-in for the organization, plan & credit, pipeline, station, Workbench and
// superadmin endpoints (DESIGN §4). It mirrors the backend rules (PricingService, compile_spec,
// billing_service) closely enough to exercise every UI state; it is not a second implementation
// of those rules and never ships in production builds.
//
// Knobs (query string, remembered per tab): ?role=viewer&plan=free&credits=0&degraded=1&mustchange=1
import type {
  AuditEntry,
  CatalogStation,
  ExecutionMeta,
  Invite,
  Invoice,
  Issue,
  Member,
  NotificationItem,
  Plan,
  PlanAction,
  Quote,
  Role,
  Run,
  Stage,
  Tier,
  TierStatus,
  TopupConfig
} from '@src/types/platform'

import * as fixtures from './fixtures'

type Params = Record<string, unknown>
type Result = [status: number, data: unknown]
export type Handler = (ctx: { params: Params; body: any; match: RegExpMatchArray }) => Result

interface TierProfiles {
  stages: Stage[]
  tiers: Tier[]
  weights: Record<Tier, number>
  default_status: Record<Stage, Record<Tier, TierStatus>>
  presets: Record<string, { name: string; tier: Tier; default?: boolean }>
  fallback: { tier: Tier; max_stations: number }
  params: Record<Stage, Record<Tier, { algorithm: string }>>
  fields: Record<Stage, Record<Tier, string[]>>
}

// shared/tier-profiles.json is the single source of tier numbers. A glob (not an import) so the
// web Docker build, whose context has no ../shared, still resolves this module.
const cfg = Object.values(
  import.meta.glob('../../../shared/tier-profiles.json', { eager: true, import: 'default' })
)[0] as TierProfiles
if (!cfg) throw new Error('[preview] shared/tier-profiles.json not found next to web/')

const ok = (data: unknown, extra: Record<string, unknown> = {}): Result => [
  200,
  { status: true, message: 'ok (preview)', data, ...extra }
]
const fail = (status: number, code: string, message: string): Result => [status, { status: false, code, message, data: null }]
const iso = (d: Date) => d.toISOString()
const daysFromNow = (n: number) => new Date(Date.now() + n * 86_400_000)
const uid = (prefix: string) => `${prefix}-${Date.now().toString(36)}${Math.random().toString(36).slice(2, 6)}`
const r3 = (n: number) => Math.round(n * 1000) / 1000

// ------------------------------------------------------------------ knobs

const KNOB_KEY = 'preview-knobs'
interface Knobs {
  role: Role
  plan: string
  credits: number | null
  degraded: boolean
  /** signed in with a temporary password: every page redirects to /config/account until it is changed */
  mustchange: boolean
  /** Synerra link and weather card: station (default), nowcast, none (nothing near), error, off (not configured) */
  synerra: 'station' | 'nowcast' | 'none' | 'error' | 'off'
}
const readKnobs = (): Knobs => {
  const saved = JSON.parse(sessionStorage.getItem(KNOB_KEY) ?? '{}')
  const q = new URLSearchParams(location.search)
  for (const key of ['role', 'plan', 'credits', 'degraded', 'mustchange', 'synerra']) if (q.has(key)) saved[key] = q.get(key)
  sessionStorage.setItem(KNOB_KEY, JSON.stringify(saved))
  return {
    role: (['superadmin', 'org_admin', 'operator', 'viewer'].includes(saved.role) ? saved.role : 'org_admin') as Role,
    plan: ['free', 'basic', 'pro', 'institusi'].includes(saved.plan) ? saved.plan : 'basic',
    credits: saved.credits === undefined || saved.credits === '' ? null : Number(saved.credits),
    degraded: saved.degraded === '1' || saved.degraded === 'true',
    mustchange: saved.mustchange === '1' || saved.mustchange === 'true',
    synerra: ['station', 'nowcast', 'none', 'error', 'off'].includes(saved.synerra) ? saved.synerra : 'station'
  }
}
export const knobs = readKnobs()

const SYNERRA_URL = 'https://synerra.preview.local'

/** GET /weather/near fixture: Manado station (observation + hourly forecast) or a nowcast point. */
const weatherNear = (lat: number, lon: number) => {
  const hour = 3_600_000
  const now = Math.floor(Date.now() / hour) * hour
  const station =
    knobs.synerra === 'station'
      ? {
          id: 'manado',
          name: 'Manado',
          distance_km: 42.6,
          observation: { time: iso(new Date(now)), temperature: 27.4, humidity: 84, wind_speed: 2.1, wind_direction: 230, rainfall_last_hour: 1.2 },
          forecast_status: 'available',
          forecast: [1, 2, 3, 4, 5, 6].map((h) => ({
            lead_hour: h,
            interval_start: iso(new Date(now + (h - 1) * hour)),
            interval_end: iso(new Date(now + h * hour)),
            rainfall: [0.8, 2.4, 1.1, 0.3, 0, 0][h - 1],
            rain_probability: [0.62, 0.71, 0.48, 0.25, 0.12, 0.08][h - 1],
            temperature: [27.1, 26.6, 26.2, 25.9, 25.7, 25.5][h - 1]
          }))
        }
      : null
  const nowcast =
    knobs.synerra === 'nowcast'
      ? { slot: iso(new Date(now)), items: [0, 30, 60, 90, 120, 180].map((m, i) => ({ lead_minutes: m, rain_mm_h: [4.2, 6.8, 3.1, 1.4, 0.6, 0][i] })) }
      : null
  return { query: { lat, lon }, station, nowcast, url: station ? `${SYNERRA_URL}/?station=manado` : `${SYNERRA_URL}/peta/` }
}

// ------------------------------------------------------------------ pricing (mirrors PricingService)

type Spec = Record<Stage, { enabled: boolean; tier?: Tier }>
const catalogRows = cfg.stages.flatMap((stage) =>
  cfg.tiers.map((tier) => ({ stage, tier, weight: cfg.weights[tier], status: cfg.default_status[stage][tier], version: 1 }))
)
const row = (stage: Stage, tier: Tier) => catalogRows.find((r) => r.stage === stage && r.tier === tier)!
const rank = (tier: Tier) => cfg.tiers.indexOf(tier)

const billingWeight = (stage: Stage, tier: Tier) => {
  const { status, weight } = row(stage, tier)
  if (status === 'available') return weight
  const lower = cfg.tiers.slice(0, rank(tier)).reverse().find((t) => row(stage, t).status === 'available')
  return row(stage, lower ?? cfg.tiers[0]).weight
}
const normalize = (spec: Partial<Spec> | undefined): Spec =>
  Object.fromEntries(
    cfg.stages.map((s) => [s, spec?.[s]?.enabled ? { enabled: true, tier: spec[s]!.tier } : { enabled: false }])
  ) as Spec
const presetSpec = (preset: string): Spec =>
  Object.fromEntries(cfg.stages.map((s) => [s, { enabled: true, tier: cfg.presets[preset].tier }])) as Spec
const lines = (spec: Spec) =>
  cfg.stages.map((stage) => {
    const e = spec[stage]
    if (!e.enabled || !e.tier) return { stage, enabled: false, weight: 0, billing_weight: 0 }
    const { status, weight } = row(stage, e.tier)
    return { stage, enabled: true, tier: e.tier, status, weight, billing_weight: status === 'planned' ? 0 : billingWeight(stage, e.tier) }
  })
const weights = (spec: Spec) => {
  const l = lines(spec)
  return [l.reduce((a, x) => a + x.weight, 0), l.reduce((a, x) => a + x.billing_weight, 0)] as const
}

const MESSAGES: Record<string, string> = {
  NO_STAGE_ENABLED: 'Aktifkan minimal satu fase.',
  PPICK_REQUIRED_LIVE: 'P-Pick wajib aktif untuk data live: fase lain membutuhkan pick.',
  LOCMAG_NEEDS_ASSOCIATION: 'LocMag membutuhkan Association (atau unggahan cluster di Workbench).',
  PICKS_INPUT_REQUIRED: 'P-Pick mati: unggah CSV pick sebagai input.',
  TIER_ABOVE_PLAN: 'Tier ini tidak tersedia di plan Anda.',
  TIER_PLANNED: 'Tier ini belum tersedia.',
  LOCMAG_HIGH_NEEDS_MULTI_STATION: 'LocMag High ke atas membutuhkan Association minimal Medium.',
  NO_S_PHASE: 'Phase Arrival mati: LocMag memakai waktu P dari P-Pick, tanpa fase S.',
  TIER_PREVIEW: 'Tier Preview: model khususnya belum lulus benchmark; kredit dihitung seperti tier di bawahnya.',
  CREDITS_INSUFFICIENT: 'Perkiraan pemakaian bulan ini melebihi sisa kredit.'
}
const issue = (code: string, stage?: Stage): Issue => ({ code, message: MESSAGES[code], ...(stage ? { stage } : {}) })

const compile = (raw: Partial<Spec>, context: 'live' | 'workbench', inputs: { picks?: boolean; clusters?: boolean } = {}) => {
  const spec = normalize(raw)
  const errors: Issue[] = []
  const warnings: Issue[] = []
  const tier_status: Partial<Record<Stage, TierStatus>> = {}
  for (const stage of cfg.stages) {
    const tier = spec[stage].tier
    if (!spec[stage].enabled || !tier) continue
    const status = row(stage, tier).status
    tier_status[stage] = status
    if (status === 'planned') errors.push(issue('TIER_PLANNED', stage))
    else if (rank(tier) > rank(plan().max_tier)) errors.push(issue('TIER_ABOVE_PLAN', stage))
    else if (status === 'preview') warnings.push(issue('TIER_PREVIEW', stage))
  }
  const on = (s: Stage) => spec[s].enabled
  if (!cfg.stages.some(on)) errors.push(issue('NO_STAGE_ENABLED'))
  if (!on('p_pick')) {
    if (context === 'live') errors.push(issue('PPICK_REQUIRED_LIVE', 'p_pick'))
    else if (cfg.stages.some(on) && !inputs.picks) errors.push(issue('PICKS_INPUT_REQUIRED', 'p_pick'))
  }
  if (on('locmag') && !on('association') && (context === 'live' || !inputs.clusters))
    errors.push(issue('LOCMAG_NEEDS_ASSOCIATION', 'locmag'))
  if (on('locmag') && on('association') && rank(spec.locmag.tier!) >= rank('high') && spec.association.tier === 'low')
    errors.push(issue('LOCMAG_HIGH_NEEDS_MULTI_STATION', 'locmag'))
  if (on('locmag') && !on('phase_arrival')) warnings.push(issue('NO_S_PHASE', 'phase_arrival'))
  const hash = cfg.stages.map((s) => (spec[s].enabled ? `${s}:${spec[s].tier}` : `${s}:off`)).join('|')
  return { valid: !errors.length, errors, warnings, spec_hash: `preview:${btoa(hash).slice(0, 24)}`, tier_status }
}

// ------------------------------------------------------------------ in-memory state

const PLANS: Array<Omit<Plan, 'action'>> = [
  { plan_id: 'free', name: 'Gratis', price_idr: 0, monthly_credits: 30_000, station_quota: 5, max_tier: 'medium', is_free: true, purchasable: true },
  { plan_id: 'basic', name: 'Basic', price_idr: 599_000, monthly_credits: 120_000, station_quota: 15, max_tier: 'high', is_free: false, purchasable: true },
  { plan_id: 'pro', name: 'Pro', price_idr: 1_499_000, monthly_credits: 500_000, station_quota: 40, max_tier: 'extra_high', is_free: false, purchasable: true },
  { plan_id: 'institusi', name: 'Institusi', price_idr: 0, monthly_credits: 5_000_000, station_quota: 500, max_tier: 'extra_high', is_free: false, purchasable: false, contact_only: true }
]
const TOPUP_CONFIG: TopupConfig = {
  price_idr_per_step: 75_000,
  step: 10_000,
  packages: [10_000, 50_000, 100_000, 250_000],
  max: 1_000_000,
  validity_days: 365
}
const ORG = { id: 'preview-org-1', name: 'BPBD Preview', slug: 'bpbd-preview' }
const periodStart = new Date(new Date().getFullYear(), new Date().getMonth(), 1)
const periodEnd = new Date(periodStart.getFullYear(), periodStart.getMonth() + 1, 1)
const nextPeriodEnd = new Date(periodEnd.getFullYear(), periodEnd.getMonth() + 1, 1)

const state = {
  planId: knobs.plan,
  pendingPlanId: null as string | null,
  nextPlanPaid: false,
  topup: 15_000,
  used: 0,
  profile: { mode: 'default' as 'default' | 'custom', preset: 'standard' as string | null, version: 1, spec: presetSpec('standard') },
  orgStations: new Set(fixtures.stations.slice(0, 5).map((s) => s._id)),
  catalog: fixtures.stations.map(
    (s): CatalogStation => ({ ...s, owner_org_id: null, status: s.status === 'disabled' ? 'offline' : 'online' })
  ),
  members: [] as Member[],
  invites: [] as Invite[],
  invoices: [] as Invoice[],
  quotes: new Map<string, Quote>(),
  notifications: [] as NotificationItem[],
  runs: [] as Run[],
  uploads: new Map<string, { stations: string[]; station_hours: number; picks_csv: boolean; clusters_csv: boolean }>(),
  importPreviews: new Map<string, CatalogStation[]>(),
  orgSettings: { workbench_max_credits_per_run: 5_000, fallback_station_ids: [] as string[] },
  orgName: ORG.name,
  orgs: [
    { _id: ORG.id, name: ORG.name, slug: ORG.slug, status: 'active', plan_id: knobs.plan, members: 4 },
    { _id: 'preview-org-default', name: 'Seisra Default', slug: 'seisra-default', status: 'active', plan_id: 'institusi', members: 12 }
  ],
  models: <Array<Record<string, any>>>[
    { _id: 'preview-model-1', stage: 'locmag', tier: 'medium', status: 'available', model_id: 'locmag-cnn', version: '1.0', metrics: { erh_km: 8.4, mag_mae: 0.31 }, benchmark_version: 'bench-2026.1' }
  ],
  alerts: [{ _id: 'preview-alert-1', type: 'ledger_mismatch', at: iso(daysFromNow(-1)), org_id: ORG.id, diff: 12 }]
}
state.used = r3(Math.min(plan().monthly_credits * 0.42, plan().monthly_credits))

export function plan() {
  return PLANS.find((p) => p.plan_id === state.planId)!
}
const stationsUsed = () => state.orgStations.size
const granted = () => plan().monthly_credits
const availableCredits = () => granted() + state.topup
const creditsLeft = () => (knobs.credits !== null ? knobs.credits : r3(Math.max(availableCredits() - state.used, 0)))
const planCreditsLeft = () =>
  knobs.credits !== null
    ? r3(Math.max(Math.min(knobs.credits, granted()), 0))
    : r3(Math.max(granted() - state.used, 0))
const topupCreditsLeft = () =>
  knobs.credits !== null
    ? r3(Math.max(knobs.credits - planCreditsLeft(), 0))
    : r3(Math.max(creditsLeft() - planCreditsLeft(), 0))
const exhausted = () => knobs.degraded || creditsLeft() <= 0
const effectiveUsed = () => (knobs.credits !== null ? r3(Math.max(availableCredits() - creditsLeft(), 0)) : state.used)

const profileSummary = () => {
  const [weight, billed] = weights(state.profile.spec)
  return {
    mode: state.profile.mode,
    preset: state.profile.preset,
    version: state.profile.version,
    spec: state.profile.spec,
    tiers: Object.fromEntries(cfg.stages.filter((s) => state.profile.spec[s].enabled).map((s) => [s, state.profile.spec[s].tier])),
    weight_per_station_hour: weight,
    billing_weight: billed,
    draft_spec: null
  }
}
const ratePerHour = () => (exhausted() ? 0 : weights(state.profile.spec)[1] * stationsUsed())
const exhaustDate = (rate: number) => (rate > 0 && creditsLeft() > 0 ? iso(new Date(Date.now() + (creditsLeft() / rate) * 3_600_000)) : null)
const lastsPeriod = (rate: number) => {
  if (exhausted()) return false
  const est = exhaustDate(rate)
  return !est || new Date(est) >= periodEnd
}

const nextPlanSummary = () => {
  const cur = plan()
  if (state.pendingPlanId) {
    const pending = PLANS.find((p) => p.plan_id === state.pendingPlanId)!
    return { id: pending.plan_id, name: pending.name, paid: true }
  }
  if (cur.is_free) return { id: cur.plan_id, name: cur.name, paid: true }
  if (state.nextPlanPaid) return { id: cur.plan_id, name: cur.name, paid: true }
  return { id: 'free', name: 'Gratis', paid: false }
}

const planAction = (p: (typeof PLANS)[number]): PlanAction => {
  const cur = plan()
  if (p.plan_id === cur.plan_id) {
    return !cur.is_free && !cur.contact_only && !state.nextPlanPaid && !state.pendingPlanId ? 'renew' : 'current'
  }
  if (!p.purchasable || p.contact_only) return 'unavailable'
  if (p.monthly_credits > cur.monthly_credits) return 'upgrade'
  return state.nextPlanPaid || nextPlanSummary().id === p.plan_id ? 'unavailable' : 'downgrade'
}

export const accountSummary = () => {
  const cur = plan()
  const rate = ratePerHour()
  const next = nextPlanSummary()
  const autoRenew = cur.is_free
  return {
    org: ORG.name === state.orgName ? ORG : { ...ORG, name: state.orgName },
    plan: {
      id: cur.plan_id,
      name: cur.name,
      price_idr: cur.price_idr,
      max_tier: cur.max_tier,
      station_quota: cur.station_quota,
      stations_used: stationsUsed(),
      period_start: iso(periodStart),
      period_end: iso(periodEnd),
      pending_plan_id: state.pendingPlanId,
      status: 'active',
      auto_renew: autoRenew,
      can_renew: !autoRenew && !next.paid,
      next_plan: next
    },
    credits: {
      monthly: granted(),
      topup: topupCreditsLeft(),
      used: effectiveUsed(),
      left: creditsLeft(),
      plan_left: planCreditsLeft(),
      accrued: exhausted() ? 0 : r3(rate * 0.42),
      available: availableCredits(),
      lasts_period: lastsPeriod(rate),
      used_pct: Math.min(100, Math.round((100 * effectiveUsed()) / Math.max(availableCredits(), 1))),
      rate_per_hour: rate,
      exhaust_date_estimate: exhaustDate(rate),
      exhausted: exhausted()
    },
    pipeline: profileSummary()
  }
}

/** execution_meta that the live lane of this organization would stamp (DESIGN §3.2). */
export const liveMeta = (): ExecutionMeta => {
  const spec = exhausted() ? presetSpec(Object.keys(cfg.presets).find((k) => cfg.presets[k].tier === cfg.fallback.tier)!) : state.profile.spec
  const executed = cfg.stages.filter((s) => spec[s].enabled)
  return {
    source: 'live',
    lane_id: `lane-${btoa(executed.map((s) => spec[s].tier).join('')).slice(0, 8)}`,
    run_id: null,
    mode: state.profile.mode,
    preset: state.profile.preset,
    stages_executed: executed,
    stages_skipped: cfg.stages.filter((s) => !spec[s].enabled),
    tiers: Object.fromEntries(executed.map((s) => [s, spec[s].tier])),
    tier_status: Object.fromEntries(executed.map((s) => [s, row(s, spec[s].tier!).status])),
    degraded: exhausted() ? { reason: 'quota_exhausted' } : null
  }
}

// Members of the preview organization; the signed-in user is the first one.
state.members = [
  { _id: fixtures.profile._id, username: fixtures.profile.username, email: 'admin@preview.local', role: knobs.role, region: 'Pusat', is_active: true, must_change_password: false },
  { _id: 'preview-user-jabar', username: 'operator-jabar', email: 'jabar@preview.local', role: 'operator', region: 'Jawa Barat', is_active: true, must_change_password: false },
  { _id: 'preview-user-maluku', username: 'operator-maluku', email: null, role: 'operator', region: 'Maluku', is_active: true, must_change_password: true },
  { _id: 'preview-user-viewer', username: 'pemantau-ntt', email: 'ntt@preview.local', role: 'viewer', region: 'Nusa Tenggara', is_active: false, must_change_password: false }
]
state.invites = [{ _id: 'preview-invite-1', email_or_username: 'baru@preview.local', role: 'operator', expires_at: iso(daysFromNow(5)), expired: false }]
state.invoices = [
  { _id: 'preview-inv-1', number: `INV-${new Date().getFullYear()}-000001`, org_id: ORG.id, items: [{ type: 'plan', name: 'Basic', plan_id: 'basic', amount_idr: 599_000 }], amount_idr: 599_000, status: 'paid', provider: 'manual', created_at: iso(daysFromNow(-20)), marked_at: iso(daysFromNow(-19)) },
  { _id: 'preview-inv-2', number: `INV-${new Date().getFullYear()}-000002`, org_id: ORG.id, items: [{ type: 'topup', credits: 20_000, amount_idr: 150_000 }], amount_idr: 150_000, status: 'pending', provider: 'manual', created_at: iso(daysFromNow(-2)) }
]
// Audit log: newest first, two organizations so superadmin vs org_admin scoping shows.
const OTHER_ORG = 'preview-org-default'
type AuditRow = [daysAgo: number, actor: string | null, org: string, action: string, objectType: string, objectId: string | null, ip: string, result: AuditEntry['result'], detail?: Record<string, unknown>]
const auditLog: AuditEntry[] = (
  <AuditRow[]>[
    [0.02, 'admin-preview', ORG.id, 'auth.login', 'user', fixtures.profile._id, '10.10.1.20', 'success'],
    [0.1, 'operator-maluku', ORG.id, 'auth.login', 'user', 'preview-user-maluku', '36.71.4.12', 'failure', { reason: 'invalid_credentials' }],
    [0.11, 'operator-maluku', ORG.id, 'auth.login', 'user', 'preview-user-maluku', '36.71.4.12', 'failure', { reason: 'invalid_credentials' }],
    [0.12, 'operator-maluku', ORG.id, 'auth.login', 'user', 'preview-user-maluku', '36.71.4.12', 'failure', { reason: 'locked' }],
    [0.2, 'viewer-preview', ORG.id, 'access.denied', 'endpoint', 'PUT /api/v1/org/settings', '10.10.1.31', 'failure', { code: 'FORBIDDEN' }],
    [0.3, 'admin-preview', ORG.id, 'auth.password_reset', 'user', 'preview-user-maluku', '10.10.1.20', 'success'],
    [0.6, 'admin-preview', ORG.id, 'station.enable', 'station', 'preview-station-ugm', '10.10.1.20', 'success'],
    [0.9, 'admin-preview', ORG.id, 'pipeline.apply', 'pipeline', 'v3', '10.10.1.20', 'success', { mode: 'default', preset: 'standard' }],
    [1.2, 'superadmin', OTHER_ORG, 'admin.catalog_update', 'catalog', 'locmag/high', '10.0.0.5', 'success', { weight: 4 }],
    [1.5, 'admin-preview', ORG.id, 'org.invite_create', 'invite', 'preview-invite-1', '10.10.1.20', 'success', { role: 'operator' }],
    [2, 'admin-preview', ORG.id, 'billing.checkout', 'invoice', 'preview-inv-2', '10.10.1.20', 'success', { number: 'INV-2026-000002', amount_idr: 150_000 }],
    [3, 'operator-jabar', ORG.id, 'run.delete', 'run', 'preview-run-old', '114.5.20.8', 'success'],
    [4, 'superadmin', OTHER_ORG, 'admin.org_update', 'org', OTHER_ORG, '10.0.0.5', 'success', { status: 'active' }],
    [6, 'admin-preview', ORG.id, 'org.member_deactivate', 'user', 'preview-user-viewer', '10.10.1.20', 'success'],
    [9, 'admin-preview', ORG.id, 'station.import', 'station', null, '10.10.1.20', 'success', { added: 6 }],
    [20, 'superadmin', ORG.id, 'billing.invoice_mark', 'invoice', 'preview-inv-1', '10.0.0.5', 'success', { status: 'paid' }]
  ]
).map(([ago, actor, org, action, objectType, objectId, ip, result, detail], i, all) => ({
  _id: `preview-audit-${i}`,
  at: iso(daysFromNow(-ago)),
  actor_id: actor,
  actor_username: actor,
  org_id: org,
  action,
  object_type: objectType,
  object_id: objectId,
  ip,
  result,
  detail: detail ?? null,
  seq: all.length - i,
  prev_hash: i === all.length - 1 ? null : `preview${(all.length - i - 1).toString(16).padStart(8, '0')}`,
  hash: `preview${(all.length - i).toString(16).padStart(8, '0')}`
}))

if (exhausted()) state.notifications.push({ _id: 'preview-notif-1', type: 'fallback_on', at: iso(daysFromNow(-0.1)) })
else if (state.used / granted() >= 0.8) state.notifications.push({ _id: 'preview-notif-1', type: 'credits_80', at: iso(daysFromNow(-0.5)) })

// A finished compare pair so the run pages have something to show.
const seedRun = (id: string, preset: string, group: string, ago: number): Run => {
  const [, billed] = weights(presetSpec(preset))
  return {
    run_id: id,
    label: 'Gempa Garut (contoh)',
    status: 'done',
    spec: presetSpec(preset),
    compare_group_id: group,
    station_hours: 1.5,
    credits_reserved: r3(billed * 1.5),
    credits_charged: r3(billed * 1.5),
    progress: { published: 100, traces: 12 },
    created_at: iso(daysFromNow(-ago)),
    finished_at: iso(daysFromNow(-ago + 0.01)),
    source: { type: 'upload', upload_id: 'preview-upload-seed' }
  }
}
state.runs = [seedRun('preview-run-a', 'hemat', 'preview-group-1', 1), seedRun('preview-run-b', 'presisi', 'preview-group-1', 1)]

/**
 * Results of a run: richer tiers produce more picks, S arrivals and uncertainty fields (the
 * tier-profiles `fields`), and the docs carry `station`, latency per stage and magnitudes.
 */
const runResults = (run: Run) => {
  const spec = normalize(run.spec)
  const executed = cfg.stages.filter((s) => spec[s].enabled)
  const level = (s: Stage) => (spec[s].enabled && spec[s].tier ? rank(spec[s].tier!) : -1)
  const latency = Object.fromEntries(executed.map((s) => [s, 40 + 60 * level(s) + (s === 'locmag' ? 120 : 0)]))
  const metaFor = (stage: Stage): ExecutionMeta => {
    return {
      source: 'sandbox',
      run_id: run.run_id,
      stages_executed: executed,
      stages_skipped: cfg.stages.filter((s) => !spec[s].enabled),
      tiers: Object.fromEntries(executed.map((s) => [s, spec[s].tier])),
      tier_status: Object.fromEntries(executed.map((s) => [s, row(s, spec[s].tier!).status])),
      degraded: null,
      // like the workers: each doc carries the latency of the stages up to and including its own
      latency_ms: Object.fromEntries(Object.entries(latency).filter(([s]) => cfg.stages.indexOf(s as Stage) <= cfg.stages.indexOf(stage))),
      model_variants: Object.fromEntries(executed.map((s) => [s, `${cfg.params[s][spec[s].tier!].algorithm}[${spec[s].tier}]`]))
    }
  }
  const stamp = <T extends Record<string, unknown>>(stage: Stage, doc: T) => ({ ...doc, execution_meta: metaFor(stage) })
  const event = fixtures.events[0]
  const stations = event.arrivals.filter((a) => a.phase_type === 'P').map((a) => a.station_details)
  const pick = level('p_pick') < 0 ? [] : stations.slice(0, 2 + level('p_pick')).map((s, i) => stamp('p_pick', {
    _id: `${run.run_id}-pick-${i}`, station_id: s._id, station: `${s.network}.${s.code}`, timestamp: event.arrivals[i * 2]?.timestamp,
    ...(level('p_pick') >= 1 ? { snr_db: r3(8 + level('p_pick') * 4 + i) } : {}),
    ...(level('p_pick') >= 2 ? { confidence: r3(0.7 + level('p_pick') * 0.08), pick_quality: 'B' } : {}),
    ...(level('p_pick') >= 3 ? { uncertainty_sec: 0.06 } : {})
  }))
  const sTime = (t: string) => new Date(new Date(t).getTime() + 7_500).toISOString()
  const arrival = level('phase_arrival') < 0 ? [] : pick.flatMap((p) => [
    stamp('phase_arrival', { _id: `${p._id}-P`, phase_type: 'P', station: p.station, timestamp: p.timestamp, ...(level('phase_arrival') >= 3 ? { dt_p: 0.11 } : {}) }),
    ...(level('phase_arrival') >= 1
      ? [stamp('phase_arrival', { _id: `${p._id}-S`, phase_type: 'S', station: p.station, timestamp: sTime(p.timestamp), ...(level('phase_arrival') >= 2 ? { sp_interval: 7.5 } : {}), ...(level('phase_arrival') >= 3 ? { dt_s: 0.2 } : {}) })]
      : [])
  ])
  const cluster = level('association') < 0 ? [] : level('association') === 0
    ? pick.map((p, i) => stamp('association', { _id: `${run.run_id}-cl-${i}`, picks: [p._id] }))
    : [stamp('association', {
        _id: `${run.run_id}-cl-0`, picks: pick.map((p) => p._id), origin_time: event.cluster_detail[0].origin_time,
        ...(level('association') >= 2 ? { azimuth_gap: 140 - 40 * (level('association') - 2), rms_residual: 0.6 } : {}),
        ...(level('association') >= 3 ? { association_score: 0.83 } : {})
      })]
  const events = level('locmag') < 0 ? [] : cluster.slice(0, level('association') === 0 ? 1 : cluster.length).map((c, i) => {
    const magnitude = r3(3.6 + level('locmag') * 0.3)
    return stamp('locmag', {
      _id: `${run.run_id}-ev-${i}`, latitude: event.latitude + 0.02 * (3 - level('locmag')), longitude: event.longitude,
      depth: level('locmag') === 0 ? 10 : event.depth, depth_fixed: level('locmag') === 0, magnitude,
      origin_time: event.cluster_detail[0].origin_time,
      magnitudes: pick.map((p, k) => ({ station: p.station, magnitude: r3(magnitude + (k % 2 ? 0.1 : -0.1)) })),
      arrival_source: level('phase_arrival') < 0 ? 'p_pick' : 'phase_arrival', cluster: c, created_at: iso(new Date()),
      ...(level('locmag') >= 2 ? { erh_km: r3(12 - level('locmag') * 2.5), erz_km: r3(18 - level('locmag') * 3), mag_uncertainty: 0.2 } : {}),
      ...(level('locmag') >= 3 ? { error_ellipse: { major_km: 9.2, minor_km: 4.1, azimuth_deg: 37 }, confidence_level: 0.9 } : {})
    })
  })
  return { pick, arrival, cluster, event: events }
}

/** GET /runs/:id/waveform: a synthetic 3-component trace per station, P then S onset. */
const runWaveform = (run: Run) =>
  runResults(run).pick.map((p) => {
    const start = new Date(new Date(p.timestamp as string).getTime() - 20_000)
    const delta = 0.1
    const comp = (seed: number, sAmp: number) => ({
      start: iso(start),
      delta,
      data: Array.from({ length: 600 }, (_, k) => {
        const t = k * delta
        const noise = Math.sin(k * 1.7 + seed) * 0.05
        const p = t > 20 ? Math.exp(-(t - 20) / 4) * Math.sin(t * 9 + seed) : 0
        const s = t > 27.5 ? sAmp * Math.exp(-(t - 27.5) / 6) * Math.sin(t * 5 + seed) : 0
        return r3(noise + p + s)
      })
    })
    return { station: p.station, components: { Z: comp(1, 0.8), N: comp(2, 1.6), E: comp(3, 1.4) } }
  })

// ------------------------------------------------------------------ route table

const canWrite = () => knobs.role !== 'viewer'
const isAdmin = () => knobs.role === 'superadmin' || knobs.role === 'org_admin'
const forbidden = () => fail(403, 'FORBIDDEN', 'Peran Anda tidak boleh melakukan ini.')
const runSourceHours = (body: any) => {
  if (body?.source_type === 'upload') return state.uploads.get(body.inputs?.upload_id)?.station_hours ?? 0
  const n = (body?.inputs?.stations ?? []).length
  if (body?.source_type === 'snapshot') return r3((n * Number(body.inputs?.minutes ?? 10)) / 60)
  const ms = new Date(body?.inputs?.end).getTime() - new Date(body?.inputs?.start).getTime()
  return Number.isFinite(ms) && ms > 0 ? r3((n * ms) / 3_600_000) : 0
}
const estimateRuns = (body: any) => {
  const hours = runSourceHours(body)
  const upload = state.uploads.get(body?.inputs?.upload_id)
  return (body?.specs ?? []).map((spec: Spec) => {
    const c = compile(spec, 'workbench', { picks: upload?.picks_csv, clusters: upload?.clusters_csv })
    return { ...c, station_hours: hours, credits: c.valid ? r3(weights(normalize(spec))[1] * hours) : 0 }
  })
}

/** GET /user/me: the user with organization, plan, credits and pipeline (DESIGN §4.3). */
export const me = () =>
  ok({ ...fixtures.profile, role: knobs.role, org_id: ORG.id, email: 'admin@preview.local', must_change_password: knobs.mustchange, ...accountSummary() })

export const platformRoutes: Array<[method: string, pattern: RegExp, handler: Handler]> = [
  // ---- account
  ['put', /^\/user\/updatepassword$/, ({ body }) => {
    const pw = String(body?.new_password ?? '')
    if (pw.length < 8) return fail(400, 'VALIDATION_ERROR', 'Password baru minimal 8 karakter.')
    if (!/[A-Za-z]/.test(pw) || !/\d/.test(pw)) return fail(400, 'VALIDATION_ERROR', 'Password harus berisi huruf dan angka.')
    knobs.mustchange = false // only for this page load; the knob in sessionStorage stays
    return [200, { status: true, message: 'Password diganti' }]
  }],
  ['post', /^\/auth\/accept-invite$/, ({ body }) => body?.token ? [200, { status: true, message: 'Akun dibuat. Silakan masuk.' }] : fail(400, 'INVITE_INVALID', 'Undangan tidak valid.')],
  ['post', /^\/auth\/verify-email$/, () => [200, { status: true, message: 'Email terverifikasi.' }]],
  ['post', /^\/auth\/signup$/, () => [200, { status: true, message: 'Organisasi dibuat. Cek email untuk verifikasi.' }]],

  // ---- partner platform (Synerra)
  ['get', /^\/platform\/config$/, () => ok({ synerra_url: knobs.synerra === 'off' ? null : SYNERRA_URL })],
  ['get', /^\/weather\/near$/, ({ params }) => {
    if (knobs.synerra === 'off') return fail(503, 'SYNERRA_UNAVAILABLE', 'Integrasi cuaca Synerra belum dikonfigurasi')
    if (knobs.synerra === 'error') return fail(503, 'SYNERRA_UNAVAILABLE', 'Data cuaca Synerra sedang tidak dapat diambil')
    return ok(weatherNear(Number(params.lat), Number(params.lon)))
  }],

  // ---- organization
  ['get', /^\/org\/members$/, () => ok(state.members)],
  ['put', /^\/org\/members\/([^/]+)$/, ({ match, body }) => {
    if (!isAdmin()) return forbidden()
    const m = state.members.find((x) => x._id === match[1])
    if (!m) return fail(404, 'NOT_FOUND', 'Anggota tidak ditemukan')
    Object.assign(m, body)
    return ok(m)
  }],
  ['delete', /^\/org\/members\/([^/]+)$/, ({ match }) => {
    const m = state.members.find((x) => x._id === match[1])
    if (m) m.is_active = false
    return ok(null)
  }],
  ['post', /^\/org\/members\/([^/]+)\/reset-password$/, () => ok({ temporary_password: 'Preview-Temp-1234' })],
  ['get', /^\/org\/invites$/, () => ok(state.invites)],
  ['post', /^\/org\/invites$/, ({ body }) => {
    const invite = { _id: uid('preview-invite'), email_or_username: body.email_or_username, role: body.role, expires_at: iso(daysFromNow(7)), expired: false }
    state.invites.push(invite)
    return ok({ _id: invite._id, link: `${location.origin}/accept-invite?token=preview-${invite._id}`, expires_at: invite.expires_at })
  }],
  ['delete', /^\/org\/invites\/([^/]+)$/, ({ match }) => {
    state.invites = state.invites.filter((i) => i._id !== match[1])
    return ok(null)
  }],
  ['get', /^\/org\/settings$/, () => ok({ _id: ORG.id, name: state.orgName, settings: state.orgSettings })],
  ['put', /^\/org\/settings$/, ({ body }) => {
    if (body?.name) state.orgName = body.name
    Object.assign(state.orgSettings, body?.settings ?? {})
    return ok(null)
  }],

  // ---- plans and credits
  ['get', /^\/billing\/summary$/, () => {
    const { plan: p, credits, pipeline } = accountSummary()
    return ok({ plan: p, credits, pipeline })
  }],
  ['get', /^\/billing\/plans$/, () => ok(PLANS.map((p) => ({ ...p, action: planAction(p) })))],
  ['get', /^\/billing\/topup$/, () => ok(TOPUP_CONFIG)],
  ['get', /^\/billing\/usage$/, ({ params }) => {
    const days = Number(params.days ?? 30)
    const rate = weights(state.profile.spec)[1] * stationsUsed() * 24
    return ok(Array.from({ length: days }, (_, i) => ({
      date: iso(daysFromNow(i - days + 1)).slice(0, 10),
      live: r3(rate * (0.85 + 0.15 * Math.sin(i))),
      workbench: i % 6 === 0 ? 45 : 0
    })))
  }],
  ['post', /^\/billing\/quote$/, ({ body }) => {
    if (knobs.role !== 'org_admin') return forbidden()
    const items: Quote['items'] = []
    const cur = plan()
    let creditsAfter: number | null = creditsLeft()
    const target = PLANS.find((p) => p.plan_id === body?.plan_id)
    if (body?.plan_id && (!target || !target.purchasable)) return fail(400, 'PLAN_NOT_PURCHASABLE', 'Plan ini tidak bisa dibeli langsung.')
    if (target) {
      const action = planAction(target)
      if (action === 'current' || action === 'unavailable') {
        return fail(400, 'NEXT_PERIOD_ALREADY_PAID', 'Periode berikutnya untuk paket ini sudah dibayar atau tidak tersedia.')
      }
      if (state.invoices.some((i) => i.status === 'pending' && i.items.some((x) => x.type === 'plan'))) {
        return fail(409, 'PLAN_INVOICE_PENDING', 'Masih ada invoice paket yang menunggu pembayaran.')
      }
      const listPrice = target.price_idr
      const discount = action === 'upgrade' && !cur.is_free ? Math.min(listPrice, Math.round(cur.price_idr * 0.4)) : 0
      const amount = Math.max(0, listPrice - discount)
      items.push({
        type: 'plan',
        plan_id: target.plan_id,
        name: target.name,
        action,
        list_price_idr: listPrice,
        discount_idr: discount,
        amount_idr: amount,
        monthly_credits: target.monthly_credits,
        period_start: iso(action === 'upgrade' ? new Date() : periodEnd),
        period_end: iso(action === 'upgrade' ? daysFromNow(30) : nextPeriodEnd)
      })
      creditsAfter = action === 'upgrade' ? target.monthly_credits + state.topup : null
    }
    const topup = Number(body?.topup_credits ?? 0)
    if (topup) {
      if (topup < TOPUP_CONFIG.step || topup > TOPUP_CONFIG.max || topup % TOPUP_CONFIG.step) {
        return fail(400, 'VALIDATION_ERROR', `Top-up dalam kelipatan ${TOPUP_CONFIG.step.toLocaleString('id-ID')} kredit.`)
      }
      const amount = (topup / TOPUP_CONFIG.step) * TOPUP_CONFIG.price_idr_per_step
      items.push({
        type: 'topup',
        credits: topup,
        amount_idr: amount,
        expires_at: iso(daysFromNow(TOPUP_CONFIG.validity_days))
      })
      creditsAfter = creditsAfter === null ? null : r3(creditsAfter + topup)
    }
    if (!items.length) return fail(400, 'VALIDATION_ERROR', 'Pilih plan atau jumlah top-up.')
    const quote: Quote = {
      quote_id: uid('preview-quote'),
      items,
      total_idr: items.reduce((a, i) => a + i.amount_idr, 0),
      credits_before: creditsLeft(),
      credits_after: creditsAfter,
      expires_at: iso(new Date(Date.now() + 15 * 60_000))
    }
    state.quotes.set(quote.quote_id, quote)
    return ok({ ...quote, sandbox: quote.total_idr > 0 ? 'unconfigured' : undefined })
  }],
  ['post', /^\/billing\/checkout$/, ({ body }) => {
    if (knobs.role !== 'org_admin') return forbidden()
    const quote = state.quotes.get(body?.quote_id)
    if (!quote) return fail(400, 'QUOTE_EXPIRED', 'Penawaran kedaluwarsa. Buat ulang.')
    const free = quote.total_idr === 0
    const invoice: Invoice = {
      _id: uid('preview-inv'), number: `INV-${new Date().getFullYear()}-${String(state.invoices.length + 1).padStart(6, '0')}`, org_id: ORG.id,
      items: quote.items, amount_idr: quote.total_idr, status: free ? 'paid' : 'pending', provider: 'manual', created_at: iso(new Date())
    }
    state.invoices.unshift(invoice)
    if (free) {
      const planItem = quote.items.find((i) => i.type === 'plan')
      if (planItem?.type === 'plan') {
        if (planItem.action === 'downgrade') state.pendingPlanId = planItem.plan_id
        else state.planId = planItem.plan_id
      }
    }
    return ok(invoice)
  }],
  ['get', /^\/billing\/invoices$/, () => ok(state.invoices)],
  ['post', /^\/billing\/invoices\/([^/]+)\/(pay|sync)$/, () =>
    fail(503, 'SANDBOX_DISABLED', 'Midtrans tidak terhubung di pratinjau.')],
  ['post', /^\/billing\/invoices\/([^/]+)\/mark$/, ({ match, body }) => {
    if (knobs.role !== 'superadmin') return forbidden()
    const invoice = state.invoices.find((i) => i._id === match[1])
    if (!invoice || invoice.status !== 'pending') return fail(400, 'INVOICE_NOT_PENDING', 'Invoice tidak dalam status pending.')
    invoice.status = body.status
    invoice.marked_at = iso(new Date())
    if (body.status === 'paid') {
      for (const item of invoice.items) {
        if (item.type === 'topup') state.topup += item.credits ?? 0
        if (item.type === 'plan' && item.plan_id) {
          if (item.action === 'renew') state.nextPlanPaid = true
          else if (item.action === 'downgrade') state.pendingPlanId = item.plan_id
          else state.planId = item.plan_id
        }
      }
    }
    return ok(null)
  }],
  ['get', /^\/billing\/notifications$/, () => ok(state.notifications)],
  ['post', /^\/billing\/notifications\/([^/]+)\/read$/, ({ match }) => {
    state.notifications = state.notifications.filter((n) => n._id !== match[1])
    return ok(null)
  }],

  // ---- pipeline
  ['get', /^\/pipeline\/catalog$/, () => ok({
    stages: Object.fromEntries(cfg.stages.map((stage) => [stage, Object.fromEntries(cfg.tiers.map((tier) => {
      const { weight, status } = row(stage, tier)
      const card = state.models.find((m) => m.stage === stage && m.tier === tier)
      return [tier, {
        weight, status, algorithm: cfg.params[stage][tier].algorithm, fields: cfg.fields[stage][tier],
        ...(status !== 'planned' ? { billing_weight: billingWeight(stage, tier) } : {}),
        ...(card ? { model_card: { model_id: card.model_id, version: card.version, metrics: card.metrics, benchmark_version: card.benchmark_version } } : {})
      }]
    }))])),
    presets: Object.entries(cfg.presets).map(([id, p]) => {
      const [weight, billed] = weights(presetSpec(id))
      return { id, name: p.name, tier: p.tier, default: !!p.default, weight_per_station_hour: weight, billing_weight: billed }
    }),
    tiers: cfg.tiers,
    max_tier: plan().max_tier,
    catalog_version: 1
  })],
  ['get', /^\/pipeline\/profile$/, () => ok(profileSummary())],
  ['post', /^\/pipeline\/compile$/, ({ body }) => {
    const result = compile(body?.stages, body?.context ?? 'live', body?.inputs)
    if (body?.context !== 'workbench' && stationsUsed() > plan().station_quota) {
      result.errors.push({ code: 'STATION_QUOTA_EXCEEDED', message: 'Jumlah stasiun aktif melebihi kuota plan.' })
      result.valid = false
    }
    return ok(result)
  }],
  ['post', /^\/pipeline\/estimate$/, ({ body }) => {
    const spec = normalize(body?.stages)
    const result = compile(spec, 'live')
    const blocking = result.errors.some((e) => e.code === 'TIER_PLANNED')
    const count = body?.station_count ?? stationsUsed()
    const [weight, billed] = blocking ? [0, 0] : weights(spec)
    const rate = billed * count
    const exhaust = exhaustDate(rate)
    const warnings = [...result.warnings]
    if (exhaust && new Date(exhaust) < periodEnd) warnings.push(issue('CREDITS_INSUFFICIENT'))
    return ok({
      ...result, warnings, lines: blocking ? [] : lines(spec), weight_per_station_hour: weight, billing_weight: billed,
      station_count: count, monthly_credits_estimate: rate * 720, credits_left: creditsLeft(),
      exhaust_date_estimate: exhaust, period_end: iso(periodEnd)
    })
  }],
  ['post', /^\/pipeline\/apply$/, ({ body }) => {
    if (!isAdmin()) return forbidden()
    const spec = body?.mode === 'default' ? presetSpec(body.preset) : normalize(body?.stages)
    const c = compile(spec, 'live')
    if (!c.valid) return fail(400, c.errors[0].code, c.errors[0].message)
    state.profile = { mode: body.mode, preset: body.mode === 'default' ? body.preset : null, version: state.profile.version + 1, spec }
    return ok(profileSummary())
  }],
  ['post', /^\/pipeline\/revert-default$/, () => {
    if (!isAdmin()) return forbidden()
    const preset = Object.keys(cfg.presets).find((k) => cfg.presets[k].default)!
    state.profile = { mode: 'default', preset, version: state.profile.version + 1, spec: presetSpec(preset) }
    return ok(profileSummary())
  }],

  // ---- stations of the organization (registered before the generic /station/:id routes)
  ['get', /^\/station\/catalog$/, ({ params }) => {
    const q = String(params.q ?? '').toLowerCase()
    const network = String(params.network ?? '')
    const list = state.catalog
      .filter((s) => (!q || `${s.code} ${s.name}`.toLowerCase().includes(q)) && (!network || s.network === network))
      .filter((s) => !s.owner_org_id || s.owner_org_id === ORG.id)
      .map((s) => ({ ...s, enabled: state.orgStations.has(s._id) }))
    const page = Number(params.page ?? 1)
    const limit = Number(params.limit ?? 50)
    return ok({ stations: list.slice((page - 1) * limit, page * limit), total: list.length })
  }],
  ['get', /^\/station\/org$/, () => ok(state.catalog.filter((s) => state.orgStations.has(s._id)).map((s, index) => ({
    ...s, enabled: true,
    ...(s.status === 'online' && {
      last_sample_at: new Date(Date.now() - (index + 2) * 1000).toISOString(),
      sample_age_sec: index + 2, sample_channel: s.channel.find((channel) => channel.endsWith('Z'))
    })
  })))],
  ['put', /^\/station\/org\/([^/]+)$/, ({ match, body }) => {
    if (!isAdmin()) return forbidden()
    if (body?.enabled && !state.orgStations.has(match[1]) && stationsUsed() >= plan().station_quota)
      return fail(400, 'STATION_QUOTA_EXCEEDED', 'Kuota stasiun plan sudah penuh.')
    if (body?.enabled) state.orgStations.add(match[1])
    else state.orgStations.delete(match[1])
    return ok({ used: stationsUsed() })
  }],
  ['post', /^\/station$/, ({ body }) => {
    if (!isAdmin()) return forbidden()
    if (state.catalog.some((s) => s.network === body.network && s.code === body.code))
      return fail(409, 'STATION_DUPLICATE', 'Stasiun dengan network dan kode ini sudah ada.')
    const station: CatalogStation = { _id: uid('preview-station'), location: '', channel: [], elevation: null, server_seedlink: null, server_fdsn: null, name: null, ...body, owner_org_id: ORG.id, status: 'unknown' }
    state.catalog.push(station)
    if (stationsUsed() < plan().station_quota) state.orgStations.add(station._id)
    return ok(station)
  }],
  ['put', /^\/station\/([^/]+)$/, ({ match, body }) => {
    const station = state.catalog.find((s) => s._id === match[1])
    if (!station) return fail(404, 'NOT_FOUND', 'Stasiun tidak ditemukan')
    if (!station.owner_org_id && knobs.role !== 'superadmin') return fail(403, 'STATION_NOT_OWNED', 'Stasiun katalog hanya bisa diubah superadmin.')
    Object.assign(station, body)
    return ok(station)
  }],
  ['delete', /^\/station\/([^/]+)$/, ({ match }) => {
    state.catalog = state.catalog.filter((s) => s._id !== match[1])
    state.orgStations.delete(match[1])
    return ok(null)
  }],
  ['post', /^\/station\/test-connection$/, ({ body }) => {
    const host = String(body?.server_seedlink ?? '')
    const reachable = !!host && !host.includes('offline')
    return ok({
      seedlink: reachable ? 'ok' : 'error', seedlink_message: reachable ? 'Stream ditemukan (preview)' : 'Tidak bisa terhubung (preview)',
      fdsn: body?.server_fdsn ? 'ok' : undefined, channels: reachable ? ['BHE', 'BHN', 'BHZ'] : []
    })
  }],
  ['post', /^\/station\/import\/preview$/, ({ body }) => {
    const rows = String(body?.content ?? '').split(/\r?\n/).map((l) => l.trim()).filter(Boolean)
    const header = rows.shift()?.split(',').map((h) => h.trim().toLowerCase()) ?? []
    const valid: CatalogStation[] = []
    const duplicates: Array<{ row: number; code: string; network: string }> = []
    const errors: Array<{ row: number; message: string }> = []
    rows.forEach((line, i) => {
      const rec = Object.fromEntries(line.split(',').map((v, j) => [header[j], v.trim()]))
      const lat = Number(rec.latitude)
      const lon = Number(rec.longitude)
      if (!rec.network || !rec.code || !Number.isFinite(lat) || !Number.isFinite(lon)) return errors.push({ row: i + 2, message: 'network, code, latitude, longitude wajib' })
      if (state.catalog.some((s) => s.network === rec.network && s.code === rec.code)) return duplicates.push({ row: i + 2, code: rec.code, network: rec.network })
      valid.push({ _id: uid('preview-import'), name: rec.name ?? null, code: rec.code, network: rec.network, location: rec.location ?? '', channel: (rec.channel ?? 'BHZ').split(/[;| ]/), latitude: lat, longitude: lon, elevation: Number(rec.elevation) || null, server_seedlink: rec.server_seedlink ?? null, server_fdsn: rec.server_fdsn ?? null, owner_org_id: ORG.id })
    })
    const preview_id = uid('preview-importset')
    state.importPreviews.set(preview_id, valid)
    return ok({ preview_id, valid, duplicates, errors })
  }],
  ['post', /^\/station\/import\/commit$/, ({ body }) => {
    const valid = state.importPreviews.get(body?.preview_id)
    if (!valid) return fail(400, 'IMPORT_EXPIRED', 'Pratinjau impor kedaluwarsa.')
    let enabled = 0
    for (const s of valid) {
      state.catalog.push(s)
      if (stationsUsed() >= plan().station_quota) continue
      state.orgStations.add(s._id)
      enabled++
    }
    state.importPreviews.delete(body.preview_id)
    return ok({ added: valid.length, enabled })
  }],

  // ---- Workbench
  ['post', /^\/runs\/upload$/, () => {
    if (!canWrite()) return forbidden()
    const id = uid('preview-upload')
    const picked = fixtures.stations.slice(0, 3)
    state.uploads.set(id, { stations: picked.map((s) => s._id), station_hours: 1.5, picks_csv: false, clusters_csv: false })
    const start = daysFromNow(-1)
    const end = new Date(start.getTime() + 30 * 60_000)
    return ok({
      upload_id: id,
      summary: {
        files: ['rekaman.mseed'],
        stations: picked.map((s) => ({ network: s.network, code: s.code, channels: s.channel, components: ['Z', 'N', 'E'], start: iso(start), end: iso(end) })),
        start: iso(start), end: iso(end), station_hours: 1.5, stations_csv: false, picks_csv: false, clusters_csv: false
      },
      unknown_stations: []
    })
  }],
  ['post', /^\/runs\/estimate$/, ({ body }) => ok({ runs: estimateRuns(body), credits_left: creditsLeft() })],
  ['post', /^\/runs$/, ({ body }) => {
    if (!canWrite()) return forbidden()
    if (exhausted()) return fail(402, 'CREDITS_EXHAUSTED', 'Kredit habis. Top-up atau upgrade plan untuk menjalankan Workbench.')
    const estimates = estimateRuns(body)
    const bad = estimates.find((e: any) => !e.valid)
    if (bad) return fail(400, bad.errors[0].code, bad.errors[0].message)
    const group = estimates.length > 1 ? uid('preview-group') : null
    const created: Run[] = estimates.map((e: any, i: number): Run => ({
      run_id: uid('preview-run'), label: body.label ?? null, status: 'queued', spec: normalize(body.specs[i]), compare_group_id: group,
      station_hours: e.station_hours, credits_reserved: e.credits, progress: {}, created_at: iso(new Date()), finished_at: null,
      source: { type: body.source_type, ...body.inputs }
    }))
    state.runs.unshift(...created)
    for (const run of created) {
      // queued → running → done, like the runner does
      setTimeout(() => Object.assign(run, { status: 'running', progress: { published: 40 } }), 1500)
      setTimeout(() => {
        Object.assign(run, { status: 'done', progress: { published: 100, traces: 9 }, credits_charged: run.credits_reserved, finished_at: iso(new Date()) })
        state.used = r3(state.used + run.credits_reserved)
      }, 5000)
    }
    return ok(created.map((r) => ({ run_id: r.run_id, status: r.status, credits: r.credits_reserved, compare_group_id: group })))
  }],
  ['get', /^\/runs$/, ({ params }) => ok(params.compare_group ? state.runs.filter((r) => r.compare_group_id === params.compare_group) : state.runs)],
  ['get', /^\/runs\/([^/]+)\/results$/, ({ match }) => {
    const run = state.runs.find((r) => r.run_id === match[1])
    return run ? ok(runResults(run)) : fail(404, 'NOT_FOUND', 'Run tidak ditemukan')
  }],
  ['get', /^\/runs\/([^/]+)\/waveform$/, ({ match }) => {
    const run = state.runs.find((r) => r.run_id === match[1])
    return run ? ok(runWaveform(run)) : fail(404, 'NOT_FOUND', 'Run tidak ditemukan')
  }],
  ['get', /^\/runs\/([^/]+)$/, ({ match }) => {
    const run = state.runs.find((r) => r.run_id === match[1])
    return run ? ok(run) : fail(404, 'NOT_FOUND', 'Run tidak ditemukan')
  }],
  ['delete', /^\/runs\/([^/]+)$/, ({ match }) => {
    state.runs = state.runs.filter((r) => r.run_id !== match[1])
    return ok(null)
  }],

  // ---- superadmin catalog
  ['get', /^\/admin\/orgs$/, () => ok(state.orgs)],
  ['post', /^\/admin\/orgs$/, ({ body }) => {
    const org = { _id: uid('preview-org'), name: body.name, slug: String(body.name).toLowerCase().replace(/\W+/g, '-'), status: 'active', plan_id: 'free', members: 0 }
    state.orgs.push(org)
    return ok({ _id: org._id })
  }],
  ['put', /^\/admin\/orgs\/([^/]+)$/, ({ match, body }) => {
    const org = state.orgs.find((o) => o._id === match[1])
    if (org) Object.assign(org, body)
    return ok(null)
  }],
  ['get', /^\/admin\/plans$/, () => ok([...PLANS.map((p) => ({ ...p, action: planAction(p), active: true })), { plan_id: 'topup', name: 'Top-up', price_idr: 0, monthly_credits: 0, station_quota: 0, max_tier: 'low', is_free: false, purchasable: false, action: 'unavailable', active: true, price_idr_per_10k: TOPUP_CONFIG.price_idr_per_step }])],
  ['put', /^\/admin\/plans\/([^/]+)$/, ({ match, body }) => {
    const p = PLANS.find((x) => x.plan_id === match[1])
    if (p) Object.assign(p, body)
    return ok(null)
  }],
  ['get', /^\/admin\/catalog$/, () => ok(catalogRows)],
  ['put', /^\/admin\/catalog\/([^/]+)\/([^/]+)$/, ({ match, body }) => {
    const r = row(match[1] as Stage, match[2] as Tier)
    if (body?.weight !== undefined) r.weight = Math.round(Number(body.weight))
    if (body?.status) r.status = body.status
    r.version++
    return ok(null)
  }],
  ['get', /^\/admin\/models$/, () => ok(state.models)],
  ['post', /^\/admin\/models$/, ({ body }) => {
    state.models.push({ _id: uid('preview-model'), status: 'preview', metrics: {}, ...body })
    return ok(null)
  }],
  ['get', /^\/admin\/alerts$/, () => ok(state.alerts)],
  ['put', /^\/admin\/alerts\/([^/]+)$/, ({ match }) => {
    state.alerts = state.alerts.filter((a) => a._id !== match[1])
    return ok(null)
  }],

  // ---- audit log: superadmin sees every organization, org_admin only its own
  ['get', /^\/admin\/audit\/verify$/, () => {
    if (knobs.role !== 'superadmin') return forbidden()
    return ok({ intact: true, broken_seq: null, entries: auditLog.length, checked_at: iso(new Date()) })
  }],
  ['get', /^\/admin\/audit$/, ({ params }) => {
    if (!isAdmin()) return forbidden()
    // pages of at most 10 here so "Muat lagi" has something to load
    const limit = Math.min(Number(params.limit ?? 50), 10)
    const before = params.before ? new Date(String(params.before)).getTime() : Infinity
    const rows = auditLog.filter((e) =>
      (knobs.role === 'superadmin' || e.org_id === ORG.id) &&
      (!params.action || e.action === params.action) &&
      new Date(e.at).getTime() < before)
    const items = rows.slice(0, limit)
    return ok({ items, next_before: rows.length > limit ? items[items.length - 1].at : null })
  }]
]
