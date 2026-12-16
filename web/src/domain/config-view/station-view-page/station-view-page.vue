<script setup lang="ts">
import {
  commitStationImport,
  createOrgStation,
  deleteOrgStation,
  getOrgStations,
  getStationCatalog,
  previewStationImport,
  setOrgStation,
  testStationConnection,
  updateOrgStation
} from '@src/api-service/platform'
import { EmptyState } from '@src/components/empty-state'
import { Input } from '@src/components/input/input'
import { PageHeader } from '@src/components/page-header'
import { Pagination } from '@src/components/pagination'
import useGetProfile from '@src/hooks/use-get-profile'
import { CatalogStation, ImportPreview } from '@src/types/platform'
import { ADMIN_ROLES, apiError, hasRole, STATION_STATUS_CLASS, STATION_STATUS_LABEL } from '@src/utils/platform'
import { useQueryClient } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { toast } from 'vue3-toastify'

import { CatalogStationMap } from '../catalog-station-map'
import { ConfigLayout } from '../config-layout'

// Stations of the organization (DESIGN §6.5): the shared catalog, the organization's own list
// with connection status, manual add with a connection test, and CSV/StationXML import.
const { data: profile } = useGetProfile()
const queryClient = useQueryClient()
const canEdit = computed(() => hasRole(profile.value?.role, ADMIN_ROLES))
const tab = ref<'org' | 'catalog' | 'import'>('org')

const orgStations = ref<CatalogStation[]>([])
const loadingOrg = ref(false)
const catalog = ref<CatalogStation[]>([])
const catalogTotal = ref(0)
const catalogPage = ref(1)
const search = ref('')
const searchDebounced = refDebounced(search, 400)
const quota = computed(() => profile.value?.plan?.station_quota ?? 0)
const used = computed(() => profile.value?.plan?.stations_used ?? orgStations.value.filter((s) => s.enabled).length)

const STATUS_LABEL = STATION_STATUS_LABEL
const STATUS_CLASS = STATION_STATUS_CLASS

async function loadOrg() {
  loadingOrg.value = true
  try {
    orgStations.value = await getOrgStations()
  } finally {
    loadingOrg.value = false
  }
}

async function refreshStations() {
  await Promise.all([
    loadOrg(),
    queryClient.invalidateQueries({ queryKey: ['profile'] }),
    queryClient.invalidateQueries({ queryKey: ['station-list'] }),
    queryClient.invalidateQueries({ queryKey: ['station-health'] })
  ])
}

async function loadCatalog() {
  const result = await getStationCatalog({ q: searchDebounced.value || undefined, page: catalogPage.value, limit: 20 })
  catalog.value = result.stations
  catalogTotal.value = result.total
}

onMounted(loadOrg)
watch([tab, searchDebounced, catalogPage], () => tab.value === 'catalog' && loadCatalog())
watch(searchDebounced, () => (catalogPage.value = 1))

// Clicking a map marker highlights and reveals its table row.
const highlightId = ref<string | null>(null)
function focusRow(station: CatalogStation) {
  highlightId.value = station._id
  document.getElementById(`catalog-${station._id}`)?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
}

async function toggle(station: CatalogStation) {
  try {
    await setOrgStation(station._id, !station.enabled)
    station.enabled = !station.enabled
    await refreshStations()
  } catch (error) {
    toast.error(apiError(error, 'Gagal mengubah stasiun'))
  }
}

// ---- add / edit
const formDialog = ref<HTMLDialogElement | null>(null)
const editing = ref<CatalogStation | null>(null)
const form = reactive({
  name: '', code: '', network: '', location: '', channels: 'BHZ,BHN,BHE',
  latitude: '' as string | number, longitude: '' as string | number, elevation: '' as string | number,
  server_seedlink: '', server_fdsn: ''
})
const testResult = ref<Awaited<ReturnType<typeof testStationConnection>> | null>(null)
const busy = ref(false)

function openForm(station?: CatalogStation) {
  editing.value = station ?? null
  Object.assign(form, {
    name: station?.name ?? '', code: station?.code ?? '', network: station?.network ?? '', location: station?.location ?? '',
    channels: (station?.channel ?? ['BHZ', 'BHN', 'BHE']).join(','), latitude: station?.latitude ?? '',
    longitude: station?.longitude ?? '', elevation: station?.elevation ?? '',
    server_seedlink: station?.server_seedlink ?? '', server_fdsn: station?.server_fdsn ?? ''
  })
  testResult.value = null
  formDialog.value?.showModal()
}

const payload = () => ({
  name: form.name, code: form.code.trim(), network: form.network.trim(), location: form.location || null,
  channel: form.channels.split(',').map((c) => c.trim()).filter(Boolean),
  latitude: Number(form.latitude), longitude: Number(form.longitude),
  elevation: form.elevation === '' ? null : Number(form.elevation),
  server_seedlink: form.server_seedlink || null, server_fdsn: form.server_fdsn || null
})

async function runTest() {
  busy.value = true
  try {
    testResult.value = await testStationConnection(payload())
  } catch (error) {
    toast.error(apiError(error, 'Tes koneksi gagal'))
  } finally {
    busy.value = false
  }
}

async function saveForm() {
  busy.value = true
  try {
    if (editing.value) await updateOrgStation(editing.value._id, payload())
    else await createOrgStation(payload())
    formDialog.value?.close()
    toast.success('Stasiun disimpan')
    await refreshStations()
  } catch (error) {
    toast.error(apiError(error, 'Stasiun gagal disimpan'))
  } finally {
    busy.value = false
  }
}

async function remove(station: CatalogStation) {
  try {
    await deleteOrgStation(station._id)
    toast.success('Stasiun dihapus')
    await refreshStations()
  } catch (error) {
    toast.error(apiError(error, 'Stasiun gagal dihapus'))
  }
}

// ---- import
const importFormat = ref<'csv' | 'stationxml' | 'url'>('csv')
const importContent = ref('')
const importUrl = ref('')
const preview = ref<ImportPreview | null>(null)

async function readFile(event: Event) {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (file) importContent.value = await file.text()
}

async function runPreview() {
  busy.value = true
  try {
    preview.value = await previewStationImport(
      importFormat.value === 'url' ? { format: 'url', url: importUrl.value } : { format: importFormat.value, content: importContent.value }
    )
  } catch (error) {
    toast.error(apiError(error, 'File tidak dapat dibaca'))
  } finally {
    busy.value = false
  }
}

async function runCommit() {
  if (!preview.value) return
  busy.value = true
  try {
    const result = await commitStationImport(preview.value.preview_id)
    toast.success(`${result.added} stasiun ditambahkan, ${result.enabled} diaktifkan`)
    preview.value = null
    importContent.value = ''
    await refreshStations()
    tab.value = 'org'
  } catch (error) {
    toast.error(apiError(error, 'Import gagal'))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <ConfigLayout>
    <div class="app-page">
      <PageHeader title="Stasiun" description="Stasiun yang dipantau organisasi Anda. Jumlah stasiun aktif dibatasi plan.">
        <template #actions>
          <button v-if="canEdit" class="btn btn-primary btn-sm" @click="openForm()">+ Tambah stasiun</button>
        </template>
      </PageHeader>

      <div class="app-card mb-4 flex flex-wrap items-center gap-3 p-4">
        <span class="text-sm">Kuota stasiun</span>
        <progress class="progress progress-primary w-40" :value="used" :max="quota || 1" :aria-label="`${used} dari ${quota} stasiun`" />
        <span class="font-mono text-sm tabular-nums">{{ used }} / {{ quota }}</span>
        <RouterLink v-if="canEdit && used >= quota" to="/config/plan" class="link link-primary text-sm">Upgrade plan</RouterLink>
      </div>

      <div class="app-segmented mb-4" role="tablist">
        <button
v-for="(label, key) in { org: 'Stasiun org', catalog: 'Katalog', import: 'Import' }" :key="key" role="tab"
          class="app-segment" :class="{ 'app-segment-active': tab === key, 'app-segment-disabled': key === 'import' && !canEdit }"
          :aria-selected="tab === key" :disabled="key === 'import' && !canEdit" @click="tab = key">{{ label }}</button>
      </div>

      <!-- organization stations -->
      <section v-if="tab === 'org'" class="app-card overflow-x-auto">
        <EmptyState v-if="!loadingOrg && !orgStations.length" title="Belum ada stasiun" description="Aktifkan stasiun dari tab Katalog atau tambah stasiun baru." icon="ri-base-station-line" />
        <table v-else class="app-table w-full">
          <thead><tr><th>Stasiun</th><th>Kanal</th><th>Posisi</th><th>Status</th><th>Aktif</th><th v-if="canEdit"></th></tr></thead>
          <tbody>
            <tr v-for="station in orgStations" :key="station._id">
              <td><div class="font-mono font-semibold">{{ station.network }}.{{ station.code }}</div><div class="text-xs text-base-content/60">{{ station.name }}</div></td>
              <td><span v-for="ch in station.channel" :key="ch" class="app-chip mr-1 text-[11px]">{{ ch }}</span></td>
              <td class="font-mono text-xs tabular-nums">{{ station.latitude?.toFixed(3) }}, {{ station.longitude?.toFixed(3) }}</td>
              <td><span class="badge badge-outline" :class="STATUS_CLASS[station.status ?? 'unknown']">{{ STATUS_LABEL[station.status ?? 'unknown'] }}</span></td>
              <td><input type="checkbox" class="toggle toggle-primary toggle-sm" :checked="station.enabled" :disabled="!canEdit" :aria-label="`Aktifkan ${station.code}`" @click.prevent="toggle(station)" /></td>
              <td v-if="canEdit" class="whitespace-nowrap text-right">
                <template v-if="station.owner_org_id || profile?.role === 'superadmin'">
                  <button class="app-icon-btn" title="Ubah" aria-label="Ubah" @click="openForm(station)"><v-icon name="hi-pencil-alt" /></button>
                  <button class="app-icon-btn-danger" title="Hapus" aria-label="Hapus" @click="remove(station)"><v-icon name="fa-regular-trash-alt" /></button>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <!-- shared catalog -->
      <section v-else-if="tab === 'catalog'" class="app-card p-4">
        <CatalogStationMap class="mb-4" :stations="catalog" @select="focusRow" />
        <Input v-model="search" icon="fa-search" placeholder="Cari nama atau kode stasiun…" />
        <div class="mt-3 overflow-x-auto">
          <table class="app-table w-full">
            <thead><tr><th>Stasiun</th><th>Jaringan</th><th>Posisi</th><th>Aktif</th></tr></thead>
            <tbody>
              <tr v-for="station in catalog" :id="`catalog-${station._id}`" :key="station._id" :class="{ 'bg-base-200': highlightId === station._id }">
                <td><span class="font-mono font-semibold">{{ station.code }}</span> <span class="text-sm text-base-content/60">{{ station.name }}</span></td>
                <td>{{ station.network }}</td>
                <td class="font-mono text-xs tabular-nums">{{ station.latitude?.toFixed(3) }}, {{ station.longitude?.toFixed(3) }}</td>
                <td><input type="checkbox" class="toggle toggle-primary toggle-sm" :checked="station.enabled" :disabled="!canEdit || (!station.enabled && used >= quota)" :aria-label="`Aktifkan ${station.code}`" @click.prevent="toggle(station)" /></td>
              </tr>
            </tbody>
          </table>
        </div>
        <Pagination
          v-if="catalogTotal > 20"
          class="mt-3"
          :total="catalogTotal"
          :total-pages="Math.ceil(catalogTotal / 20)"
          :per-page="20"
          :current-page="catalogPage"
          @pagechanged="(p: number) => (catalogPage = p)" />
      </section>

      <!-- import -->
      <section v-else class="app-card space-y-4 p-5">
        <div class="app-segmented">
          <button
v-for="(label, key) in { csv: 'CSV', stationxml: 'StationXML', url: 'URL FDSN' }" :key="key" class="app-segment"
            :class="{ 'app-segment-active': importFormat === key }" @click="importFormat = key; preview = null">{{ label }}</button>
        </div>
        <template v-if="importFormat !== 'url'">
          <input type="file" class="file-input file-input-bordered file-input-sm w-full max-w-md" :accept="importFormat === 'csv' ? '.csv' : '.xml'" @change="readFile" />
          <p class="text-xs text-base-content/60">CSV memakai kolom code, name, network, channel, longitude, latitude, elevation, location, server_seedlink, server_fdsn. Maksimal 500 baris.</p>
        </template>
        <Input v-else v-model="importUrl" label="URL StationXML" placeholder="https://geofon.gfz.de/fdsnws/station/1/query?network=GE&level=channel" />
        <button class="btn btn-outline btn-sm" :disabled="busy || (importFormat === 'url' ? !importUrl : !importContent)" @click="runPreview">Pratinjau</button>

        <div v-if="preview" class="space-y-3">
          <p class="text-sm">
            <span class="badge badge-success badge-outline">{{ preview.valid.length }} valid</span>
            <span class="badge badge-warning badge-outline ml-2">{{ preview.duplicates.length }} duplikat</span>
            <span class="badge badge-error badge-outline ml-2">{{ preview.errors.length }} error</span>
          </p>
          <ul v-if="preview.errors.length" class="max-h-32 overflow-y-auto text-sm text-error">
            <li v-for="error in preview.errors" :key="error.row">Baris {{ error.row }}: {{ error.message }}</li>
          </ul>
          <ul v-if="preview.duplicates.length" class="max-h-24 overflow-y-auto text-sm text-base-content/70">
            <li v-for="dup in preview.duplicates" :key="dup.row">Baris {{ dup.row }}: {{ dup.network }}.{{ dup.code }} sudah ada</li>
          </ul>
          <button class="btn btn-primary btn-sm" :disabled="busy || !preview.valid.length" @click="runCommit">Simpan {{ preview.valid.length }} stasiun</button>
        </div>
      </section>
    </div>

    <dialog ref="formDialog" class="modal" aria-labelledby="station-form-title">
      <div class="app-modal-box max-w-2xl">
        <h3 id="station-form-title" class="text-lg font-semibold">{{ editing ? 'Ubah stasiun' : 'Tambah stasiun' }}</h3>
        <div class="mt-4 grid gap-3 md:grid-cols-3">
          <div class="md:col-span-3"><Input v-model="form.name" label="Nama" /></div>
          <Input v-model="form.code" label="Kode" />
          <Input v-model="form.network" label="Jaringan" />
          <Input v-model="form.location" label="Lokasi (opsional)" />
          <div class="md:col-span-3"><Input v-model="form.channels" label="Kanal (pisahkan dengan koma)" /></div>
          <Input v-model="form.latitude" label="Lintang" type="number" />
          <Input v-model="form.longitude" label="Bujur" type="number" />
          <Input v-model="form.elevation" label="Elevasi (m)" type="number" />
          <div class="md:col-span-3 grid gap-3 md:grid-cols-2">
            <Input v-model="form.server_seedlink" label="Server SeedLink" placeholder="host:18000" />
            <Input v-model="form.server_fdsn" label="Server FDSN" placeholder="https://host" />
          </div>
        </div>
        <div v-if="testResult" class="app-card-muted mt-3 p-3 text-sm">
          <div v-if="testResult.seedlink">SeedLink: <strong>{{ testResult.seedlink }}</strong> <span class="text-base-content/60">{{ testResult.seedlink_message }}</span></div>
          <div v-if="testResult.fdsn">FDSN: <strong>{{ testResult.fdsn }}</strong> <span class="text-base-content/60">{{ testResult.fdsn_message }}</span></div>
          <div v-if="testResult.channels.length">Kanal tersedia: <span class="font-mono">{{ testResult.channels.join(', ') }}</span></div>
        </div>
        <div class="modal-action">
          <button class="btn btn-ghost btn-sm mr-auto" :disabled="busy || !(form.server_seedlink || form.server_fdsn)" @click="runTest">Tes koneksi</button>
          <button class="btn btn-ghost btn-sm" @click="formDialog?.close()">Batal</button>
          <button class="btn btn-primary btn-sm" :disabled="busy" @click="saveForm">Simpan</button>
        </div>
      </div>
      <form method="dialog" class="modal-backdrop"><button>tutup</button></form>
    </dialog>
  </ConfigLayout>
</template>
