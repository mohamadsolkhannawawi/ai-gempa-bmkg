<script setup lang="ts">
import { getRecordStreamAPI } from '@src/api-service/record-stream'
import { TRACEVIEW_FILTERED_CHANNEL } from '@src/constants/waveform'
import { Arrival } from '@src/types/arrival'
import { Station } from '@src/types/station'
import { getChannelByOrder, getChannelFullName } from '@src/utils/station'
import { newISODate } from '@src/utils/string'
import { themeColor } from '@src/utils/theme-colors'
import { useQuery } from '@tanstack/vue-query'
import { scaleUtc } from 'd3'
import { computed, ref, watchPostEffect } from 'vue'

import { drawRecord } from './record-chart'

defineEmits<{ (e: 'select-station', station: Station): void }>()

const props = defineProps<{
  selected: boolean
  startTime: Date
  endTime: Date
  originTime: Date
  width: number
  station: Station
  arrivals: Arrival[]
  updatedArrivals?: Arrival[]
}>()

const height = 70
const canvas = ref<HTMLCanvasElement>()
const channel = computed(
  () => getChannelByOrder(props.station, TRACEVIEW_FILTERED_CHANNEL) ?? props.station.channel[0] ?? ''
)
const name = computed(() => getChannelFullName(props.station, channel.value))
const request = computed(() => ({
  network: props.station.network,
  station: props.station.code,
  location: props.station.location ?? '',
  channel: channel.value,
  originTime: props.originTime,
  startTime: props.startTime,
  endTime: props.endTime
}))
const { data, isLoading, isError, refetch } = useQuery({
  queryKey: ['record-stream', request],
  enabled: computed(() => Boolean(channel.value)),
  staleTime: 60_000,
  queryFn: ({ signal }) => getRecordStreamAPI({ ...request.value, signal })
})
const hasSamples = ref(false)

watchPostEffect(() => {
  const ctx = canvas.value?.getContext('2d')
  const width = props.width
  if (!ctx || width <= 0) return
  const ratio = Math.min(window.devicePixelRatio || 1, 2)
  ctx.canvas.width = Math.round(width * ratio)
  ctx.canvas.height = height * ratio
  ctx.scale(ratio, ratio)
  const scale = scaleUtc().domain([props.startTime, props.endTime]).range([0, width])
  const visible = !!data.value && drawRecord(ctx, data.value, scale, 0, height)
  hasSamples.value = visible
  if (!visible) return

  const mark = (time: Date, phase: string, updated = false) => {
    const x = scale(time)
    if (!(x >= 0 && x <= width)) return
    const key = phase === 'OT' ? '--pick-generic' : phase === 'P' ? '--pick-p' : '--pick-s'
    ctx.fillStyle = ctx.strokeStyle = themeColor(key, 'currentColor')
    ctx.lineWidth = phase === 'OT' ? 1 : 1.5
    ctx.setLineDash(phase === 'OT' || updated ? [4, 2] : [])
    ctx.beginPath()
    ctx.moveTo(x, 0)
    ctx.lineTo(x, height)
    ctx.stroke()
    ctx.font = 'bold 11px monospace'
    ctx.fillText(updated ? phase + ' baru' : phase, x + 3, phase === 'OT' ? height - 4 : 12)
  }
  mark(props.originTime, 'OT')
  for (const arrival of props.arrivals) mark(newISODate(arrival.timestamp), arrival.phase_type)
  for (const arrival of props.updatedArrivals ?? []) mark(newISODate(arrival.timestamp), arrival.phase_type, true)
})
</script>

<template>
  <div
    class="relative h-[70px] cursor-pointer border-b border-base-content/10"
    :class="{ 'bg-primary/10': selected, 'hover:bg-base-content/5': !selected }"
    @click="$emit('select-station', station)">
    <canvas ref="canvas" class="block h-full w-full" :aria-label="`Rekaman ${name}`" />
    <span
      class="absolute left-1 top-1 rounded bg-base-100/90 px-1 font-mono text-[11px] font-semibold text-base-content"
      >{{ name }}</span
    >
    <div
      v-if="!hasSamples"
      class="absolute inset-x-1 bottom-2 flex items-center justify-center gap-2 text-xs text-base-content/65">
      <template v-if="isLoading"><span class="loading loading-spinner loading-xs" /> Memuat rekaman…</template>
      <span v-else-if="!channel">Kanal tidak tersedia</span>
      <template v-else>
        <span>{{ isError ? 'Gagal memuat rekaman' : 'Rekaman belum tersedia' }}</span>
        <button type="button" class="link link-primary" @click.stop="refetch()">Coba lagi</button>
      </template>
    </div>
  </div>
</template>
