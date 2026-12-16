// Organizations, plans, credits, pipelines and Workbench runs (docs/DESIGN.md §3-§4).
import { User } from './user'

export type Role = 'superadmin' | 'org_admin' | 'operator' | 'viewer'
export type Stage = 'p_pick' | 'phase_arrival' | 'association' | 'locmag'
export type Tier = 'low' | 'medium' | 'high' | 'extra_high'
export type TierStatus = 'available' | 'preview' | 'planned'

export const STAGES: Stage[] = ['p_pick', 'phase_arrival', 'association', 'locmag']
export const TIERS: Tier[] = ['low', 'medium', 'high', 'extra_high']

export const STAGE_LABEL: Record<Stage, string> = {
  p_pick: 'P-Pick',
  phase_arrival: 'Phase Arrival',
  association: 'Association',
  locmag: 'LocMag'
}

/** Why a stage or a tier field produced nothing (execution_meta.unavailable, run progress.empty; PRD D10). */
export const REASON_LABEL: Record<string, string> = {
  no_window: 'tidak ada waveform di sekitar pick',
  short_window: 'waveform di sekitar pick terlalu pendek',
  no_horizontal: 'butuh komponen horizontal (N/E)',
  p_from_pick: 'waktu P diambil dari P-Pick',
  s_single_band: 'S hanya terdeteksi di satu pita frekuensi',
  min_stations: 'butuh data dari minimal 3 stasiun',
  not_computed: 'tidak dihasilkan oleh mesin tier ini',
  no_pick: 'tidak ada sinyal yang melewati ambang deteksi tier ini',
  no_arrival: 'waktu tiba tidak dapat ditentukan',
  no_cluster: 'pick tidak membentuk event (waktu/jarak tidak konsisten)',
  no_event: 'lokasi tidak dapat dihitung'
}

export const reasonLabel = (code: string) => REASON_LABEL[code] ?? code

export const STAGE_DESCRIPTION: Record<Stage, string> = {
  p_pick: 'Mendeteksi kedatangan gelombang P di tiap stasiun',
  phase_arrival: 'Menentukan waktu tiba P dan S yang presisi',
  association: 'Mengelompokkan pick lintas stasiun menjadi kandidat gempa',
  locmag: 'Menghitung episenter, kedalaman, dan magnitudo'
}

export const TIER_LABEL: Record<Tier, string> = { low: 'Low', medium: 'Medium', high: 'High', extra_high: 'Extra High' }

export interface StageEntry {
  enabled: boolean
  tier?: Tier
}
export type PipelineSpec = Record<Stage, StageEntry>

export interface PlanSummary {
  id: string
  name: string
  price_idr: number
  max_tier: Tier
  station_quota: number
  stations_used: number
  period_start: string
  period_end: string
  pending_plan_id: string | null
  status: string
  auto_renew: boolean
  can_renew: boolean
  next_plan: { id: string; name: string; paid: boolean }
}

export interface CreditSummary {
  monthly: number
  topup: number
  used: number
  left: number
  plan_left: number
  accrued: number
  available: number
  lasts_period: boolean
  used_pct: number
  rate_per_hour: number
  exhaust_date_estimate: string | null
  exhausted: boolean
}

export interface PipelineSummary {
  mode: 'default' | 'custom'
  preset: string | null
  version: number
  spec: PipelineSpec
  tiers: Partial<Record<Stage, Tier>>
  weight_per_station_hour: number
  billing_weight: number
  draft_spec: PipelineSpec | null
}

export interface Profile extends User {
  org_id?: string
  must_change_password?: boolean
  email?: string
  org: { id: string; name: string; slug: string } | null
  plan: PlanSummary | null
  credits: CreditSummary | null
  pipeline: PipelineSummary | null
}

export interface ModelCard {
  model_id: string
  version: string
  metrics: Record<string, number>
  benchmark_version?: string
}

export interface CatalogTier {
  weight: number
  status: TierStatus
  billing_weight?: number
  model_card?: ModelCard
  /** Trained model registered for this tier; absent = builtin algorithm (DESIGN §5.4). */
  model?: string
  /** Builtin algorithm of the tier (DESIGN §5.2). */
  algorithm?: string
  /** Extra result fields this tier reports. */
  fields?: string[]
}

export interface PresetRow {
  id: string
  name: string
  tier: Tier
  default: boolean
  weight_per_station_hour: number
  billing_weight: number
}

export interface PipelineCatalog {
  stages: Record<Stage, Record<Tier, CatalogTier>>
  presets: PresetRow[]
  tiers: Tier[]
  max_tier: Tier | null
  catalog_version: number
}

export interface Issue {
  code: string
  message: string
  stage?: Stage
}

export interface CompileResult {
  valid: boolean
  errors: Issue[]
  warnings: Issue[]
  spec_hash: string
  tier_status: Partial<Record<Stage, TierStatus>>
}

export interface EstimateLine {
  stage: Stage
  enabled: boolean
  tier?: Tier
  status?: TierStatus
  weight: number
  billing_weight: number
}

export interface PipelineEstimate extends CompileResult {
  lines: EstimateLine[]
  weight_per_station_hour: number
  billing_weight: number
  station_count: number
  monthly_credits_estimate: number
  credits_left: number
  exhaust_date_estimate: string | null
  period_end: string | null
}

export type PlanAction = 'current' | 'renew' | 'upgrade' | 'downgrade' | 'unavailable'

export interface Plan {
  plan_id: string
  name: string
  price_idr: number
  monthly_credits: number
  station_quota: number
  max_tier: Tier
  is_free: boolean
  purchasable: boolean
  contact_only?: boolean
  action: PlanAction
}

export interface TopupConfig {
  price_idr_per_step: number
  step: number
  packages: number[]
  max: number
  validity_days: number
}

export interface QuotePlanItem {
  type: 'plan'
  plan_id: string
  name: string
  action: 'renew' | 'upgrade' | 'downgrade'
  list_price_idr: number
  discount_idr: number
  amount_idr: number
  monthly_credits: number
  period_start: string
  period_end: string
}

export interface QuoteTopupItem {
  type: 'topup'
  credits: number
  amount_idr: number
  expires_at: string
}

export type QuoteItem = QuotePlanItem | QuoteTopupItem

export interface Quote {
  sandbox?: 'ready' | 'unconfigured'
  quote_id: string
  items: QuoteItem[]
  total_idr: number
  credits_before: number
  credits_after: number | null
  expires_at: string
}

export interface InvoiceItem {
  type: 'plan' | 'topup'
  name?: string
  plan_id?: string
  action?: 'renew' | 'upgrade' | 'downgrade'
  list_price_idr?: number
  discount_idr?: number
  credits?: number
  monthly_credits?: number
  period_start?: string
  period_end?: string
  expires_at?: string
  amount_idr: number
}

export interface Invoice {
  _id: string
  number: string
  org_id: string
  items: InvoiceItem[]
  amount_idr: number
  status: 'pending' | 'paid' | 'void'
  provider: string
  created_at: string
  /** When superadmin marked it paid or void. */
  marked_at?: string
}

/** One row of the audit log (GET /admin/audit). */
export interface AuditEntry {
  _id: string
  at: string
  actor_id: string | null
  actor_username: string | null
  org_id: string | null
  action: string
  object_type: string | null
  object_id: string | null
  ip: string | null
  result: 'success' | 'failure'
  detail?: Record<string, unknown> | null
  seq: number
  prev_hash: string | null
  hash: string
}

export interface AuditChainCheck {
  intact: boolean
  broken_seq: number | null
  entries: number
  checked_at: string
}

export interface UsagePoint {
  date: string
  live: number
  workbench: number
}

export interface NotificationItem {
  _id: string
  type: 'credits_80' | 'credits_100' | 'fallback_on' | 'fallback_off'
  at: string
}

export interface Member {
  _id: string
  username: string
  email?: string | null
  role: Role
  region?: string
  is_active: boolean
  must_change_password: boolean
}

export interface Invite {
  _id: string
  email_or_username: string
  role: Role
  expires_at: string
  expired: boolean
}

export interface OrgSettings {
  _id: string
  name: string
  settings: { workbench_max_credits_per_run?: number; fallback_station_ids?: string[] }
}

export interface CatalogStation {
  _id: string
  name: string | null
  code: string
  network: string
  location: string | null
  channel: string[]
  latitude: number
  longitude: number
  elevation: number | null
  server_seedlink: string | null
  server_fdsn: string | null
  owner_org_id: string | null
  enabled?: boolean
  status?: 'online' | 'late' | 'offline' | 'unknown'
  last_sample_at?: string
  sample_channel?: string
  sample_age_sec?: number
}

export interface ImportPreview {
  preview_id: string
  valid: CatalogStation[]
  duplicates: Array<{ row: number; code: string; network: string }>
  errors: Array<{ row: number; message: string }>
}

export interface UploadSummary {
  files: string[]
  stations: Array<{ network: string; code: string; channels: string[]; components: string[]; start: string; end: string }>
  start: string
  end: string
  station_hours: number
  stations_csv: boolean
  picks_csv: boolean
  clusters_csv: boolean
}

export interface RunEstimate extends CompileResult {
  station_hours: number
  credits: number
}

export type RunStatus = 'queued' | 'running' | 'done' | 'failed'

export interface Run {
  run_id: string
  label?: string | null
  status: RunStatus
  spec: PipelineSpec
  compare_group_id: string | null
  station_hours: number
  credits_reserved: number
  credits_charged?: number
  progress: {
    published?: number
    traces?: number
    counts?: Record<string, number>
    /** Why an enabled stage produced nothing (reason codes, see REASON_LABEL). */
    empty?: Partial<Record<Stage, string>>
  }
  error?: string
  created_at: string
  finished_at: string | null
  source: { type: 'upload' | 'fdsn' | 'snapshot'; upload_id?: string; start?: string; end?: string; minutes?: number }
}

export interface ExecutionMeta {
  source: 'live' | 'sandbox'
  lane_id?: string
  run_id?: string | null
  mode?: string
  preset?: string | null
  stages_executed: Stage[]
  stages_skipped: Stage[]
  tiers: Partial<Record<Stage, Tier>>
  tier_status: Partial<Record<Stage, TierStatus>>
  degraded: { reason: string } | null
  model_variants?: Partial<Record<Stage, string>>
  // Tier fields this result could not compute, with a reason code per field (PRD D10)
  unavailable?: Partial<Record<Stage, Record<string, string>>>
  latency_ms?: Partial<Record<Stage, number>>
}

/** A P or S time on the run waveform; `run` 0 = A, 1 = B. */
export interface WaveMarker {
  time: string
  phase: 'P' | 'S'
  run: number
}

export interface RunTrace {
  station: string
  components: Partial<Record<'Z' | 'N' | 'E', { start: string; delta: number; data: number[] }>>
}

export interface RunResults {
  pick: Array<Record<string, any>>
  arrival: Array<Record<string, any>>
  cluster: Array<Record<string, any>>
  event: Array<Record<string, any>>
}

export interface AdminPlan extends Plan {
  active: boolean
  price_idr_per_10k?: number
}

export interface CatalogRow {
  stage: Stage
  tier: Tier
  weight: number
  status: TierStatus
  version: number
}

export interface AdminOrg {
  _id: string
  name: string
  slug: string
  status: 'active' | 'frozen'
  plan_id: string | null
  members: number
}

export interface AlertItem {
  _id: string
  type: string
  at: string
  [key: string]: unknown
}

// ---- partner platform (Synerra, DESIGN §4.9)
export interface PlatformConfig {
  /** Synerra base URL; null hides the link and the weather card */
  synerra_url: string | null
}

export interface WeatherObservation {
  time?: string | null
  temperature?: number | null
  humidity?: number | null
  wind_speed?: number | null
  wind_direction?: number | null
  rainfall_last_hour?: number | null
}

/** One forecast hour; only the outputs Synerra's active models produce are present. */
export interface WeatherForecastHour {
  lead_hour?: number
  interval_start?: string | null
  interval_end?: string | null
  rainfall?: number | null
  /** fraction 0–1 */
  rain_probability?: number | null
  temperature?: number | null
}

export interface WeatherStation {
  id: string
  name: string
  distance_km: number
  observation: WeatherObservation | null
  forecast_status?: string | null
  forecast?: WeatherForecastHour[] | null
}

export interface WeatherNowcast {
  slot: string
  items: { lead_minutes: number; rain_mm_h: number }[]
}

/** GET /weather/near: Synerra's weather around a point; each part null when absent there. */
export interface WeatherNear {
  query: { lat: number; lon: number } | null
  station: WeatherStation | null
  nowcast: WeatherNowcast | null
  url: string | null
}
