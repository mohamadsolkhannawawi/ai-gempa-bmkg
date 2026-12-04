<script setup lang="ts">
import { estimatePipeline, getStationCatalog, setOrgStation } from '@src/api-service/platform'
import useGetProfile from '@src/hooks/use-get-profile'
import { CatalogStation } from '@src/types/platform'
import { apiError, fmtCredits } from '@src/utils/platform'
import { useQueryClient } from '@tanstack/vue-query'
import { refDebounced } from '@vueuse/core'
import { computed, ref, watch } from 'vue'
import { toast } from 'vue3-toastify'

// First visit of an organization admin whose organization has no station yet (PRD FR-A6):
// show the plan, pick stations within the quota, see the credit estimate, done.
const { data: profile } = useGetProfile()
const queryClient = useQueryClient()

const dismissKey = computed(() => `seisra-onboarding-${profile.value?.org?.id}`)
const dismissed = ref(false)
const step = ref<1 | 2>(1)
const search = ref('')
const searchDebounced = refDebounced(search, 300)
const stations = ref<CatalogStation[]>([])
const selected = ref<string[]>([])
const estimate = ref<number | null>(null)
const saving = ref(false)
const loading = ref(false)

const quota = computed(() => profile.value?.plan?.station_quota ?? 0)
const open = computed(
  () =>
    !dismissed.value &&
    profile.value?.role === 'org_admin' &&
    profile.value.plan?.stations_used === 0 &&
    !!profile.value.pipeline
)

watch(
  dismissKey,
  (key) => {
    try {
      dismissed.value = localStorage.getItem(key) === '1'
    } catch {
      dismissed.value = false
    }
  },
  { immediate: true }
)

watch([open, searchDebounced], async ([isOpen]) => {
  if (!isOpen) return
  loading.value = true
  try {
    stations.value = (await getStationCatalog({ q: searchDebounced.value || undefined, limit: 50 })).stations
  } finally {
    loading.value = false
  }
}, { immediate: true })

watch(selected, async (ids) => {
  if (!profile.value?.pipeline || !ids.length) {
    estimate.value = null
    return
  }
  estimate.value = (await estimatePipeline(profile.value.pipeline.spec, ids.length)).monthly_credits_estimate
})

function toggle(id: string) {
  if (selected.value.includes(id)) selected.value = selected.value.filter((s) => s !== id)
  else if (selected.value.length < quota.value) selected.value = [...selected.value, id]
}

function close() {
  dismissed.value = true
  try {
    localStorage.setItem(dismissKey.value, '1')
  } catch {
    // private mode: the modal shows again next visit
  }
}

async function save() {
  saving.value = true
  try {
    for (const id of selected.value) await setOrgStation(id, true)
    await queryClient.invalidateQueries({ queryKey: ['profile'] })
    step.value = 2
  } catch (error) {
    toast.error(apiError(error, 'Gagal mengaktifkan stasiun'))
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <dialog v-if="open" class="modal modal-open" aria-labelledby="onboarding-title">
    <div class="app-modal-box max-w-2xl">
      <template v-if="step === 1">
        <h3 id="onboarding-title" class="text-lg font-semibold">Selamat datang di Seisra</h3>
        <div class="app-card-muted mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 p-3 text-sm">
          <span>
            Plan <strong>{{ profile?.plan?.name }}</strong> aktif ·
            <span class="font-mono tabular-nums">{{ fmtCredits(profile?.credits?.monthly) }}</span> kredit/bulan
          </span>
          <span>Pipeline <strong>{{ profile?.pipeline?.preset === 'standard' ? 'Standard' : 'Custom' }}</strong></span>
        </div>
        <p class="mt-4 text-sm text-base-content/70">
          Pilih stasiun yang ingin dipantau (maksimal {{ quota }}). Data live dan kredit mulai berjalan setelah stasiun aktif.
        </p>
        <input
          v-model="search"
          type="search"
          class="input input-bordered input-sm mt-3 w-full"
          placeholder="Cari kode atau nama stasiun…"
          aria-label="Cari stasiun" />
        <div class="mt-3 max-h-72 overflow-y-auto rounded-box border border-base-300">
          <div v-if="loading" class="p-4 text-center text-sm text-base-content/60">Memuat katalog…</div>
          <label
            v-for="station in stations"
            :key="station._id"
            class="flex cursor-pointer items-center gap-3 border-b border-base-300 px-3 py-2 last:border-b-0 hover:bg-base-200/60">
            <input
              type="checkbox"
              class="checkbox checkbox-sm checkbox-primary"
              :checked="selected.includes(station._id)"
              :disabled="!selected.includes(station._id) && selected.length >= quota"
              @change="toggle(station._id)" />
            <span class="font-mono text-sm font-semibold">{{ station.network }}.{{ station.code }}</span>
            <span class="truncate text-sm text-base-content/70">{{ station.name }}</span>
          </label>
        </div>
        <div class="mt-3 flex items-center justify-between text-sm">
          <span class="font-mono tabular-nums">{{ selected.length }} / {{ quota }} stasiun</span>
          <span v-if="estimate !== null" class="text-base-content/70">
            Perkiraan <span class="font-mono tabular-nums">{{ fmtCredits(estimate) }}</span> kredit/bulan
          </span>
        </div>
        <div class="modal-action">
          <button class="btn btn-ghost btn-sm" @click="close">Nanti saja</button>
          <button class="btn btn-primary btn-sm" :disabled="!selected.length || saving" @click="save">
            <span v-if="saving" class="loading loading-spinner loading-xs" />
            Aktifkan stasiun
          </button>
        </div>
      </template>
      <template v-else>
        <h3 class="text-lg font-semibold">Siap memantau</h3>
        <p class="mt-2 text-sm text-base-content/70">
          {{ selected.length }} stasiun aktif dengan pipeline Standard. Ubah pipeline, plan, atau stasiun kapan saja di
          Pengaturan.
        </p>
        <div class="modal-action">
          <button class="btn btn-primary btn-sm" @click="close">Buka dashboard</button>
        </div>
      </template>
    </div>
  </dialog>
</template>
