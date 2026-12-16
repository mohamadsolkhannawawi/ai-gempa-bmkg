<script setup lang="ts">
import { RunTrace, WaveMarker } from '@src/types/platform'
import { formatTimeUTC, newISODate } from '@src/utils/string'
import { computed } from 'vue'

// One station of a Workbench run input: Z/N/E traces with the P (--pick-p) and S (--pick-s)
// times each run found (DESIGN §6.4). Run B markers are dashed.
const props = defineProps<{ trace: RunTrace; markers: WaveMarker[] }>()

const W = 1000
const ROW = 56
const COMPONENTS = ['Z', 'N', 'E'] as const
const rows = computed(() => COMPONENTS.filter((c) => props.trace.components[c]))
const span = computed(() => {
  const parts = rows.value.map((c) => props.trace.components[c]!)
  const start = Math.min(...parts.map((p) => newISODate(p.start).getTime()))
  const end = Math.max(...parts.map((p) => newISODate(p.start).getTime() + p.data.length * p.delta * 1000))
  return { start, end: Math.max(end, start + 1) }
})
const x = (ms: number) => ((ms - span.value.start) / (span.value.end - span.value.start)) * W

const paths = computed(() =>
  rows.value.map((c, row) => {
    const part = props.trace.components[c]!
    const t0 = newISODate(part.start).getTime()
    const peak = Math.max(...part.data.map(Math.abs), 1e-9)
    const mid = part.data.reduce((a, b) => a + b, 0) / Math.max(part.data.length, 1)
    const y = (v: number) => row * ROW + ROW / 2 - ((v - mid) / peak) * (ROW / 2 - 4)
    const d = part.data.map((v, i) => `${i ? 'L' : 'M'}${x(t0 + i * part.delta * 1000).toFixed(1)},${y(v).toFixed(1)}`).join('')
    return { c, d }
  })
)
const lines = computed(() =>
  props.markers
    .map((m) => ({ ...m, at: x(newISODate(m.time).getTime()) }))
    .filter((m) => m.at >= 0 && m.at <= W)
)
// the dashed-line legend only matters when run B markers are drawn (A/B comparison)
const hasRunB = computed(() => props.markers.some((m) => m.run))
const height = computed(() => rows.value.length * ROW)
const clock = (ms: number) => new Date(ms).toISOString().slice(11, 19)
</script>

<template>
  <figure class="w-full">
    <svg
:viewBox="`0 0 ${W} ${height}`" preserveAspectRatio="none" class="h-44 w-full" role="img"
      :aria-label="`Rekaman ${trace.station} dengan waktu tiba P dan S tiap run`">
      <g v-for="(p, i) in paths" :key="p.c">
        <line x1="0" :x2="W" :y1="i * ROW + ROW / 2" :y2="i * ROW + ROW / 2" class="stroke-base-content/10" vector-effect="non-scaling-stroke" />
        <path :d="p.d" fill="none" class="stroke-base-content/70" stroke-width="1" vector-effect="non-scaling-stroke" />
        <text x="4" :y="i * ROW + 12" class="fill-base-content/60 text-[11px]">{{ p.c }}</text>
      </g>
      <g v-for="(m, i) in lines" :key="i">
        <title>{{ m.phase }} · {{ formatTimeUTC(m.time, true) }} UTC{{ hasRunB ? (m.run ? ' · B' : ' · A') : '' }}</title>
        <line
          :x1="m.at" :x2="m.at" y1="0" :y2="height" stroke-width="2"
          :stroke="m.phase === 'P' ? 'var(--pick-p)' : 'var(--pick-s)'" :stroke-dasharray="m.run ? '6 4' : undefined"
          vector-effect="non-scaling-stroke" />
      </g>
    </svg>
    <figcaption class="mt-1 flex flex-wrap items-center justify-between gap-2 text-[11px] text-base-content/60">
      <span class="font-mono tabular-nums">{{ clock(span.start) }} – {{ clock(span.end) }} UTC</span>
      <span class="flex items-center gap-3">
        <span class="inline-flex items-center gap-1"><span class="h-0.5 w-4" style="background: var(--pick-p)" /> P</span>
        <span class="inline-flex items-center gap-1"><span class="h-0.5 w-4" style="background: var(--pick-s)" /> S</span>
        <span v-if="hasRunB">garis putus = run B</span>
      </span>
    </figcaption>
  </figure>
</template>
