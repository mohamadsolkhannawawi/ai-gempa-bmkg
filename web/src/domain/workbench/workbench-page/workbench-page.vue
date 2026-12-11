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
import { apiError, fmtCredits, fmtDate } from '@src/utils/platform'
import { useDebounceFn } from '@vueuse/core'
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue3-toastify'

import { SpecPicker } from '../spec-picker'

// Data Workbench (DESIGN §6.4): process your own data (upload, FDSN time window, live snapshot)
// with a chosen pipeline, or two pipelines side by side. Credits are estimated by the API.
const router = useRouter()
const { data: profile } = useGetProfile()
const catalog = ref<PipelineCatalog | null>(null)
const stations = ref<CatalogStation[]>([])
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
const running = ref(false)

onMounted(async () => {
  ;[catalog.value, stations.value, runs.value] = await Promise.all([getPipelineCatalog(), getOrgStations(), getRuns()])
})

const runSource = computed<RunSource | null>(() => {
  if (source.value === 'upload') return upload.value ? { source_type: 'upload', inputs: { upload_id: upload.value.upload_id } } : null
  if (!selectedStations.value.length) return null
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

const refreshEstimate = useDebounceFn(async () => {
  estimateError.value = ''
  if (!runSource.value || !specs.value.length) {
    estimates.value = []
    return
  }
  try {
    const result = await estimateRuns(runSource.value, specs.value)
    estimates.value = result.runs
    creditsLeft.value = result.credits_left
  } catch (error) {
    estimates.value = []
    estimateError.value = apiError(error, 'Estimasi gagal')
  }
}, 400)
watch([runSource, specs], refreshEstimate, { deep: true })

const canRun = computed(
  () =>
    !!runSource.value &&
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
          <label class="form-control">
            <span class="mb-1 text-sm font-medium">Stasiun</span>
            <select v-model="selectedStations" multiple class="select select-bordered h-28 text-sm">
              <option v-for="s in stations" :key="s._id" :value="s._id">{{ s.network }}.{{ s.code }} — {{ s.name }}</option>
            </select>
          </label>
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
            <span class="mt-1 text-xs text-base-content/60">Arsip diperbarui setiap 15 menit, jadi data paling baru bisa belum ikut.</span>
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

        <div class="space-y-1 text-sm">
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
