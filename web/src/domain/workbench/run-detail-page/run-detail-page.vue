<script setup lang="ts">
import { deleteRun, getRun, getRunResults, getRuns, getRunWaveform } from '@src/api-service/platform'
import { PageHeader } from '@src/components/page-header'
import { TierBadges } from '@src/components/tier-badges'
import {
  ExecutionMeta,
  reasonLabel,
  Run,
  RunResults,
  RunTrace,
  Stage,
  STAGE_LABEL,
  STAGES,
  TIER_LABEL,
  WaveMarker
} from '@src/types/platform'
import { apiError, fmtCredits, fmtDate } from '@src/utils/platform'
import { formatDateTimeUTC, formatDateUTC, formatTimeUTC } from '@src/utils/string'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue3-toastify'

import { RunWaveform } from '../run-waveform'

// Results of a Workbench run, or of two runs side by side in compare mode (DESIGN §6.4).
// Every number is counted from the stored results; fields a tier did not compute stay empty,
// and a stage the configuration switched off says so instead of showing zero (PRD FR-R2).
const route = useRoute()
const router = useRouter()
const runs = ref<Run[]>([])
const results = ref<Record<string, RunResults>>({})
const traces = ref<RunTrace[]>([])
const station = ref('')
let timer: number | undefined

async function load() {
  const run = await getRun(String(route.params.id))
  runs.value = run.compare_group_id ? (await getRuns(run.compare_group_id)).reverse() : [run]
  for (const item of runs.value) {
    if (item.status === 'done' && !results.value[item.run_id]) results.value[item.run_id] = await getRunResults(item.run_id)
  }
  if (!traces.value.length && runs.value.some((r) => r.status !== 'queued')) {
    traces.value = await getRunWaveform(runs.value[0].run_id).catch(() => [])
    station.value = traces.value[0]?.station ?? ''
  }
  if (runs.value.some((r) => r.status === 'queued' || r.status === 'running')) timer = window.setTimeout(load, 3000)
}
onMounted(load)
onUnmounted(() => window.clearTimeout(timer))

const enabled = (run: Run, stage: Stage) => !!run.spec[stage]?.enabled
const mean = (values: unknown[]) => {
  const nums = values.filter((v): v is number => typeof v === 'number')
  return nums.length ? nums.reduce((a, b) => a + b, 0) / nums.length : null
}
const latency = (docs: Array<Record<string, any>>, stage: Stage) => mean(docs.map((d) => d.execution_meta?.latency_ms?.[stage]))

type Row = { label: string; stage: Stage; value: (r: RunResults) => number | null }
const ROWS: Row[] = [
  { label: 'Pick', stage: 'p_pick', value: (r) => r.pick.length },
  { label: 'Rata-rata confidence pick', stage: 'p_pick', value: (r) => mean(r.pick.map((p) => p.confidence)) },
  { label: 'Latensi P-Pick (ms)', stage: 'p_pick', value: (r) => latency(r.pick, 'p_pick') },
  { label: 'Arrival P', stage: 'phase_arrival', value: (r) => r.arrival.filter((a) => a.phase_type === 'P').length },
  { label: 'Arrival S', stage: 'phase_arrival', value: (r) => r.arrival.filter((a) => a.phase_type === 'S').length },
  { label: 'Latensi Phase Arrival (ms)', stage: 'phase_arrival', value: (r) => latency(r.arrival, 'phase_arrival') },
  { label: 'Cluster', stage: 'association', value: (r) => r.cluster.length },
  { label: 'Stasiun per cluster', stage: 'association', value: (r) => mean(r.cluster.map((c) => c.n_stations)) },
  { label: 'Latensi Association (ms)', stage: 'association', value: (r) => latency(r.cluster, 'association') },
  { label: 'Event', stage: 'locmag', value: (r) => r.event.length },
  { label: 'Magnitudo', stage: 'locmag', value: (r) => mean(r.event.map((e) => e.magnitudes?.[0]?.value)) },
  { label: 'Rata-rata ERH (km)', stage: 'locmag', value: (r) => mean(r.event.map((e) => e.erh_km)) },
  { label: 'Latensi LocMag (ms)', stage: 'locmag', value: (r) => latency(r.event, 'locmag') }
]

const metaOf = (id: string): ExecutionMeta | null => {
  const r = results.value[id]
  return (r?.event[0] ?? r?.cluster[0] ?? r?.arrival[0] ?? r?.pick[0])?.execution_meta ?? null
}
// tier fields no document of the run could compute, with the reason (PRD D10)
const unavailableFields = (id: string) => {
  const r = results.value[id]
  if (!r) return []
  const found = new Map<string, string>()
  for (const docs of [r.pick, r.arrival, r.cluster, r.event])
    for (const d of docs)
      for (const fields of Object.values(d.execution_meta?.unavailable ?? {}))
        for (const [field, reason] of Object.entries(fields as Record<string, string>)) found.set(field, reason)
  return [...found].sort()
}
const emptyStages = (run: Run) => Object.entries(run.progress.empty ?? {}) as Array<[Stage, string]>

// P/S markers on the waveform: arrivals when Phase Arrival ran, else the P picks
const markers = computed<WaveMarker[]>(() =>
  runs.value.flatMap((run, i) => {
    const r = results.value[run.run_id]
    if (!r) return []
    const rows: Array<Record<string, any>> = r.arrival.length ? r.arrival : r.pick.map((p) => ({ ...p, phase_type: 'P' }))
    return rows.filter((a) => a.station === station.value).map((a) => ({ time: a.timestamp, phase: a.phase_type, run: i }))
  })
)
const trace = computed(() => traces.value.find((t) => t.station === station.value))

async function remove(run: Run) {
  try {
    await deleteRun(run.run_id)
    toast.success('Run dihapus')
    router.push('/workbench')
  } catch (error) {
    toast.error(apiError(error, 'Run gagal dihapus'))
  }
}
const STATUS = { queued: ['Antre', 'badge-ghost'], running: ['Berjalan', 'badge-info'], done: ['Selesai', 'badge-success'], failed: ['Gagal', 'badge-error'] }
const runName = (i: number) => (runs.value.length > 1 ? `Run ${i === 0 ? 'A' : 'B'}` : 'Nilai')
const fmt = (value: number | null) => (value === null ? '—' : fmtCredits(Math.round(value * 100) / 100))
</script>

<template>
  <div class="app-page">
    <PageHeader
      :title="runs.length > 1 ? 'Perbandingan run' : runs[0]?.label || 'Hasil run'"
      :breadcrumbs="[{ label: 'Workbench', to: '/workbench' }, { label: runs[0]?.run_id ?? '…' }]" />

    <div class="grid gap-4" :class="runs.length > 1 ? 'md:grid-cols-2' : ''">
      <article v-for="(run, i) in runs" :key="run.run_id" class="app-card p-5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h2 class="font-semibold">{{ runs.length > 1 ? `Run ${i === 0 ? 'A' : 'B'}` : run.run_id }}</h2>
          <span class="badge badge-outline" :class="STATUS[run.status][1]">{{ STATUS[run.status][0] }}</span>
        </div>
        <ul v-if="!metaOf(run.run_id)" class="mt-2 flex flex-wrap gap-1 text-[11px]">
          <li v-for="stage in STAGES" :key="stage" class="app-chip" :class="{ 'opacity-50': !enabled(run, stage) }">
            {{ STAGE_LABEL[stage] }} · {{ enabled(run, stage) ? TIER_LABEL[run.spec[stage].tier!] : 'mati' }}
          </li>
        </ul>
        <dl class="app-dl mt-3">
          <div class="contents"><dt>Jam-stasiun</dt><dd class="font-mono tabular-nums">{{ fmtCredits(run.station_hours) }}</dd></div>
          <div class="contents"><dt>Kredit</dt><dd class="font-mono tabular-nums">{{ fmtCredits(run.credits_charged ?? run.credits_reserved) }}</dd></div>
          <div class="contents"><dt>Dibuat</dt><dd>{{ fmtDate(run.created_at, true) }}</dd></div>
        </dl>
        <progress v-if="run.status === 'running'" class="progress progress-primary mt-3 w-full" :value="run.progress.published ?? 0" max="100" />
        <p v-if="run.status === 'failed'" class="mt-3 text-sm text-error">{{ run.error }} — kredit dikembalikan otomatis.</p>
        <div v-if="metaOf(run.run_id)" class="mt-3"><TierBadges :meta="metaOf(run.run_id)" compact hide-skipped /></div>
        <ul v-if="metaOf(run.run_id)?.model_variants" class="mt-2 text-xs text-base-content/60">
          <li v-for="(engine, stage) in metaOf(run.run_id)!.model_variants" :key="stage">
            Mesin {{ STAGE_LABEL[stage as Stage] }}: <span class="font-mono">{{ engine }}</span>
          </li>
        </ul>
        <ul v-if="emptyStages(run).length" class="mt-2 space-y-0.5 text-xs text-base-content/70">
          <li v-for="[stage, reason] in emptyStages(run)" :key="stage">
            {{ STAGE_LABEL[stage] }} tidak menghasilkan data: {{ reasonLabel(reason) }}.
          </li>
        </ul>
        <p v-if="unavailableFields(run.run_id).length" class="mt-2 text-xs text-base-content/60">
          Tidak dihitung:
          {{ unavailableFields(run.run_id).map(([field, reason]) => `${field} (${reasonLabel(reason)})`).join(', ') }}.
        </p>
        <button v-if="run.status === 'done' || run.status === 'failed'" class="btn btn-ghost btn-xs mt-3 text-error" @click="remove(run)">Hapus run</button>
      </article>
    </div>

    <section v-if="runs.some((r) => results[r.run_id])" class="app-card mt-6 overflow-x-auto">
      <table class="app-table w-full">
        <thead>
          <tr><th>Fase</th><th>Metrik</th><th v-for="(run, i) in runs" :key="run.run_id" class="text-right">{{ runName(i) }}</th></tr>
        </thead>
        <tbody>
          <tr v-for="row in ROWS" :key="row.label">
            <td class="text-xs text-base-content/60">{{ STAGE_LABEL[row.stage] }}</td>
            <td>{{ row.label }}</td>
            <td v-for="run in runs" :key="run.run_id" class="text-right font-mono tabular-nums">
              <span v-if="!enabled(run, row.stage)" class="font-sans text-xs text-base-content/50" title="Fase ini dimatikan di konfigurasi run">fase mati</span>
              <template v-else-if="results[run.run_id]">{{ fmt(row.value(results[run.run_id])) }}</template>
              <template v-else>…</template>
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <section v-if="traces.length" class="app-card mt-4 p-5">
      <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
        <h2 class="font-semibold">Rekaman & waktu tiba</h2>
        <select v-model="station" class="select select-bordered select-sm" aria-label="Stasiun">
          <option v-for="t in traces" :key="t.station" :value="t.station">{{ t.station }}</option>
        </select>
      </div>
      <RunWaveform v-if="trace" :trace="trace" :markers="markers" />
    </section>

    <section v-for="(run, i) in runs.filter((r) => results[r.run_id])" :key="`res-${run.run_id}`" class="mt-4 space-y-4">
      <div v-if="!enabled(run, 'locmag')" class="app-card px-5 py-4 text-sm text-base-content/60">
        {{ runs.length > 1 ? `Run ${i === 0 ? 'A' : 'B'}: ` : '' }}LocMag tidak aktif di konfigurasi ini, jadi tidak ada event. Hasil berhenti di
        {{ enabled(run, 'association') ? 'cluster' : enabled(run, 'phase_arrival') ? 'arrival' : 'pick' }}.
      </div>
      <div v-else-if="results[run.run_id].event.length" class="app-card overflow-x-auto">
        <div class="border-b border-base-300 px-5 py-3 font-semibold">Event {{ runs.length > 1 ? `run ${i === 0 ? 'A' : 'B'}` : '' }}</div>
        <table class="app-table w-full">
          <thead><tr><th>Waktu asal</th><th>Lintang, bujur</th><th class="text-right">Kedalaman</th><th class="text-right">Mag</th><th>Ketidakpastian</th><th>Sumber arrival</th><th>Tier</th></tr></thead>
          <tbody>
            <tr v-for="event in results[run.run_id].event" :key="event._id">
              <td class="text-xs">{{ formatDateTimeUTC(event.origin_time ?? event.created_at) }}</td>
              <td class="font-mono text-xs tabular-nums">{{ event.latitude?.toFixed(3) }}, {{ event.longitude?.toFixed(3) }}</td>
              <td class="text-right font-mono tabular-nums">
                {{ event.depth?.toFixed(1) }} km <span v-if="event.depth_fixed" class="badge badge-ghost badge-xs">tetap</span>
              </td>
              <td class="text-right font-mono tabular-nums">
                {{ event.magnitudes?.[0] ? `${event.magnitudes[0].type} ${event.magnitudes[0].value}` : '—' }}
                <span v-if="event.magnitudes?.[0]?.uncertainty !== undefined" class="text-xs text-base-content/60">± {{ event.magnitudes[0].uncertainty }}</span>
              </td>
              <td class="text-xs">
                <span v-if="event.erh_km !== undefined">ERH {{ event.erh_km }} km · ERZ {{ event.erz_km }} km</span>
                <span v-if="event.error_ellipse"> · elips {{ event.error_ellipse.major_km }}×{{ event.error_ellipse.minor_km }} km</span>
              </td>
              <td class="text-xs">{{ event.arrival_source === 'p_pick' ? 'P dari P-Pick' : 'Phase Arrival' }}</td>
              <td><TierBadges :meta="event.execution_meta" compact hide-skipped /></td>
            </tr>
          </tbody>
        </table>
      </div>

      <div v-if="results[run.run_id].pick.length" class="app-card overflow-x-auto">
        <div class="border-b border-base-300 px-5 py-3 font-semibold">Pick & arrival {{ runs.length > 1 ? `run ${i === 0 ? 'A' : 'B'}` : '' }}</div>
        <table class="app-table w-full">
          <thead><tr><th>Stasiun</th><th>Pick P (UTC)</th><th class="text-right">Confidence</th><th>Kualitas</th><th>Arrival (UTC)</th></tr></thead>
          <tbody>
            <tr v-for="pick in results[run.run_id].pick" :key="pick._id">
              <td class="font-mono text-xs">{{ pick.station ?? '—' }}</td>
              <td class="font-mono text-xs tabular-nums">{{ formatDateUTC(pick.timestamp) }} {{ formatTimeUTC(pick.timestamp, true) }}</td>
              <td class="text-right font-mono tabular-nums">{{ pick.confidence ?? '—' }}</td>
              <td>{{ pick.pick_quality ?? '—' }}</td>
              <td class="text-xs">
                <template v-if="!enabled(run, 'phase_arrival')"><span class="text-base-content/50">Phase Arrival mati</span></template>
                <template v-else>
                  <span v-for="a in results[run.run_id].arrival.filter((x) => x.pick_source_id === pick._id)" :key="a._id" class="mr-2">
                    {{ a.phase_type }} {{ formatTimeUTC(a.timestamp, true) }}
                  </span>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </div>
</template>
