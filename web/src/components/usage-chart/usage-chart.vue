<script setup lang="ts">
import { UsagePoint } from '@src/types/platform'
import { fmtCredits } from '@src/utils/platform'
import { computed, ref } from 'vue'

// Daily credit use, live vs Workbench: stacked bars with a legend, per-bar tooltip and a table
// view (the orange series is below 3:1 contrast in light mode, so values stay readable as text).
const props = defineProps<{ points: UsagePoint[] }>()

const showTable = ref(false)
const hovered = ref<UsagePoint | null>(null)
const max = computed(() => Math.max(1, ...props.points.map((p) => p.live + p.workbench)))
const pct = (value: number) => `${(value / max.value) * 100}%`
const shortDate = (date: string) => new Date(date).toLocaleDateString('id-ID', { day: 'numeric', month: 'short' })
</script>

<template>
  <div>
    <div class="mb-3 flex flex-wrap items-center gap-4 text-xs text-base-content/70">
      <span class="flex items-center gap-1.5">
        <span class="h-2.5 w-2.5 rounded-sm" style="background: var(--viz-series-1)" />Live
      </span>
      <span class="flex items-center gap-1.5">
        <span class="h-2.5 w-2.5 rounded-sm" style="background: var(--viz-series-2)" />Workbench
      </span>
      <button class="btn btn-ghost btn-xs ml-auto" @click="showTable = !showTable">
        {{ showTable ? 'Lihat grafik' : 'Lihat tabel' }}
      </button>
    </div>

    <p v-if="!points.length" class="py-8 text-center text-sm text-base-content/60">Belum ada pemakaian di periode ini.</p>

    <div v-else-if="!showTable" class="relative">
      <div class="flex h-40 items-end gap-1 border-b border-base-300" role="img" aria-label="Pemakaian kredit harian">
        <div
          v-for="point in points"
          :key="point.date"
          class="flex h-full min-w-0 flex-1 cursor-default flex-col justify-end"
          tabindex="0"
          @mouseenter="hovered = point"
          @mouseleave="hovered = null"
          @focus="hovered = point"
          @blur="hovered = null">
          <div
            v-if="point.workbench"
            class="w-full rounded-t-[4px]"
            :style="{ height: pct(point.workbench), background: 'var(--viz-series-2)' }" />
          <div
            v-if="point.live"
            class="w-full"
            :class="{ 'mt-[2px]': point.workbench, 'rounded-t-[4px]': !point.workbench }"
            :style="{ height: pct(point.live), background: 'var(--viz-series-1)' }" />
        </div>
      </div>
      <div class="mt-1 flex justify-between text-[11px] text-base-content/50">
        <span>{{ shortDate(points[0].date) }}</span>
        <span class="font-mono tabular-nums">maks. {{ fmtCredits(max) }} kredit/hari</span>
        <span>{{ shortDate(points[points.length - 1].date) }}</span>
      </div>
      <div
        v-if="hovered"
        class="pointer-events-none absolute right-0 top-0 rounded-box border border-base-300 bg-base-100 px-3 py-2 text-xs shadow">
        <div class="font-semibold">{{ shortDate(hovered.date) }}</div>
        <div class="font-mono tabular-nums">Live {{ fmtCredits(hovered.live) }}</div>
        <div class="font-mono tabular-nums">Workbench {{ fmtCredits(hovered.workbench) }}</div>
      </div>
    </div>

    <div v-else class="max-h-60 overflow-auto">
      <table class="app-table w-full">
        <thead>
          <tr><th>Tanggal</th><th class="text-right">Live</th><th class="text-right">Workbench</th></tr>
        </thead>
        <tbody>
          <tr v-for="point in points" :key="point.date">
            <td>{{ shortDate(point.date) }}</td>
            <td class="text-right font-mono tabular-nums">{{ fmtCredits(point.live) }}</td>
            <td class="text-right font-mono tabular-nums">{{ fmtCredits(point.workbench) }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>
