<script setup lang="ts">
import { getRecordStreamAPI } from '@src/api-service/record-stream'
import { TRACEVIEW_FILTERED_CHANNEL } from '@src/constants/waveform'
import { Arrival } from '@src/types/arrival'
import { Station } from '@src/types/station'
import { getChannelByOrder, getChannelFullName } from '@src/utils/station'
import { newISODate } from '@src/utils/string'
import { channelColor, channelColorToken, phaseColorToken, themeColor } from '@src/utils/theme-colors'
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
  const visible = !!data.value && drawRecord(ctx, data.value, scale, 0, height, channelColor(channel.value))
  hasSamples.value = visible
  if (!visible) return

  // same marker language as the phase editor: colour = phase, thick dashed = manual correction,
  // a corrected pipeline pick is faded, OT is a thin neutral dashed line
  const mark = (time: Date, phase: string, kind: 'origin' | 'pipeline' | 'superseded' | 'corrected') => {
    const x = scale(time)
    if (!(x >= 0 && x <= width)) return
    ctx.save()
    ctx.fillStyle = ctx.strokeStyle = themeColor(phaseColorToken(phase), 'currentColor')
    ctx.globalAlpha = kind === 'superseded' ? 0.35 : 1
    ctx.lineWidth = kind === 'origin' ? 1 : kind === 'corrected' ? 2.5 : 1.5
    ctx.setLineDash(kind === 'origin' ? [4, 3] : kind === 'corrected' ? [6, 3] : [])
    ctx.beginPath()
    ctx.moveTo(x, 0)
    ctx.lineTo(x, height)
    ctx.stroke()
    ctx.font = 'bold 11px Inter, sans-serif'
    const text = kind === 'corrected' ? phase + ' koreksi' : phase
    ctx.fillText(text, x + 3, kind === 'origin' ? height - 4 : kind === 'corrected' ? 26 : 12)
    ctx.restore()
  }
  const corrected = new Set((props.updatedArrivals ?? []).map((arrival) => arrival.phase_type))
  mark(props.originTime, 'OT', 'origin')
  for (const arrival of props.arrivals)
    mark(
      newISODate(arrival.timestamp),
      arrival.phase_type,
      corrected.has(arrival.phase_type) ? 'superseded' : 'pipeline'
    )
  for (const arrival of props.updatedArrivals ?? [])
    mark(newISODate(arrival.timestamp), arrival.phase_type, 'corrected')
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
      ><i
        class="mr-1 inline-block h-0.5 w-3 rounded-full align-middle"
        :style="{ background: `var(${channelColorToken(channel)})` }" />{{ name }}</span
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
