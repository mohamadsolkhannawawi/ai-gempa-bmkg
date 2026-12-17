<script setup lang="ts">
import { getRecordStreamAPI, RecordStreamResponse } from '@src/api-service/record-stream'
import { TimestampAxis } from '@src/domain/trace-view/timestamp-axis'
import { Arrival } from '@src/types/arrival'
import { Station } from '@src/types/station'
import { PhaseType } from '@src/types/waveform'
import { newISODate } from '@src/utils/string'
import { channelColor, phaseColorToken, themeColor } from '@src/utils/theme-colors'
import * as d3 from 'd3'
import { ref, shallowRef, watch } from 'vue'

import { drawRecord } from '../picking-arrival-waveform-item/record-chart'

const WAVEFORM_HEIGHT = 140
const OVERLAY_HEIGHT = 400

export type WaveLayout = 'stacked' | 'overlay'

type ChannelWaveforms = Record<string, RecordStreamResponse | null | 'error' | undefined>
type XScale = d3.ScaleTime<number, number, never>

const props = defineProps<{
  station: Station
  arrivals: {
    p?: Arrival
    s?: Arrival
  }
  updatedArrivals: {
    p?: Arrival
    s?: Arrival
  }
  width: number
  startTime: Date
  endTime: Date
  originTime: Date
  xScale: XScale
  editPhase: PhaseType
  layout?: WaveLayout
}>()

const isOverlay = () => props.layout === 'overlay'
const chartHeight = (station: Station) => (isOverlay() ? OVERLAY_HEIGHT : station.channel.length * WAVEFORM_HEIGHT)

const emits = defineEmits<{
  (e: 'change-phase', timeStamp: Date): void
}>()

const { xScale, width } = props

const canvas = ref<HTMLCanvasElement | null>(null)
const canvasPicker = ref<HTMLCanvasElement | null>(null)
const canvasContextRef = ref<CanvasRenderingContext2D | null>(null)
const canvasPickerContextRef = ref<CanvasRenderingContext2D | null>(null)
const channelWaveforms = shallowRef<ChannelWaveforms>({})
const updatedXScale = ref(xScale)

type MarkerKind = 'pipeline' | 'superseded' | 'corrected' | 'origin'

/** A text label on a light/dark pill so it stays readable over the traces. */
const drawTag = (
  ctx: CanvasRenderingContext2D,
  text: string,
  x: number,
  y: number,
  color: string,
  bold = true,
  side: 'left' | 'right' = 'right'
) => {
  ctx.font = `${bold ? 'bold ' : ''}11px Inter, sans-serif`
  const w = ctx.measureText(text).width + 8
  const left = side === 'left' && x - w - 3 >= 0 ? x - w - 3 : Math.min(x + 3, width - w - 1)
  ctx.globalAlpha = 0.85
  ctx.fillStyle = themeColor('--wave-tag-bg', 'rgba(255, 255, 255, 0.85)')
  ctx.fillRect(left, y - 11, w, 15)
  ctx.globalAlpha = 1
  ctx.fillStyle = color
  ctx.fillText(text, left + 4, y)
}

// Marker language shared with the station list, Trace and Workbench (see components/wave-legend):
// colour = phase (P red, S blue, OT neutral); solid = pipeline result; thick dashed = manual
// correction; a pipeline pick that has been corrected is faded so the new one stands out.
const drawPick = (
  canvasContext: CanvasRenderingContext2D,
  newXScale: XScale,
  position: Date,
  phaseType: PhaseType | 'OT',
  kind: MarkerKind,
  canvasHeight: number
) => {
  const x = newXScale(position)
  if (!(x >= 0 && x <= width)) return

  const color = themeColor(phaseColorToken(phaseType), 'currentColor')
  canvasContext.save()
  canvasContext.setLineDash(kind === 'origin' ? [6, 4] : kind === 'corrected' ? [8, 4] : [])
  canvasContext.globalAlpha = kind === 'superseded' ? 0.35 : 1
  canvasContext.beginPath()
  canvasContext.moveTo(x, 0)
  canvasContext.lineWidth = kind === 'corrected' ? 3 : kind === 'origin' ? 1.5 : 2
  canvasContext.lineTo(x, canvasHeight)
  canvasContext.strokeStyle = color
  canvasContext.stroke()
  canvasContext.restore()

  // OT sits left of its line: the P arrival always follows it on the right
  if (kind === 'origin') drawTag(canvasContext, 'OT', x, canvasHeight - 6, color, true, 'left')
  else if (kind === 'corrected') drawTag(canvasContext, `${phaseType} koreksi`, x, 32, color)
  else drawTag(canvasContext, kind === 'superseded' ? `${phaseType} semula` : phaseType, x, 14, color)
}

// All components of the station in one panel, each in its channel colour and normalised to
// its own amplitude, so the P and S onsets can be compared across Z/N/E at a glance.
const drawOverlay = (
  ctx: CanvasRenderingContext2D,
  newChannelWaveforms: ChannelWaveforms,
  newStation: Station,
  newXScale: XScale
) => {
  ctx.beginPath()
  ctx.moveTo(0, OVERLAY_HEIGHT / 2)
  ctx.lineTo(width, OVERLAY_HEIGHT / 2)
  ctx.lineWidth = 1
  ctx.strokeStyle = themeColor('--wave-grid', 'rgba(255, 255, 255, 0.3)')
  ctx.stroke()

  // vertical last so it sits on top: the P onset is clearest on Z
  const order = [...newStation.channel].sort((a, b) => Number(a.endsWith('Z')) - Number(b.endsWith('Z')))
  const pending: string[] = []
  for (const channel of order) {
    const record = newChannelWaveforms[channel]
    if (record && record !== 'error') {
      ctx.save()
      ctx.globalAlpha = 0.85
      drawRecord(ctx, record, newXScale, 8, OVERLAY_HEIGHT - 16, channelColor(channel))
      ctx.restore()
    } else {
      pending.push(
        `${channel}: ${record === 'error' ? 'gagal dimuat' : record === null ? 'belum tersedia' : 'memuat…'}`
      )
    }
  }

  // channel key, top-left
  ctx.font = 'bold 11px Inter, sans-serif'
  let x = 4
  for (const channel of newStation.channel) {
    const w = ctx.measureText(channel).width + 26
    ctx.fillStyle = themeColor('--wave-tag-bg', 'rgba(255, 255, 255, 0.85)')
    ctx.fillRect(x, 6, w, 17)
    ctx.fillStyle = channelColor(channel)
    ctx.fillRect(x + 5, 12, 12, 4)
    ctx.fillStyle = themeColor('--wave-label', 'white')
    ctx.fillText(channel, x + 21, 19)
    x += w + 4
  }
  if (pending.length) {
    ctx.font = '12px sans-serif'
    ctx.fillStyle = themeColor('--wave-label', 'currentColor')
    ctx.fillText(pending.join(' · '), 8, OVERLAY_HEIGHT - 12)
  }
}

const drawChartDivider = (
  canvasContext: CanvasRenderingContext2D,
  newChannelWaveforms: ChannelWaveforms,
  newStation: Station,
  newXScale: XScale
) => {
  if (isOverlay()) {
    drawOverlay(canvasContext, newChannelWaveforms, newStation, newXScale)
    return
  }
  newStation.channel.forEach((channel, index) => {
    const y = index * WAVEFORM_HEIGHT
    const color = channelColor(channel)

    const waveformData = newChannelWaveforms[channel]
    if (waveformData && waveformData !== 'error') {
      drawRecord(canvasContext, waveformData, newXScale, y, WAVEFORM_HEIGHT, color)
    } else {
      const message =
        waveformData === 'error'
          ? 'Gagal memuat rekaman'
          : waveformData === null
            ? 'Rekaman belum tersedia'
            : 'Memuat rekaman…'
      canvasContext.fillStyle = themeColor('--wave-label', 'currentColor')
      canvasContext.font = '12px sans-serif'
      canvasContext.fillText(message, 46, y + WAVEFORM_HEIGHT / 2 + 10)
    }

    canvasContext.beginPath()
    canvasContext.moveTo(0, y)
    canvasContext.lineWidth = 1
    canvasContext.lineTo(width, y)
    canvasContext.strokeStyle = themeColor('--wave-grid', 'rgba(255, 255, 255, 0.3)')
    canvasContext.stroke()

    // channel name with a swatch of its trace colour, top-left of its row
    canvasContext.font = 'bold 11px Inter, sans-serif'
    const labelWidth = canvasContext.measureText(channel).width + 22
    canvasContext.fillStyle = themeColor('--wave-tag-bg', 'rgba(255, 255, 255, 0.85)')
    canvasContext.fillRect(4, y + 6, labelWidth, 17)
    canvasContext.fillStyle = color
    canvasContext.fillRect(9, y + 13, 10, 3)
    canvasContext.fillStyle = themeColor('--wave-label', 'white')
    canvasContext.fillText(channel, 23, y + 19)
  })
}

const drawPickers = (
  canvasContext: CanvasRenderingContext2D,
  newArrivals: Arrival[],
  newUpdatedArrivals: Arrival[],
  canvasHeight: number,
  newXScale: XScale
) => {
  drawPick(canvasContext, newXScale, new Date(props.originTime), 'OT', 'origin', canvasHeight)

  const corrected = new Set(newUpdatedArrivals.map((arrival) => arrival.phase_type))
  newArrivals.forEach((arrival) => {
    drawPick(
      canvasContext,
      newXScale,
      newISODate(arrival.timestamp),
      arrival.phase_type as PhaseType,
      corrected.has(arrival.phase_type) ? 'superseded' : 'pipeline',
      canvasHeight
    )
  })

  newUpdatedArrivals.forEach((arrival) => {
    drawPick(
      canvasContext,
      newXScale,
      newISODate(arrival.timestamp),
      arrival.phase_type as PhaseType,
      'corrected',
      canvasHeight
    )
  })
}

const clearCanvas = (canvasContext: CanvasRenderingContext2D, canvasHeight: number) => {
  canvasContext.clearRect(0, 0, width, canvasHeight)
}

const drawMousePointer = (
  canvasContext: CanvasRenderingContext2D,
  newXScale: XScale,
  position: Date,
  newArrivals: Arrival[],
  newUpdatedArrivals: Arrival[],
  canvasHeight: number
) => {
  clearCanvas(canvasContext, canvasHeight)
  drawPickers(canvasContext, newArrivals, newUpdatedArrivals, canvasHeight, newXScale)

  const x = newXScale(position)

  // cursor in the colour of the phase a double-click would move, with the UTC time it points at
  canvasContext.save()
  canvasContext.setLineDash([2, 3])
  canvasContext.lineWidth = 1
  canvasContext.beginPath()
  canvasContext.moveTo(x, 0)
  canvasContext.lineTo(x, canvasHeight)
  canvasContext.strokeStyle = themeColor(phaseColorToken(props.editPhase), 'currentColor')
  canvasContext.stroke()
  canvasContext.restore()

  drawTag(
    canvasContext,
    `${props.editPhase} → ${position.toISOString().slice(11, 23)} UTC`,
    x,
    50,
    themeColor('--wave-label', 'currentColor'),
    false
  )
}

const drawChartPicker = (
  newCanvas: HTMLCanvasElement,
  newArrivals: Arrival[],
  newUpdatedArrivals: Arrival[],
  newStation: Station,
  newXScaleProps: XScale
) => {
  const canvasHeight = chartHeight(newStation)
  const d3Canvas = d3.select(newCanvas).attr('width', width).attr('height', canvasHeight)

  let canvasContext = canvasPickerContextRef.value

  if (!canvasContext) {
    canvasContext = d3Canvas.node()!.getContext('2d')!
    canvasPickerContextRef.value = canvasContext
  }

  const addMouseEventHandler = (newXScale: XScale) => {
    d3Canvas.on('mousemove', function (event) {
      const mousePosition = d3.pointer(event)
      const scale = newXScale
      const data = scale.invert(mousePosition[0])

      drawMousePointer(canvasContext, scale, data, newArrivals, newUpdatedArrivals, canvasHeight)
    })

    d3Canvas.on('mouseleave', function () {
      clearCanvas(canvasContext, canvasHeight)
      drawPickers(canvasContext, newArrivals, newUpdatedArrivals, canvasHeight, newXScale)
    })

    d3Canvas.on('dblclick', function (event) {
      const position = d3.pointer(event)
      const scale = newXScale
      const data = scale.invert(position[0])
      const selected = isOverlay()
        ? newStation.channel.find((c) => {
            const r = channelWaveforms.value[c]
            return r && r !== 'error'
          })
        : newStation.channel[Math.floor(position[1] / WAVEFORM_HEIGHT)]
      const record = selected ? channelWaveforms.value[selected] : undefined
      if (!record || record === 'error') return
      const index = Math.round((data.getTime() - newISODate(record.time_start).getTime()) / (1000 * record.delta))
      if (!Number.isFinite(record.waveform[index])) return

      emits('change-phase', data)
    })
  }

  const zoomed = (event: d3.D3ZoomEvent<HTMLCanvasElement, unknown>) => {
    const newXScale = event.transform.rescaleX(xScale)
    updatedXScale.value = newXScale

    clearCanvas(canvasContext, canvasHeight)
    drawPickers(canvasContext, newArrivals, newUpdatedArrivals, canvasHeight, newXScale)
    addMouseEventHandler(newXScale)

    if (canvasContextRef.value) {
      clearCanvas(canvasContextRef.value, canvasHeight)
      drawChartDivider(canvasContextRef.value, channelWaveforms.value, props.station, newXScale)
    }
  }
  const zoom = d3
    .zoom<HTMLCanvasElement, unknown>()
    .scaleExtent([1, 80])
    .extent([
      [0, 0],
      [width - 0, canvasHeight]
    ])
    .translateExtent([
      [0, -Infinity],
      [width - 0, Infinity]
    ])
    .on('zoom', zoomed)

  d3Canvas.call(zoom)

  // disable zoom double click
  d3Canvas.on('dblclick.zoom', null)

  clearCanvas(canvasContext, canvasHeight)
  drawPickers(canvasContext, newArrivals, newUpdatedArrivals, canvasHeight, newXScaleProps)
  addMouseEventHandler(newXScaleProps)
}

const drawChart = (
  newCanvas: HTMLCanvasElement,
  newChannelWaveforms: ChannelWaveforms,
  newStation: Station,
  newXScale: XScale
) => {
  const canvasHeight = chartHeight(newStation)
  const d3Canvas = d3.select(newCanvas).attr('width', width).attr('height', canvasHeight)

  let canvasContext = canvasContextRef.value

  if (!canvasContext) {
    canvasContext = d3Canvas.node()!.getContext('2d')!
    canvasContextRef.value = canvasContext
  }

  clearCanvas(canvasContext, canvasHeight)
  drawChartDivider(canvasContext, newChannelWaveforms, newStation, newXScale)
}

watch(
  [() => props.station, () => props.startTime, () => props.endTime],
  ([station, startTime, endTime], _, onCleanup) => {
    const controller = new AbortController()
    const { signal } = controller
    onCleanup(() => controller.abort())
    channelWaveforms.value = {}
    for (const channel of station.channel) {
      getRecordStreamAPI({
        network: station.network,
        station: station.code,
        channel,
        location: station.location,
        originTime: props.originTime,
        startTime,
        endTime,
        signal
      })
        .then((record) => {
          if (!signal.aborted) channelWaveforms.value = { ...channelWaveforms.value, [channel]: record }
        })
        .catch(() => {
          if (!signal.aborted) channelWaveforms.value = { ...channelWaveforms.value, [channel]: 'error' }
        })
    }
  },
  { immediate: true }
)

watch(
  [canvasPicker, () => props.arrivals, () => props.updatedArrivals, () => props.station, () => props.layout],
  ([newCanvasPicker, newArrivals, newUpdatedArrivals, newStation]) => {
    if (!newCanvasPicker) return

    const chartArrivals: Arrival[] = []
    if (newArrivals.p) chartArrivals.push(newArrivals.p)
    if (newArrivals.s) chartArrivals.push(newArrivals.s)

    const updatedChartArrivals: Arrival[] = []
    if (newUpdatedArrivals.p) updatedChartArrivals.push(newUpdatedArrivals.p)
    if (newUpdatedArrivals.s) updatedChartArrivals.push(newUpdatedArrivals.s)

    drawChartPicker(newCanvasPicker, chartArrivals, updatedChartArrivals, newStation, updatedXScale.value)
  },
  { deep: true }
)

watch([canvas, channelWaveforms, () => props.layout], ([newCanvas, newChannelWaveforms]) => {
  if (!newCanvas) return
  drawChart(newCanvas, newChannelWaveforms, props.station, updatedXScale.value)
})
</script>

<template>
  <div class="h-[420px] overflow-y-scroll relative">
    <canvas ref="canvas" class="w-full cursor-pointer" />
    <canvas ref="canvasPicker" class="w-full absolute top-0 left-0" />
  </div>
  <TimestampAxis
    :updated-x-scale="updatedXScale"
    :width="width"
    :start-time="startTime.getTime()"
    :end-time="endTime.getTime()" />
</template>
