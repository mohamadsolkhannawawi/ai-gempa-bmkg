<script setup lang="ts">
import { TierBadges } from '@src/components/tier-badges'
import { WaveLegend } from '@src/components/wave-legend'
import { TRACEVIEW_FILTERED_CHANNEL } from '@src/constants/waveform'
import { usePickerStore } from '@src/stores/picker'
import { Arrival } from '@src/types/arrival'
import { EarthQuakeEvent } from '@src/types/event'
import { Station } from '@src/types/station'
import { OrderPhaseType, PhaseType } from '@src/types/waveform'
import { newISODate } from '@src/utils/string'
import { ChannelComponent, channelComponent } from '@src/utils/theme-colors'
import { useStorage } from '@vueuse/core'
import * as d3 from 'd3'
import { addMilliseconds, addMinutes, differenceInMilliseconds, differenceInMinutes, subMinutes } from 'date-fns'
import { intersection, union } from 'lodash'
import { computed, ref, watch } from 'vue'
import { RouterLink, useRouter } from 'vue-router'

import { ArrivalPickerWaveformItem } from '../arrival-picker-waveform-item'
import { PickingArrivalWaveformItem } from '../picking-arrival-waveform-item'
import { PickingFilter } from '../picking-filter'

interface SelectedArrival {
  p?: Arrival
  s?: Arrival
}

interface StationAndArrival {
  station: Station
  arrivals: SelectedArrival
  updatedArrivals: SelectedArrival
}

type PickId = string

const { event } = defineProps<{
  event: EarthQuakeEvent
}>()

const router = useRouter()

// Back to the event's Location tab (router.back() could leave the Locator entirely on a direct link).
const goBack = () => {
  router.push(`/origin-locator-view/location/${event._id}`)
}

const pickerStore = usePickerStore()

const container = ref<HTMLDivElement | null>(null)
const arrivals = computed(() => event.arrivals ?? [])
const originTime = newISODate(event.cluster_detail[0].origin_time)
const startTime = ref<Date | null>(null)
const endTime = ref<Date | null>(null)
const diffTime = ref<number | null>(null)
const width = ref<number | null>(null)
const xScale = ref<d3.ScaleTime<number, number, never> | null>(null)
const selectedPhase = ref<PhaseType>('P')
// separate rows per channel, or all channels overlaid in one panel (remembered per browser)
const waveLayout = useStorage<'stacked' | 'overlay'>('seisra-phase-editor-layout', 'stacked')
const orderPhase = ref<OrderPhaseType>('OT')
const arrivalByPickId = ref<Record<PickId, StationAndArrival>>({})
const selectedPickId = ref<PickId | null>(null)
const selectedArrivalByPickId = ref<StationAndArrival | null>(null)

const selectedStation = computed<Station | null>(() => {
  if (!selectedArrivalByPickId.value) return null
  const station = selectedArrivalByPickId.value.station
  const firstChannels = intersection(station.channel, TRACEVIEW_FILTERED_CHANNEL)
  const otherChannels = union(firstChannels, station.channel)

  return {
    ...station,
    channel: otherChannels.slice(0, 3)
  }
})

const legendComponents = computed(() =>
  (selectedStation.value?.channel ?? [])
    .map(channelComponent)
    .filter((c): c is ChannelComponent => Boolean(c))
    .filter((c, i, all) => all.indexOf(c) === i)
)

const getMinDateBetween = (dateA: number, dateB?: string) => {
  if (!dateB) return dateA
  return newISODate(dateB).getTime() < dateA ? newISODate(dateB).getTime() : dateA
}

const firstPoint = computed(() => {
  const values = Object.values(arrivalByPickId.value)

  let firstP = Infinity
  let firstS = Infinity

  for (const value of values) {
    firstP = getMinDateBetween(firstP, value.arrivals.p?.timestamp)
    firstS = getMinDateBetween(firstS, value.arrivals.s?.timestamp)
  }

  return {
    firstP,
    firstS
  }
})

const joinPSArrival = ({ p, s }: SelectedArrival): Arrival[] => {
  const joinedArrivals: Arrival[] = []
  if (p) joinedArrivals.push(p)
  if (s) joinedArrivals.push(s)
  return joinedArrivals
}

const onConfirm = () => {
  const arrivalWithUpdatedPick: Record<PickId, SelectedArrival> = {}

  Object.keys(arrivalByPickId.value)
    .filter((pickId) => Object.keys(arrivalByPickId.value[pickId]?.updatedArrivals ?? {}).length > 0)
    .forEach((pickId) => {
      arrivalWithUpdatedPick[pickId] = arrivalByPickId.value[pickId].updatedArrivals
    })

  pickerStore.updateEventPick({
    [event._id]: arrivalWithUpdatedPick
  })

  goBack()
}

const onSelectStation = (pickId: PickId) => {
  selectedArrivalByPickId.value = arrivalByPickId.value[pickId]
  selectedPickId.value = pickId
}

// Only a phase the pipeline found can be moved: a correction keeps the arrival's other fields.
const canEditPhase = computed(() =>
  Boolean(selectedArrivalByPickId.value?.arrivals[selectedPhase.value === 'P' ? 'p' : 's'])
)

const onChangePhase = (date: Date) => {
  if (!selectedPickId.value || !selectedArrivalByPickId.value) return

  const key = selectedPhase.value === 'P' ? 'p' : 's'
  const base = arrivalByPickId.value[selectedPickId.value].arrivals[key]
  if (!base) return

  const newUpdatedArrival = { ...arrivalByPickId.value[selectedPickId.value] }
  newUpdatedArrival.updatedArrivals[key] = {
    ...base,
    phase_type: selectedPhase.value,
    timestamp: date.toISOString()
  }

  arrivalByPickId.value[selectedPickId.value] = newUpdatedArrival
  selectedArrivalByPickId.value = newUpdatedArrival
}

const getStartTimeByPhase = (stationAndArrival: StationAndArrival) => {
  const firstP = firstPoint.value.firstP
  const firstS = firstPoint.value.firstS
  const arrivalP = stationAndArrival.arrivals.p?.timestamp
  const arrivalS = stationAndArrival.arrivals.s?.timestamp

  if (orderPhase.value === 'P' && firstP !== Infinity && arrivalP && diffTime.value) {
    const diffStartTime = differenceInMilliseconds(newISODate(arrivalP), new Date(firstP))
    return subMinutes(addMilliseconds(firstP, diffStartTime), diffTime.value / 3)
  }

  if (orderPhase.value === 'S' && firstS !== Infinity && arrivalS && diffTime.value) {
    const diffStartTime = differenceInMilliseconds(newISODate(arrivalS), new Date(firstS))
    return subMinutes(addMilliseconds(firstS, diffStartTime), diffTime.value / 3)
  }

  return startTime.value!
}

watch([container, startTime, endTime], ([newContainer, newStartTime, newEndTime]) => {
  if (newContainer && newStartTime && newEndTime) {
    const newWidth = newContainer.clientWidth
    width.value = newWidth
    xScale.value = d3.scaleUtc().domain([newStartTime.getTime(), newEndTime.getTime()]).range([0, newWidth])
  }
})

watch(
  [arrivals, () => pickerStore.events[event._id]],
  ([newArrivals, updatedPicker]) => {
    if (newArrivals.length > 0) {
      const allTimestamps = newArrivals.map((arrival) => newISODate(arrival.timestamp).getTime())
      const max = Math.max(...allTimestamps)
      const min = Math.min(...allTimestamps)

      startTime.value = subMinutes(new Date(min), 3)
      endTime.value = addMinutes(new Date(max), 3)
      diffTime.value = differenceInMinutes(endTime.value, startTime.value)

      arrivalByPickId.value = newArrivals.reduce<Record<PickId, StationAndArrival>>((curr, arrival) => {
        const pickId = arrival.pick_details?._id
        const isP = arrival.phase_type === 'P'

        if (!pickId) {
          return curr
        }

        if (!curr[pickId]) {
          curr[pickId] = {
            station: arrival.station_details,
            arrivals: {},
            updatedArrivals: {
              ...updatedPicker?.[pickId]
            }
          }
        }

        if (isP) {
          curr[pickId].arrivals['p'] = arrival
        } else {
          curr[pickId].arrivals['s'] = arrival
        }

        return curr
      }, {})
    }
  },
  { immediate: true }
)

watch(
  arrivalByPickId,
  (newArrivalByPickId) => {
    if (!selectedArrivalByPickId.value) {
      const keys = Object.keys(newArrivalByPickId)
      if (keys.length > 0) {
        selectedArrivalByPickId.value = newArrivalByPickId[keys[0]]
        selectedPickId.value = keys[0]
      }
    }
  },
  { immediate: true }
)
</script>

<template>
  <section class="app-card flex flex-col overflow-hidden">
    <div class="border-b border-base-300 px-4 py-3">
      <PickingFilter
        v-model:phase="selectedPhase"
        :order-phase="orderPhase"
        @confirm="onConfirm()"
        @close="goBack()"
        @change-order-phase="(newPhase) => (orderPhase = newPhase)" />
    </div>
    <!-- Which pipeline made these arrivals (PRD FR-R1), and why S may be missing (FR-R2) -->
    <div v-if="event.execution_meta" class="flex flex-wrap items-center gap-2 border-b border-base-300 px-4 py-2 text-xs text-base-content/70">
      <TierBadges :meta="event.execution_meta" compact />
      <span v-if="event.execution_meta.stages_skipped.includes('phase_arrival')">
        Phase Arrival tidak aktif: waktu tiba P diambil dari P-Pick dan fase S tidak dihitung.
        <RouterLink to="/config/pipeline" class="link link-primary">Atur pipeline</RouterLink>
      </span>
    </div>

    <div ref="container" class="w-full">
      <div v-if="!!width && !!xScale && startTime && endTime && diffTime" class="w-full">
        <div v-if="selectedArrivalByPickId && !!selectedStation" class="w-full border-b border-base-300">
          <div class="flex flex-wrap items-center justify-between gap-2 px-4 pt-3 text-xs text-base-content/60">
            <span class="app-section-title">Editor fase · {{ selectedStation.code }}</span>
            <span v-if="canEditPhase"
              >Klik dua kali pada waveform untuk memindahkan pick
              <strong :style="{ color: `var(--pick-${selectedPhase.toLowerCase()})` }">{{ selectedPhase }}</strong></span
            >
            <span v-else class="text-warning"
              >Stasiun ini tidak punya fase {{ selectedPhase }} untuk dikoreksi. Pilih fase lain atau stasiun lain.</span
            >
          </div>
          <div class="flex flex-wrap items-center justify-between gap-2 px-4 pb-2 pt-1.5">
            <WaveLegend :components="legendComponents" origin corrected cursor="Kursor waktu (UTC)" />
            <div class="flex items-center gap-2">
              <span class="text-xs text-base-content/60">Tampilan kanal</span>
              <div class="app-segmented" role="group" aria-label="Tampilan kanal">
                <button
                  v-for="option in ([
                    ['stacked', 'Terpisah', 'Satu baris per kanal'],
                    ['overlay', 'Tumpuk', 'Semua kanal dalam satu panel, amplitudo dinormalisasi per kanal']
                  ] as const)"
                  :key="option[0]"
                  type="button"
                  class="app-segment !px-2.5 !py-1 text-xs"
                  :class="{ 'app-segment-active': waveLayout === option[0] }"
                  :aria-pressed="waveLayout === option[0]"
                  :title="option[2]"
                  @click="waveLayout = option[0]">
                  {{ option[1] }}
                </button>
              </div>
            </div>
          </div>
          <ArrivalPickerWaveformItem
            :width="width"
            :x-scale="xScale"
            :station="selectedStation"
            :origin-time="originTime"
            :start-time="startTime"
            :end-time="endTime"
            :arrivals="selectedArrivalByPickId.arrivals"
            :updated-arrivals="selectedArrivalByPickId.updatedArrivals"
            :edit-phase="selectedPhase"
            :layout="waveLayout"
            @change-phase="onChangePhase" />
        </div>
        <div v-else class="border-b border-base-300 px-4 py-6 text-center text-sm text-base-content/60">
          Pilih stasiun di bawah untuk membuka editor fase.
        </div>

        <div class="px-4 pb-1 pt-3"><span class="app-section-title">Stasiun ({{ Object.keys(arrivalByPickId).length }})</span></div>
        <div class="max-h-[320px] w-full overflow-y-auto">
          <PickingArrivalWaveformItem
            v-for="pickId in Object.keys(arrivalByPickId)"
            :key="pickId"
            :selected="selectedPickId === pickId"
            :width="width"
            :origin-time="originTime"
            :start-time="getStartTimeByPhase(arrivalByPickId[pickId])"
            :end-time="addMinutes(getStartTimeByPhase(arrivalByPickId[pickId]), diffTime)"
            :station="arrivalByPickId[pickId].station"
            :arrivals="joinPSArrival(arrivalByPickId[pickId].arrivals)"
            :updated-arrivals="joinPSArrival(arrivalByPickId[pickId].updatedArrivals)"
            @select-station="onSelectStation(pickId)" />
        </div>
      </div>
    </div>
  </section>
</template>
