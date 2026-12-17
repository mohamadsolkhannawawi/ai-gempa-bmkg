<script setup lang="ts">
import { EmptyState } from '@src/components/empty-state'
import { FullScreenLoading } from '@src/components/full-screen-loading'
import { WaveLegend } from '@src/components/wave-legend'
import { TRACEVIEW_FILTERED_CHANNEL } from '@src/constants/waveform'
import useArrivalSocket from '@src/hooks/use-arrival-socket'
import useGetProfile from '@src/hooks/use-get-profile'
import useGetStationList from '@src/hooks/use-get-station-list'
import usePickingSocket from '@src/hooks/use-picking-socket'
import useStationHealth from '@src/hooks/use-station-health'
import useUpdateStationStatus from '@src/hooks/use-update-station-status'
import type { Station } from '@src/types/station'
import { hasRole, WRITE_ROLES } from '@src/utils/platform'
import { getChannelByOrder, getChannelFullName } from '@src/utils/station'
import { channelComponent } from '@src/utils/theme-colors'
import { createWaveformSocket } from '@src/utils/waveform-socket'
import { useElementSize, useNow, useStorage, useToggle, watchDebounced } from '@vueuse/core'
import * as d3 from 'd3'
import { computed, onUnmounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue3-toastify'

import { SettingsDrawer } from '../settings-drawer'
import { StationWaveItem } from '../station-wave-item'
import { SAMPLE_FRESH_MS } from '../station-wave-item/utils'
import { TraceViewNavigation } from '../trace-view-navigation'

const router = useRouter()
const route = useRoute()
const { data, isLoading, isError } = useGetStationList()
const { data: profile, refetch: refetchProfile, isLoading: isProfileLoading } = useGetProfile()
const { mutateAsync: updateStationStatus, isPending: saving } = useUpdateStationStatus()
const canWrite = computed(() => hasRole(profile.value?.role, WRITE_ROLES))
const refreshing = ref(false)
const [isSettingOpen, toggleSettingOpen] = useToggle()
const maxChannels = ref(10)
const filterConfig = ref<{ low: number; high: number }>()
const stationStatus = ref<'ENABLED' | 'DISABLED'>('ENABLED')
const limit = 50
// Superadmins can browse the entire catalog in settings. Trace only follows the organization's live channels.
const { byId, unavailable, isPending: loadingStations } = useStationHealth()
const monitored = ref<Set<string>>(new Set())
watch(
  byId,
  (ids) => {
    if (unavailable.value || loadingStations.value) return
    if (monitored.value.size !== ids.size || [...ids.keys()].some((id) => !monitored.value.has(id))) {
      monitored.value = new Set(ids.keys())
    }
  },
  { immediate: true }
)

const query = ref(String(route.query.stasiun ?? ''))
const terms = computed(() =>
  String(route.query.stasiun ?? '')
    .trim()
    .toUpperCase()
    .split(/[\s,]+/)
    .filter(Boolean)
)
watch(
  () => route.query.stasiun,
  (q) => {
    query.value = String(q ?? '')
  }
)
watchDebounced(
  query,
  (q) => {
    if (q === String(route.query.stasiun ?? '')) return
    router.replace({ query: { ...route.query, stasiun: q || undefined, page: undefined } })
  },
  { debounce: 250 }
)
const page = computed(() => Math.min(totalPage.value || 1, Math.max(1, Math.floor(Number(route.query.page) || 1))))
const stations = computed(() => {
  const user = profile.value
  if (!user) return []
  return (data.value?.data ?? []).filter(
    (station) =>
      (user.role === 'superadmin' ? monitored.value.has(station._id) : user.stations?.includes(station._id)) &&
      (!terms.value.length ||
        terms.value.some(
          (q) =>
            station.code.toUpperCase().startsWith(q) || `${station.network}.${station.code}`.toUpperCase().startsWith(q)
        )) &&
      getChannelByOrder(station, TRACEVIEW_FILTERED_CHANNEL)
  )
})
const disabled = computed(() => new Set(profile.value?.disable_stations ?? []))
const enabledStations = computed(() => stations.value.filter((s) => !disabled.value.has(s._id)))
const disabledStations = computed(() => stations.value.filter((s) => disabled.value.has(s._id)))
const selectedStations = computed(() =>
  stationStatus.value === 'ENABLED' ? enabledStations.value : disabledStations.value
)
const totalPage = computed(() => Math.ceil(selectedStations.value.length / limit))
// 'single': the vertical channel only; 'overlay': Z/N/E of the same instrument in one row
const waveLayout = useStorage<'single' | 'overlay'>('seisra-trace-layout', 'single')
const overlayFor = (station: Station, main: string) => {
  if (waveLayout.value !== 'overlay') return []
  const band = main.slice(0, 2)
  return (['N', 'E'] as const)
    .map((c) => station.channel.find((ch) => ch.startsWith(band) && channelComponent(ch) === c))
    .filter((ch): ch is string => Boolean(ch))
    .map((ch) => getChannelFullName(station, ch))
}
const channels = computed(() =>
  selectedStations.value.slice((page.value - 1) * limit, page.value * limit).map((station) => {
    const main = getChannelByOrder(station, TRACEVIEW_FILTERED_CHANNEL)!
    return {
      channelName: getChannelFullName(station, main),
      stationId: station._id,
      overlayChannels: overlayFor(station, main)
    }
  })
)
// legend lists only the components actually on screen
const legendComponents = computed(() =>
  (['Z', 'N', 'E'] as const).filter((c) =>
    channels.value.some((ch) => [ch.channelName, ...ch.overlayChannels].some((name) => channelComponent(name) === c))
  )
)

const now = useNow({ interval: 1000 })
const minutes = computed({
  get: () => ([1, 5, 10, 30].includes(Number(route.query.menit)) ? Number(route.query.menit) : 10),
  set: (value: number) => {
    router.replace({ query: { ...route.query, menit: value } })
  }
})
const end = computed(() => now.value.getTime())
const start = computed(() => end.value - minutes.value * 60_000)
const container = ref<HTMLElement>()
const { width: available, height } = useElementSize(container)
const labelWidth = computed(() => (available.value < 640 ? 132 : 202))
const width = computed(() => Math.max(1, available.value - labelWidth.value))
const rowHeight = computed(() =>
  Math.max(
    78,
    Math.min(210, Math.floor(height.value / Math.max(1, Math.min(maxChannels.value, channels.value.length))))
  )
)
const xScale = computed(() => d3.scaleUtc().domain([start.value, end.value]).range([0, width.value]))
const ticks = computed(() => {
  if (width.value < 380) {
    // At phone widths a rounded UTC tick interval can leave the axis with one label.
    return [0.16, 0.5, 0.84].map((part) => ({
      x: width.value * part,
      time: new Date(start.value + part * (end.value - start.value)).toISOString().slice(11, 19)
    }))
  }
  return xScale.value
    .ticks(Math.max(2, Math.floor(width.value / 100)))
    .map((t) => ({ x: xScale.value(t), time: t.toISOString().slice(11, 19) }))
    .filter(({ x }) => x >= 32 && x < width.value - 32)
})
const samples = reactive<Record<string, number>>({})
const connected = ref(false)
const fresh = computed(
  () => channels.value.filter(({ stationId }) => end.value - samples[stationId] <= SAMPLE_FRESH_MS).length
)

const socket = createWaveformSocket({ transports: ['websocket'], reconnectionDelayMax: 2000 })
const { isConnecting: waitingForPicks } = usePickingSocket()
const { isConnecting: waitingForArrivals } = useArrivalSocket()

socket.on('connect_error', () => {
  connected.value = false
})
socket.on('disconnect', () => {
  connected.value = false
})
socket.on('connect', () => {
  connected.value = true
})
onUnmounted(() => socket.disconnect())

function setPage(value: number) {
  router.replace({ path: '/trace-view', query: { ...route.query, page: value > 1 ? value : undefined } })
}
function changeStationStatus(status: typeof stationStatus.value) {
  setPage(1)
  stationStatus.value = status
}

watch([page, stationStatus, terms], () => {
  if (container.value) container.value.scrollTop = 0
})

async function toggleStation(stationId: Station['_id']) {
  if (!canWrite.value || saving.value || refreshing.value) return
  try {
    await updateStationStatus({ stationId, enabled: stationStatus.value !== 'ENABLED' })
    refreshing.value = true
    await refetchProfile({ throwOnError: true })
  } catch {
    toast.error(
      refreshing.value ? 'Status tersimpan. Muat ulang untuk melihat perubahan.' : 'Gagal mengubah status stasiun'
    )
  } finally {
    refreshing.value = false
  }
}
</script>

<template>
  <FullScreenLoading v-if="isLoading || isProfileLoading || (profile?.role === 'superadmin' && loadingStations)" />
  <div
    v-else
    class="relative flex h-full flex-col overflow-hidden bg-base-100"
    :style="{ '--trace-label-width': labelWidth + 'px' }">
    <TraceViewNavigation
      :status="stationStatus"
      :total-enabled="enabledStations.length"
      :total-disabled="disabledStations.length"
      :page="page"
      :total-page="totalPage"
      :connected="connected"
      :fresh="fresh"
      :visible="channels.length"
      :filter-config="filterConfig"
      :is-settings-open="isSettingOpen"
      @change-status="changeStationStatus"
      @next-page="setPage(page + 1)"
      @prev-page="setPage(page - 1)"
      @open-map="router.push('/station-view')"
      @open-settings="toggleSettingOpen()" />

    <div
      class="flex flex-wrap items-center justify-between gap-2 border-b border-base-300 bg-base-200/40 px-3 py-1.5 text-xs text-base-content/75 sm:px-4">
      <div class="flex flex-wrap items-center gap-3">
        <span class="font-mono font-semibold tabular-nums text-base-content"
          >{{ now.toISOString().slice(11, 19) }} UTC</span
        >
        <span class="hidden text-base-content/50 sm:inline">Skala per kanal</span>
        <span v-if="waitingForPicks || waitingForArrivals" class="text-warning">Menghubungkan penanda…</span>
        <WaveLegend v-else :components="legendComponents" unassociated />
      </div>
      <div class="flex items-center gap-2 max-sm:w-full">
        <input
          v-model="query"
          type="search"
          maxlength="180"
          autocomplete="off"
          aria-label="Filter kode stasiun"
          placeholder="Cari kode, mis. DRS,KDU"
          title="Pisahkan kode stasiun dengan koma"
          class="input input-bordered input-xs w-52 font-mono max-sm:min-w-0 max-sm:flex-1" />
        <span class="max-sm:hidden">Kanal</span>
        <div class="app-segmented" role="group" aria-label="Tampilan kanal">
          <button
            v-for="option in ([
              ['single', 'Z saja', 'Satu kanal vertikal per stasiun'],
              ['overlay', 'Z/N/E tumpuk', 'Z, N dan E tiap stasiun dalam satu baris, amplitudo dinormalisasi per kanal']
            ] as const)"
            :key="option[0]"
            type="button"
            class="app-segment !px-2 !py-0.5 !text-xs max-sm:!px-1.5"
            :class="{ 'app-segment-active': waveLayout === option[0] }"
            :aria-pressed="waveLayout === option[0]"
            :title="option[2]"
            @click="waveLayout = option[0]">
            {{ option[1] }}
          </button>
        </div>
        <span class="max-sm:hidden">Rentang</span>
        <div class="app-segmented" role="group" aria-label="Rentang trace">
          <button
            v-for="duration in [1, 5, 10, 30]"
            :key="duration"
            class="app-segment !px-2 !py-0.5 !text-xs max-sm:!px-1.5"
            :class="{ 'app-segment-active': minutes === duration }"
            :aria-pressed="minutes === duration"
            @click="minutes = duration">
            {{ duration }} mnt
          </button>
        </div>
      </div>
    </div>

    <div id="trace-view-container" ref="container" class="min-h-0 flex-1 overflow-y-auto overflow-x-hidden">
      <StationWaveItem
        v-for="channel in channels"
        :key="channel.stationId + channel.channelName + waveLayout"
        :enabled="stationStatus === 'ENABLED'"
        :socket="socket"
        :channel="channel"
        :overlay-channels="channel.overlayChannels"
        :height="rowHeight"
        :width="width"
        :start-time="start"
        :end-time="end"
        show-toggle
        :read-only="!canWrite || saving || refreshing"
        :x-scale="xScale"
        :filter-config="filterConfig"
        @sample="samples[channel.stationId] = $event"
        @toggle="toggleStation(channel.stationId)" />
      <EmptyState
        v-if="!channels.length"
        class="py-24"
        icon="wi-earthquake"
        :title="
          isError || unavailable
            ? 'Daftar stasiun tidak tersedia'
            : terms.length
              ? 'Tidak ada kanal yang cocok'
              : stationStatus === 'ENABLED'
                ? 'Belum ada kanal aktif'
                : 'Tidak ada kanal nonaktif'
        "
        :description="
          isError || unavailable
            ? 'Periksa koneksi lalu muat ulang halaman.'
            : terms.length
              ? 'Periksa kode stasiun atau hapus filter untuk menampilkan semua kanal.'
              : stationStatus === 'ENABLED'
                ? 'Tambahkan stasiun di Pengaturan → Stasiun, atau aktifkan kanal dari tab Nonaktif.'
                : 'Semua kanal sedang aktif dan ditampilkan di tab Aktif.'
        " />
    </div>
    <div
      v-if="channels.length"
      class="flex h-8 shrink-0 items-center border-t border-base-300 bg-base-200/40 text-[11px] text-base-content/65">
      <div class="px-3 sm:px-4" style="width: var(--trace-label-width)">Waktu sampel (UTC)</div>
      <div class="relative h-full flex-1 font-mono tabular-nums">
        <span
          v-for="tick in ticks"
          :key="tick.time"
          class="absolute top-2 -translate-x-1/2"
          :style="{ left: tick.x + 'px' }"
          >{{ tick.time }}</span
        >
      </div>
    </div>

    <SettingsDrawer
      v-if="isSettingOpen"
      :open="isSettingOpen"
      :max-channels="maxChannels"
      :filter-config="filterConfig"
      @close="toggleSettingOpen()"
      @change-filter-config="filterConfig = $event"
      @change-max-channels="maxChannels = $event" />
  </div>
</template>
