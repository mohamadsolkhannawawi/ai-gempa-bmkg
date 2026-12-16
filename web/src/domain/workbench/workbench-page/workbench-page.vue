<script setup lang="ts">
import {
  createRuns,
  estimateRuns,
  getOrgStations,
  getPipelineCatalog,
  getRuns,
  RunSource,
  uploadRunFile
} from '@src/api-service/platform'
import { EmptyState } from '@src/components/empty-state'
import { PageHeader } from '@src/components/page-header'
import useGetProfile from '@src/hooks/use-get-profile'
import { CatalogStation, PipelineCatalog, PipelineSpec, Run, RunEstimate, UploadSummary } from '@src/types/platform'
import { apiError, fmtCredits, fmtDate, STATION_STATUS_CLASS, STATION_STATUS_LABEL } from '@src/utils/platform'
import { useDebounceFn } from '@vueuse/core'
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue3-toastify'

import { SpecPicker } from '../spec-picker'

// Data Workbench (DESIGN §6.4): process your own data (upload, FDSN time window, live snapshot)
// with a chosen pipeline, or two pipelines side by side. Credits are estimated by the API.
const router = useRouter()
const { data: profile } = useGetProfile()
const catalog = ref<PipelineCatalog | null>(null)
const stations = ref<CatalogStation[]>([])
const stationsState = ref<'loading' | 'ready' | 'error'>('loading')
const runs = ref<Run[]>([])

const source = ref<'upload' | 'fdsn' | 'snapshot'>('upload')
const uploading = ref(false)
const upload = ref<{ upload_id: string; summary: UploadSummary; unknown_stations: string[] } | null>(null)
const selectedStations = ref<string[]>([])
const start = ref('')
const end = ref('')
const server = ref<'local' | 'station'>('local')
const minutes = ref(10)
const label = ref('')

const specA = ref<PipelineSpec | null>(null)
const specB = ref<PipelineSpec | null>(null)
const compare = ref(false)
const estimates = ref<RunEstimate[]>([])
const creditsLeft = ref<number | null>(null)
const estimateError = ref('')
const estimating = ref(false)
const running = ref(false)

async function loadStations() {
  stationsState.value = 'loading'
  try {
    stations.value = await getOrgStations()
    stationsState.value = 'ready'
  } catch {
    stationsState.value = 'error'
  }
}
onMounted(async () => {
  loadStations()
  ;[catalog.value, runs.value] = await Promise.all([getPipelineCatalog(), getRuns()])
})

// ---- station picker (FDSN & Snapshot)
const MAX_STATIONS = 50 // POST /runs rejects more
const search = ref('')
const nearestCount = ref(4)
const radiusKm = ref(0)
const selectedHeading = ref<HTMLElement | null>(null)

const stationCode = (s: CatalogStation) => `${s.network}.${s.code}`
const stationById = computed(() => new Map(stations.value.map((s) => [s._id, s])))
// In selection order: the first one is the reference point for distances
const selectedRows = computed(() => selectedStations.value.flatMap((id) => stationById.value.get(id) ?? []))
// The runner skips a station without its own server but its hours are still charged, so block it here
const needsOwnServer = computed(() => source.value === 'fdsn' && server.value === 'station')
const lacksServer = (s: CatalogStation) => needsOwnServer.value && !s.server_fdsn?.trim()
const selectedWithoutServer = computed(() => selectedRows.value.filter(lacksServer))

const filteredStations = computed(() => {
  const words = search.value.toLowerCase().split(/\s+/).filter(Boolean)
  return stations.value.filter((s) => {
    const text = [stationCode(s), s.name, ...(s.channel ?? [])].join(' ').toLowerCase()
    return words.every((word) => text.includes(word))
  })
})

const hasPosition = (s: CatalogStation) => Number.isFinite(s.latitude) && Number.isFinite(s.longitude)
function distanceKm(a: CatalogStation, b: CatalogStation) {
  const rad = Math.PI / 180
  const h =
    Math.sin(((b.latitude - a.latitude) * rad) / 2) ** 2 +
    Math.cos(a.latitude * rad) * Math.cos(b.latitude * rad) * Math.sin(((b.longitude - a.longitude) * rad) / 2) ** 2
  return 2 * 6371 * Math.asin(Math.min(1, Math.sqrt(h)))
}
const distances = computed(() => {
  const origin = selectedRows.value[0]
  if (!origin || !hasPosition(origin)) return new Map<string, number>()
  return new Map(stations.value.filter(hasPosition).map((s) => [s._id, distanceKm(origin, s)]))
})
// A snapshot needs recent data, so stations that are offline now are not suggested for it
const nearest = computed(() =>
  stations.value
    .filter(
      (s) =>
        distances.value.has(s._id) &&
        (!radiusKm.value || distances.value.get(s._id)! <= radiusKm.value) &&
        !selectedStations.value.includes(s._id) &&
        s.enabled !== false &&
        !lacksServer(s) &&
        !(source.value === 'snapshot' && s.status === 'offline')
    )
    .sort((a, b) => distances.value.get(a._id)! - distances.value.get(b._id)!)
    .slice(0, Math.min(nearestCount.value, MAX_STATIONS - selectedStations.value.length))
)

function toggleStation(id: string) {
  if (selectedStations.value.includes(id)) selectedStations.value = selectedStations.value.filter((s) => s !== id)
  else if (selectedStations.value.length < MAX_STATIONS) selectedStations.value = [...selectedStations.value, id]
}
function addNearest() {
  selectedStations.value = [...selectedStations.value, ...nearest.value.map((s) => s._id)]
}
// The pressed button disappears, so keep keyboard focus in the picker
async function removeStations(ids: string[]) {
  selectedStations.value = selectedStations.value.filter((id) => !ids.includes(id))
  await nextTick()
  selectedHeading.value?.focus()
}

const runSource = computed<RunSource | null>(() => {
  if (source.value === 'upload') return upload.value ? { source_type: 'upload', inputs: { upload_id: upload.value.upload_id } } : null
  if (!selectedStations.value.length || selectedWithoutServer.value.length) return null
  if (source.value === 'fdsn') {
    if (!start.value || !end.value) return null
    return {
      source_type: 'fdsn',
      // datetime-local has no zone; the labels say UTC, so read the value as UTC
      inputs: { stations: selectedStations.value, start: `${start.value}:00Z`, end: `${end.value}:00Z`, server: server.value }
    }
  }
  return { source_type: 'snapshot', inputs: { stations: selectedStations.value, minutes: minutes.value } }
})
const specs = computed(() => [specA.value, ...(compare.value ? [specB.value] : [])].filter(Boolean) as PipelineSpec[])

// Every change makes the shown estimate invalid at once; only the newest request may fill it again
let estimateRequest = 0
const refreshEstimate = useDebounceFn(async () => {
  if (!runSource.value || !specs.value.length) return
  const request = estimateRequest
  try {
    const result = await estimateRuns(runSource.value, specs.value)
    if (request !== estimateRequest) return
    estimates.value = result.runs
    creditsLeft.value = result.credits_left
  } catch (error) {
    if (request !== estimateRequest) return
    estimateError.value = apiError(error, 'Estimasi gagal')
  }
  estimating.value = false
}, 400)
watch(
  [runSource, specs],
  () => {
    estimateRequest++
    estimates.value = []
    estimateError.value = ''
    estimating.value = !!runSource.value && specs.value.length > 0
    refreshEstimate()
  },
  { deep: true, flush: 'sync' }
)

const canRun = computed(
  () =>
    !!runSource.value &&
    !estimating.value &&
    estimates.value.length === specs.value.length &&
    estimates.value.every((e) => e.valid) &&
    !profile.value?.credits?.exhausted &&
    !(upload.value?.unknown_stations.length && source.value === 'upload')
)

async function onFile(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return
  uploading.value = true
  try {
    upload.value = await uploadRunFile(file)
  } catch (error) {
    toast.error(apiError(error, 'File ditolak'))
  } finally {
    uploading.value = false
  }
}

async function run() {
  if (!runSource.value) return
  running.value = true
  try {
    const created = await createRuns(runSource.value, specs.value, label.value || undefined)
    toast.success(created.length > 1 ? 'Dua run dibuat untuk dibandingkan' : 'Run dibuat')
    router.push(`/workbench/runs/${created[0].run_id}`)
  } catch (error) {
    toast.error(apiError(error, 'Run gagal dibuat'))
  } finally {
    running.value = false
  }
}

const STATUS = { queued: ['Antre', 'badge-ghost'], running: ['Berjalan', 'badge-info'], done: ['Selesai', 'badge-success'], failed: ['Gagal', 'badge-error'] }
</script>

<template>
  <div class="app-page">
    <PageHeader title="Data Workbench" description="Olah rekaman sendiri dengan pipeline pilihan. Hasilnya terpisah dari katalog live." />

    <div class="grid gap-6 lg:grid-cols-[380px_1fr]">
      <section class="app-card h-fit space-y-4 p-5">
        <div class="app-segmented" role="tablist" aria-label="Sumber data">
          <button
v-for="(text, key) in { upload: 'Upload', fdsn: 'FDSN', snapshot: 'Snapshot' }" :key="key" role="tab"
            class="app-segment" :class="{ 'app-segment-active': source === key }" :aria-selected="source === key" @click="source = key">{{ text }}</button>
        </div>

        <template v-if="source === 'upload'">
          <label class="flex cursor-pointer flex-col items-center gap-1 rounded-box border border-dashed border-base-300 px-4 py-6 text-center hover:bg-base-200/60">
            <v-icon name="ri-upload-cloud-line" scale="1.4" class="text-base-content/50" />
            <span class="text-sm font-medium">{{ uploading ? 'Mengunggah…' : 'Pilih .mseed, .sac, atau .zip' }}</span>
            <span class="text-xs text-base-content/60">Maks. 200 MB · 30 detik–24 jam · zip boleh berisi stations.csv, picks.csv, clusters.csv</span>
            <input type="file" class="hidden" accept=".mseed,.miniseed,.sac,.zip" :disabled="uploading" @change="onFile" />
          </label>
          <div v-if="upload" class="app-card-muted space-y-1 p-3 text-sm">
            <div><span class="font-mono tabular-nums">{{ upload.summary.stations.length }}</span> stasiun · <span class="font-mono tabular-nums">{{ fmtCredits(upload.summary.station_hours) }}</span> jam-stasiun</div>
            <div class="text-xs text-base-content/60">{{ fmtDate(upload.summary.start, true) }} – {{ fmtDate(upload.summary.end, true) }}</div>
            <div class="flex flex-wrap gap-1">
              <span v-for="s in upload.summary.stations" :key="s.code" class="app-chip text-[11px]">{{ s.network }}.{{ s.code }} {{ s.components.join('') }}</span>
            </div>
            <p v-if="upload.unknown_stations.length" class="text-error">
              Stasiun belum dikenal: {{ upload.unknown_stations.join(', ') }}. Tambahkan di Pengaturan → Stasiun atau sertakan stations.csv.
            </p>
          </div>
        </template>

        <template v-else>
          <fieldset class="min-w-0 space-y-2">
            <legend class="mb-1 text-sm font-medium">Stasiun</legend>
            <div class="flex items-center justify-between gap-2">
              <p ref="selectedHeading" tabindex="-1" role="status" class="text-xs text-base-content/70 outline-none">
                <span class="font-mono tabular-nums">{{ selectedStations.length }}</span> dipilih (maks. {{ MAX_STATIONS }})
              </p>
              <button v-if="selectedStations.length" type="button" class="btn btn-ghost btn-sm" @click="removeStations([...selectedStations])">
                Hapus semua
              </button>
            </div>
            <ul v-if="selectedRows.length" class="flex max-h-32 flex-wrap gap-1.5 overflow-y-auto" aria-label="Stasiun terpilih">
              <li v-for="s in selectedRows" :key="s._id">
                <button
                  type="button"
                  class="app-chip min-h-9"
                  :class="{ 'border-error text-error': lacksServer(s) }"
                  :aria-label="`Hapus ${stationCode(s)} dari pilihan`"
                  @click="removeStations([s._id])">
                  {{ stationCode(s) }} <v-icon name="md-close" scale="0.7" aria-hidden="true" />
                </button>
              </li>
            </ul>
            <div v-if="selectedWithoutServer.length" role="alert" class="space-y-1 text-sm text-error">
              <p>Tidak punya server FDSN sendiri: {{ selectedWithoutServer.map(stationCode).join(', ') }}. Hapus dari pilihan atau pakai Arsip Seisra.</p>
              <button type="button" class="btn btn-outline btn-error btn-sm" @click="removeStations(selectedWithoutServer.map((s) => s._id))">
                Hapus yang tanpa server
              </button>
            </div>

            <input
              v-model="search"
              type="search"
              class="input input-bordered h-11 w-full text-sm"
              placeholder="Cari kode, nama, jaringan, atau kanal"
              aria-label="Cari stasiun menurut kode, nama, jaringan, atau kanal" />
            <p v-if="stationsState === 'loading'" class="py-4 text-center text-sm text-base-content/60">Memuat stasiun…</p>
            <div v-else-if="stationsState === 'error'" role="alert" class="flex items-center justify-between gap-2 text-sm text-error">
              Daftar stasiun gagal dimuat.
              <button type="button" class="btn btn-ghost btn-sm" @click="loadStations">Coba lagi</button>
            </div>
            <p v-else-if="!filteredStations.length" class="py-4 text-center text-sm text-base-content/60">
              {{ stations.length ? 'Tidak ada stasiun yang cocok.' : 'Organisasi belum punya stasiun. Tambahkan di Pengaturan → Stasiun.' }}
            </p>
            <ul v-else class="max-h-72 divide-y divide-base-300 overflow-y-auto rounded-box border border-base-300" aria-label="Daftar stasiun">
              <li v-for="s in filteredStations" :key="s._id">
                <label class="flex min-h-11 cursor-pointer items-start gap-3 px-3 py-2 hover:bg-base-200/60">
                  <input
                    type="checkbox"
                    class="checkbox-primary checkbox checkbox-sm mt-0.5"
                    :checked="selectedStations.includes(s._id)"
                    :disabled="!selectedStations.includes(s._id) && (lacksServer(s) || selectedStations.length >= MAX_STATIONS)"
                    @change="toggleStation(s._id)" />
                  <span class="min-w-0 flex-1 text-sm">
                    <span class="flex items-center justify-between gap-2">
                      <span class="font-medium">{{ stationCode(s) }}</span>
                      <span v-if="s.enabled === false" class="badge badge-ghost badge-sm">Nonaktif</span>
                      <span v-else class="badge badge-outline badge-sm" :class="STATION_STATUS_CLASS[s.status ?? 'unknown']">
                        {{ !s.status || s.status === 'unknown' ? 'Status tidak diketahui' : STATION_STATUS_LABEL[s.status] }}
                      </span>
                    </span>
                    <span v-if="s.name" class="block truncate text-base-content/70">{{ s.name }}</span>
                    <span class="block text-xs text-base-content/60">
                      {{ s.channel?.join(', ') || 'Kanal belum diisi' }} ·
                      <span :class="{ 'text-error': lacksServer(s) }">{{ s.server_fdsn?.trim() ? 'Server FDSN terdaftar' : 'Tanpa server FDSN' }}</span>
                      <template v-if="distances.has(s._id) && s._id !== selectedRows[0]?._id"> · {{ Math.round(distances.get(s._id)!) }} km</template>
                    </span>
                  </span>
                </label>
              </li>
            </ul>

            <div v-if="distances.size" class="space-y-2">
              <label class="flex flex-wrap items-center justify-between gap-2 text-sm">
                Radius pencarian stasiun
                <select v-model.number="radiusKm" class="select select-bordered select-sm">
                  <option :value="0">Tanpa batas</option>
                  <option v-for="km in [50, 100, 200, 300, 500, 600]" :key="km" :value="km">{{ km }} km</option>
                </select>
              </label>
              <p v-if="!nearest.length" role="status" class="text-xs">Tidak ada stasiun tambahan dalam pilihan ini.</p>
              <div class="flex gap-2">
                <select v-model.number="nearestCount" class="select select-bordered h-11 min-h-0 text-sm" aria-label="Jumlah stasiun terdekat">
                  <option v-for="n in [2, 4, 9]" :key="n" :value="n">{{ n }} stasiun</option>
                </select>
                <button type="button" class="btn btn-outline h-11 min-h-0 flex-1" :disabled="!nearest.length" @click="addNearest">
                  Tambah terdekat ({{ nearest.length }})
                </button>
              </div>
              <p class="text-xs text-base-content/60">
                Radius hanya untuk memilih stasiun. Jarak dihitung dari {{ stationCode(selectedRows[0]) }}, stasiun pertama yang dipilih.
                {{ source === 'snapshot' ? 'Stasiun nonaktif atau mati dilewati.' : 'Stasiun nonaktif dilewati.' }}
              </p>
            </div>
          </fieldset>
          <template v-if="source === 'fdsn'">
            <div class="grid grid-cols-2 gap-2">
              <label class="form-control"><span class="mb-1 text-sm">Mulai (UTC)</span><input v-model="start" type="datetime-local" class="input input-bordered input-sm" /></label>
              <label class="form-control"><span class="mb-1 text-sm">Selesai (UTC)</span><input v-model="end" type="datetime-local" class="input input-bordered input-sm" /></label>
            </div>
            <select v-model="server" class="select select-bordered select-sm" aria-label="Server FDSN">
              <option value="local">Arsip Seisra (fdsn-api lokal)</option>
              <option value="station">Server FDSN tiap stasiun</option>
            </select>
          </template>
          <label v-else class="form-control">
            <span class="mb-1 text-sm">Menit terakhir yang sudah diarsipkan</span>
            <input v-model.number="minutes" type="number" min="1" max="60" class="input input-bordered input-sm" />
            <span class="mt-1 text-xs text-base-content/60">Arsip diperbarui setiap 5 menit, jadi data paling baru bisa belum ikut.</span>
          </label>
        </template>

        <template v-if="catalog">
          <SpecPicker v-model="specA" :catalog="catalog" :live="profile?.pipeline?.spec ?? null" label="Konfigurasi A" />
          <label class="flex items-center gap-2 text-sm">
            <input v-model="compare" type="checkbox" class="checkbox checkbox-sm checkbox-primary" /> Bandingkan dengan konfigurasi B
          </label>
          <SpecPicker v-if="compare" v-model="specB" :catalog="catalog" :live="profile?.pipeline?.spec ?? null" label="Konfigurasi B" />
        </template>

        <input v-model="label" class="input input-bordered input-sm w-full" placeholder="Label run (opsional)" aria-label="Label run" />

        <div class="space-y-1 text-sm" aria-live="polite">
          <p v-if="estimating" class="text-base-content/60">Menghitung estimasi…</p>
          <div v-for="(estimate, i) in estimates" :key="i" class="flex justify-between">
            <span>Run {{ i === 0 ? 'A' : 'B' }}</span>
            <span class="font-mono tabular-nums">{{ fmtCredits(estimate.credits) }} kredit</span>
          </div>
          <div v-if="creditsLeft !== null" class="flex justify-between text-base-content/60">
            <span>Sisa kredit</span><span class="font-mono tabular-nums">{{ fmtCredits(creditsLeft) }}</span>
          </div>
          <p v-for="error in estimates.flatMap((e) => e.errors)" :key="error.code" class="text-error">{{ error.message }}</p>
          <p v-if="estimateError" class="text-error">{{ estimateError }}</p>
          <p v-if="profile?.credits?.exhausted" class="text-error">Kredit habis: Workbench dihentikan sampai top-up atau periode baru.</p>
        </div>
        <button class="btn btn-primary w-full" :disabled="!canRun || running" @click="run">
          <span v-if="running" class="loading loading-spinner loading-xs" /> Jalankan analisis
        </button>
      </section>

      <section class="app-card overflow-x-auto">
        <div class="border-b border-base-300 px-5 py-3 font-semibold">Riwayat run</div>
        <EmptyState v-if="!runs.length" title="Belum ada run" description="Unggah data lalu jalankan analisis." icon="ri-flask-line" />
        <table v-else class="app-table w-full">
          <thead><tr><th>Run</th><th>Sumber</th><th>Status</th><th class="text-right">Kredit</th><th>Dibuat</th></tr></thead>
          <tbody>
            <tr v-for="item in runs" :key="item.run_id" class="cursor-pointer hover:bg-base-200/60" @click="router.push(`/workbench/runs/${item.run_id}`)">
              <td>
                <div class="font-medium">{{ item.label || item.run_id }}</div>
                <div v-if="item.compare_group_id" class="text-xs text-base-content/60">bandingkan</div>
              </td>
              <td class="text-sm">{{ item.source.type }}</td>
              <td><span class="badge badge-outline" :class="STATUS[item.status][1]">{{ STATUS[item.status][0] }}</span></td>
              <td class="text-right font-mono tabular-nums">{{ fmtCredits(item.credits_charged ?? item.credits_reserved) }}</td>
              <td class="text-xs">{{ fmtDate(item.created_at, true) }}</td>
            </tr>
          </tbody>
        </table>
      </section>
    </div>
  </div>
</template>
