<script setup lang="ts">
import useHistoryPickList, { markerTime } from '@src/hooks/use-history-pick-list'
import type { StationWaveForm } from '@src/types/waveform'
import { createBandpassFilter } from '@src/utils/filter'
import { channelColor, channelColorToken, channelComponent, themeColor } from '@src/utils/theme-colors'
import type * as d3 from 'd3'
import type { Socket } from 'socket.io-client'
import { computed, onMounted, onUnmounted, ref, shallowRef, watch } from 'vue'

import { mergePackets, SAMPLE_FRESH_MS, SAMPLE_OFFLINE_MS } from './utils'

const props = defineProps<{
  channel: { channelName: string; stationId: string }
  startTime: number
  endTime: number
  height: number
  width: number
  socket: Socket
  xScale: d3.ScaleTime<number, number, never>
  filterConfig?: { low: number; high: number }
  showToggle?: boolean
  readOnly?: boolean
  enabled?: boolean
  /** Other components of the same station (e.g. HHN, HHE) drawn over the main channel. */
  overlayChannels?: string[]
}>()

const emit = defineEmits<{
  (e: 'toggle'): void
  (e: 'sample', end: number): void
}>()

const { channel, socket } = props
const { channelName } = channel
const stationKey = channelName.split('.').slice(0, 2).join('.')
const { refetch, isError } = useHistoryPickList(channel.stationId, stationKey)
// Main channel first; overlay channels are fixed for the life of the row (the parent re-keys
// the row when the layout changes).
const streamNames = [channelName, ...(props.overlayChannels ?? []).filter((name) => name !== channelName)]
const isOverlay = streamNames.length > 1
const streams = shallowRef<Record<string, StationWaveForm[]>>({})
const packets = computed(() => streams.value[channelName] ?? [])
const canvas = ref<HTMLCanvasElement>()
const connected = ref(socket.connected)
const loaded = ref(false)
const metrics = ref<{ max: string; mean: string }>()
const latest = computed(() => packets.value.reduce((time, packet) => Math.max(time, Date.parse(packet.endtime)), 0))
const age = computed(() => Math.max(0, props.endTime - latest.value))
const label = computed(() => {
  if (!connected.value) return 'Terputus'
  if (!loaded.value) return 'Menunggu'
  if (!latest.value || age.value > SAMPLE_OFFLINE_MS) return 'Offline'
  if (age.value > SAMPLE_FRESH_MS) return 'Terlambat'
  return 'Online'
})
const timeText = computed(() => (latest.value ? new Date(latest.value).toISOString().slice(11, 19) : '—'))
const delay = computed(() =>
  age.value < 60_000 ? Math.floor(age.value / 1000) + ' dtk' : Math.floor(age.value / 60_000) + ' mnt'
)
const statusTitle = computed(() =>
  latest.value
    ? `${label.value} · Akhir sampel ${new Date(latest.value).toISOString()} · Jeda ${delay.value}`
    : label.value
)
const filterSegments = (list: StationWaveForm[]) => {
  let process: ReturnType<typeof createBandpassFilter> | undefined
  let lastEnd = -Infinity
  let lastRate = 0
  return list.map((packet) => {
    const { waveform, sampling_rate: rate } = packet
    const filter = props.filterConfig
    const start = Date.parse(packet.starttime)
    const delta = packet.delta * 1000
    if (rate !== lastRate || start <= lastEnd || start - lastEnd > 2 * delta) {
      process = filter && filter.high < rate / 2 ? createBandpassFilter(rate, filter.low, filter.high) : undefined
    }
    lastEnd = Date.parse(packet.endtime)
    lastRate = rate
    return { samples: process ? process(waveform) : waveform, start, delta }
  })
}
const segmentsByStream = computed(() =>
  streamNames.map((name) => ({ name, segments: filterSegments(streams.value[name] ?? []) }))
)

watch(latest, (end) => emit('sample', end))

const merge = (name: string, data: StationWaveForm[]) => {
  streams.value = { ...streams.value, [name]: mergePackets(streams.value[name] ?? [], data, Date.now()) }
}
const handlers = streamNames.map((name) => ({
  name,
  snapshot: (data: StationWaveForm[]) => {
    if (name === channelName) loaded.value = true
    merge(name, data)
  },
  delta: (data: StationWaveForm[]) => merge(name, data)
}))

const subscribe = () => {
  connected.value = true
  for (const name of streamNames) socket.emit('waveform', name)
}
const onReconnect = () => {
  subscribe()
  if (loaded.value) void refetch({ cancelRefetch: false })
}
const onDisconnect = () => {
  connected.value = false
}

onMounted(() => {
  for (const h of handlers) {
    socket.on(`data-${h.name}`, h.snapshot)
    socket.on(`delta-${h.name}`, h.delta)
  }
  socket.on('connect', onReconnect)
  socket.on('disconnect', onDisconnect)
  if (socket.connected) subscribe()
})

onUnmounted(() => {
  for (const h of handlers) {
    socket.off(`data-${h.name}`, h.snapshot)
    socket.off(`delta-${h.name}`, h.delta)
  }
  socket.off('connect', onReconnect)
  socket.off('disconnect', onDisconnect)
  if (socket.connected) for (const name of streamNames) socket.emit('unwatch_waveform', name)
})

function draw() {
  const { width, height, startTime, endTime, xScale } = props
  if (!canvas.value || width < 1 || height < 1) return
  const ctx = canvas.value.getContext('2d')
  if (!ctx) return
  const ratio = Math.min(window.devicePixelRatio || 1, 2)
  const pixelWidth = Math.round(width * ratio)
  const pixelHeight = Math.round(height * ratio)
  if (canvas.value.width !== pixelWidth) canvas.value.width = pixelWidth
  if (canvas.value.height !== pixelHeight) canvas.value.height = pixelHeight
  ctx.setTransform(ratio, 0, 0, ratio, 0, 0)
  ctx.clearRect(0, 0, width, height)
  ctx.strokeStyle = themeColor('--wave-grid', 'transparent')
  ctx.lineWidth = 1
  ctx.beginPath()
  for (const tick of xScale.ticks(Math.max(2, Math.floor(width / 100)))) {
    const x = Math.round(xScale(tick)) + 0.5
    ctx.moveTo(x, 0)
    ctx.lineTo(x, height)
  }
  ctx.moveTo(0, height / 2)
  ctx.lineTo(width, height / 2)
  ctx.stroke()

  // Clip using the current time range, not the range when the component first mounted.
  // Each stream is scaled to its own range; in overlay the vertical component is drawn last (on top).
  const pxPerMs = width / (endTime - startTime)
  const ordered = [...segmentsByStream.value].sort(
    (a, b) => Number(channelComponent(a.name) === 'Z') - Number(channelComponent(b.name) === 'Z')
  )
  let mainMetrics: { max: string; mean: string } | undefined
  for (const { name, segments } of ordered) {
    const visible = []
    let max = -Infinity
    let min = Infinity
    let sum = 0
    let count = 0
    let previous = -Infinity
    for (const { start, delta, samples } of segments) {
      const first = Math.max(0, Math.ceil((startTime - start) / delta), Math.floor((previous - start) / delta) + 1)
      const last = Math.min(samples.length - 1, Math.floor((endTime - start) / delta))
      if (first > last) continue
      const gap = start + first * delta - previous > delta * 2
      visible.push({ start, delta, samples, first, last, gap })
      for (let i = first; i <= last; i++) {
        const value = samples[i]
        max = Math.max(max, value)
        min = Math.min(min, value)
        sum += value
        count++
      }
      previous = start + last * delta
    }
    if (!count || !Number.isFinite(sum)) continue
    if (name === channelName) mainMetrics = { max: String(+max.toFixed(1)), mean: String(+(sum / count).toFixed(1)) }
    const gain = (height - 20) / (max - min || 1)
    const middle = (min + max) / 2
    ctx.save()
    ctx.globalAlpha = isOverlay ? 0.85 : 1
    ctx.strokeStyle = channelColor(name)
    ctx.beginPath()
    for (const { start, delta, samples, first, last, gap } of visible) {
      for (let i = first; i <= last; i++) {
        const x = (start + delta * i - startTime) * pxPerMs
        const y = height / 2 - (samples[i] - middle) * gain
        if (i === first && gap) ctx.moveTo(x, y)
        else ctx.lineTo(x, y)
      }
    }
    ctx.stroke()
    ctx.restore()
  }
  metrics.value = mainMetrics
  if (!mainMetrics) return

  const markers = window.socketData[stationKey]
  if (!markers) return
  const marker = (timestamp: string, name: string, color: '--pick-p' | '--pick-s' | '--pick-generic') => {
    const time = markerTime(timestamp)
    if (!(time >= startTime && time <= endTime)) return
    const x = xScale(time)
    ctx.strokeStyle = ctx.fillStyle = themeColor(color, 'currentColor')
    ctx.beginPath()
    ctx.moveTo(x, 0)
    ctx.lineTo(x, height)
    ctx.stroke()
    ctx.font = 'bold 11px monospace'
    ctx.fillText(name, x + 3, 12)
  }
  for (const pick of Object.values(markers.picks)) {
    if (!markers.arrivals[pick._id]) marker(pick.timestamp, 'P?', '--pick-generic')
  }
  for (const arrival of Object.values(markers.arrivals).flat()) {
    marker(arrival.timestamp, arrival.phase_type, arrival.phase_type === 'S' ? '--pick-s' : '--pick-p')
  }
}

watch([canvas, segmentsByStream, () => props.xScale, () => props.width, () => props.height, () => props.endTime], draw, {
  flush: 'post'
})
</script>

<template>
  <div class="flex border-b border-base-300/70" :style="{ height: height + 'px' }">
    <div
      v-if="showToggle"
      class="flex shrink-0 flex-col justify-center gap-1 border-r border-base-300 bg-base-200/30 px-2 sm:px-4"
      style="width: var(--trace-label-width)">
      <div class="flex items-center justify-between gap-1">
        <strong :title="channelName" class="flex min-w-0 items-center gap-1 font-mono text-xs sm:text-sm"
          ><i class="h-0.5 w-3 shrink-0 rounded-full" :style="{ background: `var(${channelColorToken(channelName)})` }" /><span
            class="truncate"
            >{{ channelName }}</span
          ></strong
        >
        <input
          :checked="enabled"
          :disabled="readOnly"
          type="checkbox"
          class="toggle toggle-success toggle-xs max-sm:scale-75"
          :aria-label="enabled ? `Nonaktifkan ${channelName}` : `Aktifkan ${channelName}`"
          @click.prevent="$emit('toggle')" />
      </div>
      <div
        class="flex flex-wrap items-center gap-x-1.5 text-[11px] tabular-nums text-base-content/75"
        :title="statusTitle">
        <span
          class="inline-flex items-center gap-1 font-medium"
          :class="{
            'text-success': label === 'Online',
            'text-warning': label === 'Terlambat',
            'text-error': label === 'Terputus'
          }">
          <span class="h-1.5 w-1.5 rounded-full bg-current" />{{ label }}
        </span>
        <span v-if="latest">{{ delay }}</span>
      </div>
      <div v-if="isOverlay" class="flex flex-wrap gap-x-2 font-mono text-[11px] text-base-content/75">
        <span v-for="name in streamNames" :key="name" class="inline-flex items-center gap-1"
          ><i class="h-0.5 w-2.5 rounded-full" :style="{ background: `var(${channelColorToken(name)})` }" />{{
            name.split('.').pop()
          }}</span
        >
      </div>
      <div v-if="latest && (!isOverlay || height >= 110)" class="text-[11px] tabular-nums text-base-content/70">
        {{ timeText }} UTC
      </div>
      <div v-if="metrics && height >= 102" class="flex flex-wrap gap-x-2 text-[11px] tabular-nums text-base-content/60 max-sm:hidden">
        <span>Maks {{ metrics.max }}</span><span>Rerata {{ metrics.mean }}</span>
      </div>
    </div>
    <div class="relative min-w-0 flex-1 overflow-hidden">
      <canvas ref="canvas" class="block h-full w-full" :aria-label="`${channelName} · ${statusTitle}`" />
      <div v-if="!metrics" class="absolute inset-0 flex items-center justify-center text-xs text-base-content/60">
        <span class="bg-base-100 px-2 text-center">{{
          !connected ? 'Menghubungkan kembali…' : loaded ? 'Belum ada sampel dalam rentang ini' : 'Menunggu sampel…'
        }}</span>
      </div>
      <span v-if="isError" class="absolute right-1 top-0 bg-base-100 px-1 text-[11px] text-warning"
        >Riwayat fase tidak tersedia</span
      >
    </div>
  </div>
</template>
