<script setup lang="ts">
import { OLMap } from '@src/components/ol-map'
import useGetProfile from '@src/hooks/use-get-profile'
import usePickingSocket from '@src/hooks/use-picking-socket'
import useStationHealth from '@src/hooks/use-station-health'
import type { WebsocketPickingResponse } from '@src/types/waveform'
import { createStationCluster } from '@src/utils/ol-map'
import { STATION_STATUS_LABEL } from '@src/utils/platform'
import { type MapStation, STATION_COLORS, stationRoster, stationTraceRoute } from '@src/utils/station-map'
import { useMediaQuery, useNow, useToggle } from '@vueuse/core'
import type { Map as OLMapInstance, MapBrowserEvent } from 'ol'
import type { FeatureLike } from 'ol/Feature'
import { fromLonLat } from 'ol/proj'
import { computed, ref, shallowRef, watch } from 'vue'
import { useRouter } from 'vue-router'

import { SelectedStationClusterDrawer } from '../selected-station-cluster-drawer'
import { SelectedStationDrawer } from '../selected-station-drawer'
import { StationPanel } from '../station-panel'

const map = shallowRef<OLMapInstance>()
const selectedStation = shallowRef<MapStation | null>(null)
const selectedStations = shallowRef<MapStation[] | null>(null)
const [isSettingOpen, toggleSettingOpen] = useToggle()
const router = useRouter()
const { data: profile } = useGetProfile()
const { stations, byId, isPending: isStationsLoading, unavailable } = useStationHealth()
const disabledIds = computed(() => profile.value?.disable_stations ?? [])
const isDesktop = useMediaQuery('(min-width: 768px)')
const isListOpen = ref(isDesktop.value)
const stationList = shallowRef<MapStation[]>([])
const signalOf = (station: MapStation) => byId.value.get(station._id)?.status ?? 'unknown'
const stationKey = (station: MapStation) => `${station.network}-${station.code}`

// Keep the last known positions during a short outage. Health still switches to unknown.
watch(
  [stations, unavailable],
  ([rows, failed]) => {
    stationList.value = stationRoster(stationList.value, rows, failed)
  },
  { immediate: true }
)

const now = useNow({ interval: 1000 })
const picks = ref<Record<string, number>>({})
const pickedKeys = computed(() => Object.keys(picks.value))
const picked = (station: MapStation) => !!picks.value[stationKey(station)] && now.value.getSeconds() % 2 === 0

usePickingSocket(({ station, network }: WebsocketPickingResponse) => {
  const key = `${network}-${station}`
  if (stationList.value.some((s) => stationKey(s) === key)) picks.value[key] = Date.now() + 30_000
})

let clusterLayer: ReturnType<typeof createStationCluster>['clusters'] | undefined
watch(now, (current) => {
  if (!pickedKeys.value.length) return
  for (const key of pickedKeys.value) {
    if (picks.value[key] <= current.getTime()) delete picks.value[key]
  }
  clusterLayer?.changed()
})
watch(byId, () => clusterLayer?.changed())

const focusStation = (station: MapStation) => {
  selectedStations.value = null
  selectedStation.value = station
  if (!isDesktop.value) isListOpen.value = false
  map.value?.getView().animate({
    center: fromLonLat([station.longitude, station.latitude]),
    zoom: Math.max(map.value.getView().getZoom() ?? 5, 6),
    duration: 600
  })
}

const navigateToWaveform = () => {
  router.push(selectedStation.value ? stationTraceRoute(selectedStation.value) : '/trace-view')
}

let fitted = false
watch([map, stationList], ([canvas, roster]) => {
  if (!canvas) return
  if (clusterLayer) canvas.removeLayer(clusterLayer)
  selectedStations.value = null
  selectedStation.value = roster.find((s) => s._id === selectedStation.value?._id) ?? null
  const { clusters, clusterSource } = createStationCluster(roster, signalOf, picked)
  clusterLayer = clusters
  canvas.addLayer(clusters)
  const extent = clusterSource.getSource()?.getExtent()
  if (!fitted && roster.length && extent?.every(Number.isFinite)) {
    canvas.getView().fit(extent, { maxZoom: 7, padding: [64, 70, 76, isDesktop.value ? 392 : 48] })
    fitted = true
  }
})

const onMapClick = async (event: MapBrowserEvent<PointerEvent>) => {
  const features = await clusterLayer?.getFeatures(event.pixel)
  const members = features?.[0]?.get('features') as FeatureLike[] | undefined
  if (!members?.length) return
  const matches = members.map((feature) => feature.get('station') as MapStation)
  if (!isDesktop.value) isListOpen.value = false
  selectedStation.value = matches.length === 1 ? matches[0] : null
  selectedStations.value = matches.length > 1 ? matches : null
}
</script>

<template>
  <div class="relative h-full w-full overflow-hidden">
    <OLMap
      :is-settings-open="isSettingOpen"
      @map-created="map = $event"
      @map-click="onMapClick"
      @close-settings="toggleSettingOpen" />

    <StationPanel
      v-if="isListOpen"
      class="absolute z-[999] max-md:inset-x-0 max-md:bottom-0 max-md:max-h-[65%] max-md:rounded-b-none md:bottom-3 md:left-3 md:top-3 md:w-[340px] xl:bottom-[148px]"
      :stations="stationList"
      :disabled-ids="disabledIds"
      :picked-keys="pickedKeys"
      :selected-id="selectedStation?._id"
      :loading="isStationsLoading"
      @select="focusStation"
      @collapse="isListOpen = false" />

    <div
      class="absolute right-3 top-3 z-[999] flex flex-col gap-2"
      :class="{ 'md:right-[444px]': !!selectedStation || !!selectedStations }">
      <button
        class="app-map-btn"
        :class="{ 'app-map-btn-active': isSettingOpen }"
        title="Lapisan peta"
        aria-label="Lapisan peta"
        @click="toggleSettingOpen()">
        <v-icon name="ri-stack-line" />
      </button>
      <button class="app-map-btn" title="Buka Trace" aria-label="Buka Trace" @click="navigateToWaveform">
        <v-icon name="gi-sound-waves" />
      </button>
      <button
        v-if="!isListOpen"
        class="app-map-btn"
        title="Tampilkan daftar stasiun"
        aria-label="Tampilkan daftar stasiun"
        @click="isListOpen = true">
        <v-icon name="fa-list" scale="0.85" />
      </button>
    </div>

    <div
      v-if="!selectedStation && !selectedStations"
      class="app-float absolute bottom-3 right-3 z-[998] flex max-w-[calc(100%-380px)] flex-wrap items-center gap-x-3 gap-y-1.5 px-3 py-2 text-xs text-base-content/80 max-md:hidden">
      <span v-for="(color, status) in STATION_COLORS" :key="status" class="inline-flex items-center gap-1.5">
        <span class="h-3 w-3 rotate-[30deg] rounded-[3px]" :style="{ backgroundColor: color }" />
        {{ status === 'unknown' ? 'Tak diketahui' : STATION_STATUS_LABEL[status] }}
      </span>
      <span class="inline-flex items-center gap-1.5"
        ><span class="h-3 w-3 rounded-[3px] border-2 border-[yellow]" /> Ada pick</span
      >
      <span class="inline-flex items-center gap-1.5" title="Warna klaster mengikuti status terburuk">
        <span class="h-3 w-3 rounded-[3px] bg-base-content/75 text-center text-[8px] leading-3 text-base-100">3</span>
        Klaster
      </span>
    </div>

    <SelectedStationDrawer
      v-if="selectedStation"
      :key="selectedStation._id"
      :station="selectedStation"
      :trace-disabled="disabledIds.includes(selectedStation._id)"
      @close="selectedStation = null" />

    <SelectedStationClusterDrawer
      v-if="selectedStations"
      :stations="selectedStations"
      @select-channel="focusStation"
      @close="selectedStations = null" />
  </div>
</template>
