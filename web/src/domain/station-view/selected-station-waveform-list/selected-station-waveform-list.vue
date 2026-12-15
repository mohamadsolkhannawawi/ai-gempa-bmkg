<script setup lang="ts">
import useArrivalSocket from '@src/hooks/use-arrival-socket'
import { getChannelFullName } from '@src/utils/station'
import type { MapStation as Station } from '@src/utils/station-map'
import { createWaveformSocket } from '@src/utils/waveform-socket'
import { useElementSize, useNow } from '@vueuse/core'
import * as d3 from 'd3'
import { subMinutes } from 'date-fns'
import { computed, onUnmounted, ref } from 'vue'

import { StationWaveItem } from '../../trace-view/station-wave-item'

const { station } = defineProps<{
  station: Station
}>()

const socket = createWaveformSocket({
  transports: ['websocket'],
  autoConnect: true
})

useArrivalSocket()

const CHANNEL_NAME_WIDTH = 50

const isConnected = ref(socket.connected)
const endDate = useNow({ interval: 1000 })
const startDate = computed(() => subMinutes(endDate.value, 30))
const containerRef = ref<HTMLDivElement | null>(null)
const { width: containerWidth } = useElementSize(containerRef)
const width = computed(() => Math.max(1, containerWidth.value - CHANNEL_NAME_WIDTH))
const xScale = computed(() => d3.scaleUtc().domain([startDate.value, endDate.value]).range([0, width.value]))

const channelNames = station.channel.map((channel) => getChannelFullName(station, channel))

socket.on('connect_error', () => {
  isConnected.value = false
})

socket.on('connect', () => {
  isConnected.value = true
})

socket.on('disconnect', () => {
  isConnected.value = false
})

onUnmounted(() => {
  socket.disconnect()
})
</script>

<template>
  <div ref="containerRef">
    <div v-if="!isConnected" class="flex items-center gap-2 px-4 py-6 text-sm text-base-content/60">
      <span class="loading loading-spinner loading-xs" /> Menghubungkan ke stream…
    </div>
    <div v-else class="flex border-y border-base-300">
      <div
        class="border-r border-base-300"
        :style="{ width: `${CHANNEL_NAME_WIDTH}px`, minWidth: `${CHANNEL_NAME_WIDTH}px` }">
        <div
          v-for="channelName in station.channel"
          :key="channelName"
          :style="{ height: '100px' }"
          class="flex flex-col items-center justify-center border-b border-base-300/60 py-1 font-mono text-xs text-base-content/70">
          {{ channelName }}
        </div>
      </div>
      <div class="min-w-0 flex-1 overflow-x-hidden">
        <StationWaveItem
          v-for="channelName in channelNames"
          :key="channelName"
          :socket="socket"
          :channel="{
            channelName,
            stationId: station._id
          }"
          :height="100"
          :width="width"
          :x-scale="xScale"
          :start-time="startDate.getTime()"
          :end-time="endDate.getTime()" />
      </div>
    </div>
  </div>
</template>
