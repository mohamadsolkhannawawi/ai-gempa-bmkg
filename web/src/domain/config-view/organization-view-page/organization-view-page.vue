<script setup lang="ts">
import { getOrgSettings, getOrgStations, updateOrgSettings } from '@src/api-service/platform'
import { Input } from '@src/components/input/input'
import { PageHeader } from '@src/components/page-header'
import { CatalogStation } from '@src/types/platform'
import { apiError } from '@src/utils/platform'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, onMounted, ref } from 'vue'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

// Organization profile: name, credit limit per Workbench run, and the stations kept running
// first when credits run out (fallback, max. 5).
const queryClient = useQueryClient()
const name = ref('')
const maxCredits = ref<number | string>(2000)
const priority = ref<string[]>([])
const stations = ref<CatalogStation[]>([])
const saving = ref(false)
const available = computed(() => stations.value.filter((s) => s.enabled && !priority.value.includes(s._id)))
const label = (id: string) => {
  const s = stations.value.find((st) => st._id === id)
  return s ? `${s.network}.${s.code}` : id
}

onMounted(async () => {
  const [settings, orgStations] = await Promise.all([getOrgSettings(), getOrgStations()])
  name.value = settings.name
  maxCredits.value = settings.settings.workbench_max_credits_per_run ?? 2000
  priority.value = settings.settings.fallback_station_ids ?? []
  stations.value = orgStations
})

function move(index: number, delta: number) {
  const list = [...priority.value]
  const target = index + delta
  if (target < 0 || target >= list.length) return
  ;[list[index], list[target]] = [list[target], list[index]]
  priority.value = list
}

async function save() {
  saving.value = true
  try {
    await updateOrgSettings({
      name: name.value,
      settings: { workbench_max_credits_per_run: Number(maxCredits.value), fallback_station_ids: priority.value }
    })
    toast.success('Pengaturan organisasi disimpan')
    await queryClient.invalidateQueries({ queryKey: ['profile'] })
  } catch (error) {
    toast.error(apiError(error, 'Pengaturan gagal disimpan'))
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <ConfigLayout>
    <div class="app-page ml-0 max-w-3xl">
      <PageHeader title="Organisasi" description="Nama, batas biaya Workbench, dan stasiun prioritas saat kredit habis." />
      <section class="app-card space-y-4 p-5">
        <Input v-model="name" label="Nama organisasi" />
        <Input v-model="maxCredits" label="Batas kredit per run Workbench" type="number" />
        <div>
          <div class="mb-1.5 text-sm font-medium">Stasiun prioritas fallback (maks. 5)</div>
          <p class="mb-2 text-xs text-base-content/60">
            Saat kredit habis, pipeline tetap berjalan di tier Low untuk 5 stasiun. Urutan ini menentukan stasiun mana yang dipertahankan.
          </p>
          <ol class="space-y-1">
            <li v-for="(id, i) in priority" :key="id" class="flex items-center gap-2 rounded-box border border-base-300 px-3 py-1.5">
              <span class="font-mono text-sm tabular-nums">{{ i + 1 }}.</span>
              <span class="font-mono text-sm">{{ label(id) }}</span>
              <span class="ml-auto flex gap-1">
                <button class="app-icon-btn" aria-label="Naikkan" @click="move(i, -1)">↑</button>
                <button class="app-icon-btn" aria-label="Turunkan" @click="move(i, 1)">↓</button>
                <button class="app-icon-btn-danger" aria-label="Hapus" @click="priority = priority.filter((p) => p !== id)">✕</button>
              </span>
            </li>
          </ol>
          <select
            v-if="priority.length < 5 && available.length"
            class="select select-bordered select-sm mt-2"
            aria-label="Tambah stasiun prioritas"
            @change="priority = [...priority, ($event.target as HTMLSelectElement).value]; ($event.target as HTMLSelectElement).value = ''">
            <option value="">+ Tambah stasiun</option>
            <option v-for="s in available" :key="s._id" :value="s._id">{{ s.network }}.{{ s.code }}</option>
          </select>
        </div>
        <div class="flex justify-end">
          <button class="btn btn-primary btn-sm" :disabled="saving" @click="save">Simpan</button>
        </div>
      </section>
    </div>
  </ConfigLayout>
</template>
