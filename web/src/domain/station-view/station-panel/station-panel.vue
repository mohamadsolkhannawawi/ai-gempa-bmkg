<script setup lang="ts">
// Left-hand station roster on the Stations map: network health at a glance, then a searchable list.
import { EmptyState } from '@src/components/empty-state'
import useStationHealth from '@src/hooks/use-station-health'
import { STATION_STATUS_CLASS, STATION_STATUS_LABEL } from '@src/utils/platform'
import type { MapStation as Station } from '@src/utils/station-map'
import { formatDateTimeUTC, formatTimeUTC } from '@src/utils/string'
import { computed, ref } from 'vue'

const props = defineProps<{
  stations: Station[]
  disabledIds: string[]
  /** `${network}-${code}` of stations with a pick in the last 30 s */
  pickedKeys: string[]
  selectedId?: string | null
  loading?: boolean
}>()

defineEmits<{
  (e: 'select', station: Station): void
  (e: 'collapse'): void
}>()

type Filter = 'all' | 'online' | 'other' | 'picked'

const keyword = ref('')
const filter = ref<Filter>('all')

const keyOf = (station: Station) => `${station.network}-${station.code}`
const isInactive = (station: Station) => props.disabledIds.includes(station._id)
const isPicked = (station: Station) => props.pickedKeys.includes(keyOf(station))

const { byId, unavailable, isPending, sampleAge } = useStationHealth()
const connectionOf = (station: Station) => byId.value.get(station._id)?.status ?? 'unknown'
const statusDot = { online: 'bg-success', late: 'bg-warning', offline: 'bg-error', unknown: 'bg-base-content/30' }

const counts = computed(() => {
  const monitored = props.stations.filter((station) => byId.value.has(station._id))
  return {
    all: props.stations.length,
    monitored: monitored.length,
    online: monitored.filter((s) => connectionOf(s) === 'online').length,
    late: monitored.filter((s) => connectionOf(s) === 'late').length,
    offline: monitored.filter((s) => connectionOf(s) === 'offline').length,
    picked: props.stations.filter(isPicked).length
  }
})

const FILTERS: Array<{ id: Filter; label: string }> = [
  { id: 'all', label: 'Semua' },
  { id: 'online', label: 'Online' },
  { id: 'other', label: 'Lainnya' },
  { id: 'picked', label: 'Ada pick' }
]

const visible = computed(() => {
  const q = keyword.value.trim().toLowerCase()
  return [...props.stations]
    .sort((a, b) => Number(isPicked(b)) - Number(isPicked(a)) || a.code.localeCompare(b.code))
    .filter((s) => {
      if (filter.value === 'online' && connectionOf(s) !== 'online') return false
      if (filter.value === 'other' && connectionOf(s) === 'online') return false
      if (filter.value === 'picked' && !isPicked(s)) return false
      return !q || s.code.toLowerCase().includes(q) || s.name?.toLowerCase().includes(q)
    })
})
</script>

<template>
  <section class="app-float flex min-h-0 flex-col" aria-label="Jaringan stasiun">
    <header class="flex flex-col gap-3 border-b border-base-300 p-4">
      <div class="flex items-start justify-between gap-2">
        <div>
          <h1 class="text-base font-semibold text-base-content">Jaringan stasiun</h1>
          <p v-if="unavailable" class="text-xs text-error">Status stasiun gagal diperbarui</p>
          <p v-else-if="isPending" class="text-xs text-base-content/60">Memeriksa sinyal…</p>
          <p v-else class="text-xs text-base-content/60">
            {{ counts.monitored }} dipantau · {{ counts.picked }} dengan pick dalam 30 dtk
          </p>
        </div>
        <button
          class="btn btn-ghost btn-sm btn-square text-base-content/60"
          aria-label="Sembunyikan daftar"
          @click="$emit('collapse')">
          <v-icon name="ri-arrow-left-s-line" class="max-md:rotate-[-90deg]" />
        </button>
      </div>

      <div class="grid grid-cols-3 gap-2 text-center">
        <div class="rounded-lg border border-base-300 px-2 py-1.5">
          <div class="text-lg font-semibold tabular-nums text-success">
            {{ counts.monitored ? counts.online : '—' }}
          </div>
          <div class="text-[11px] text-base-content/60">Online</div>
        </div>
        <div class="rounded-lg border border-base-300 px-2 py-1.5">
          <div class="text-lg font-semibold tabular-nums text-warning">{{ counts.monitored ? counts.late : '—' }}</div>
          <div class="text-[11px] text-base-content/60">Terlambat</div>
        </div>
        <div class="rounded-lg border border-base-300 px-2 py-1.5">
          <div
            class="text-lg font-semibold tabular-nums"
            :class="counts.offline ? 'text-error' : 'text-base-content/70'">
            {{ counts.monitored ? counts.offline : '—' }}
          </div>
          <div class="text-[11px] text-base-content/60">Mati</div>
        </div>
      </div>

      <label class="input input-sm input-bordered flex h-9 items-center gap-2 bg-base-100">
        <v-icon name="fa-search" scale="0.75" class="text-base-content/50" />
        <input id="station-search" v-model="keyword" class="grow" placeholder="Cari kode atau nama stasiun" />
      </label>

      <div class="app-segmented w-full">
        <button
          v-for="f in FILTERS"
          :key="f.id"
          class="app-segment flex-1 justify-center !px-2 text-xs"
          :class="{ 'app-segment-active': filter === f.id }"
          @click="filter = f.id">
          {{ f.label }}
        </button>
      </div>
    </header>

    <EmptyState v-if="loading && !stations.length" title="Memuat stasiun…" loading />
    <EmptyState
      v-else-if="unavailable && !stations.length"
      title="Daftar stasiun tidak tersedia"
      description="Menunggu koneksi pulih…"
      icon="ri-base-station-line" />
    <EmptyState
      v-else-if="!stations.length"
      title="Belum ada stasiun aktif"
      description="Stasiun yang diaktifkan di Pengaturan akan muncul di sini."
      icon="ri-base-station-line" />
    <EmptyState
      v-else-if="!visible.length"
      title="Tidak ada stasiun"
      description="Tidak ada stasiun yang cocok dengan pencarian atau filter ini."
      icon="ri-base-station-line" />

    <ul v-else class="min-h-0 flex-1 overflow-y-auto p-1.5">
      <li v-for="station in visible" :id="keyOf(station)" :key="station._id">
        <button
          class="flex w-full items-center gap-3 rounded-lg px-2.5 py-2 text-left transition-colors hover:bg-base-200/70"
          :class="{ 'bg-primary/10 hover:bg-primary/15': selectedId === station._id }"
          @click="$emit('select', station)">
          <span
            class="h-2.5 w-2.5 shrink-0 rounded-full"
            :class="isPicked(station) ? 'animate-pulse bg-warning' : statusDot[connectionOf(station)]"
            :aria-label="isPicked(station) ? 'Ada pick' : STATION_STATUS_LABEL[connectionOf(station)]" />
          <span class="min-w-0 flex-1">
            <span class="flex items-baseline gap-2">
              <span class="font-mono text-sm font-semibold text-base-content">{{ station.code }}</span>
              <span class="text-xs text-base-content/50">{{ station.network }}</span>
              <span v-if="isInactive(station)" class="text-[10px] text-base-content/60">Trace nonaktif</span>
            </span>
            <span
              v-if="byId.get(station._id)?.last_sample_at"
              class="block truncate text-xs tabular-nums text-base-content/60"
              :title="formatDateTimeUTC(byId.get(station._id)?.last_sample_at)">
              {{ byId.get(station._id)?.sample_channel }} ·
              {{ formatTimeUTC(byId.get(station._id)!.last_sample_at!) }} UTC
            </span>
            <span v-else class="block truncate text-xs text-base-content/60">{{
              station.name || 'Belum ada sampel'
            }}</span>
          </span>
          <span class="flex shrink-0 flex-col items-end gap-0.5">
            <span class="badge badge-outline badge-xs" :class="STATION_STATUS_CLASS[connectionOf(station)]">
              {{ connectionOf(station) === 'unknown' ? 'Tak diketahui' : STATION_STATUS_LABEL[connectionOf(station)] }}
            </span>
            <span v-if="byId.get(station._id)?.last_sample_at" class="text-xs tabular-nums text-base-content/60"
              >{{ sampleAge(byId.get(station._id)) }} lalu</span
            >
            <span v-else class="text-xs text-base-content/50">{{ station.channel.length }} kanal</span>
          </span>
        </button>
      </li>
    </ul>
  </section>
</template>
