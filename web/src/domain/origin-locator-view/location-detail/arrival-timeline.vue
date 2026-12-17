<script setup lang="ts">
import type { EarthQuakeEvent } from '@src/types/event'
import { formatTimeUTC, getOriginTimeFromEvent, newISODate } from '@src/utils/string'
import { computed } from 'vue'

import { arrivalTimeline } from '../measurements'

const { event } = defineProps<{ event: EarthQuakeEvent }>()
const origin = computed(() => getOriginTimeFromEvent(event))
const plot = computed(() => arrivalTimeline(event.arrivals ?? [], origin.value, newISODate))
const phases = ['P', 'S'] as const
</script>

<template>
  <figure>
    <figcaption class="mb-3 flex flex-wrap items-baseline justify-between gap-1">
      <h2 class="app-section-title">Waktu tiba per stasiun</h2>
      <span v-if="plot" class="text-xs text-base-content/70">
        Detik dari waktu asal · {{ formatTimeUTC(origin, true) }} UTC
      </span>
    </figcaption>
    <p v-if="!plot" class="text-sm text-base-content/65">Waktu asal belum tersedia untuk menghitung selisih waktu.</p>
    <p v-else-if="!plot.rows.length" class="text-sm text-base-content/65">Belum ada waktu tiba P atau S yang valid.</p>
    <div v-else class="max-h-64 overflow-auto text-xs tabular-nums">
      <div class="grid min-w-[280px] grid-cols-[5rem_minmax(4rem,1fr)_3.75rem_3.75rem] items-center gap-x-1">
        <span class="text-base-content/65">Stasiun</span>
        <div class="mx-2 flex justify-between text-[11px] text-base-content/60">
          <span>{{ plot.left }} s</span>
          <span>{{ plot.right }} s</span>
        </div>
        <strong
          v-for="phase in phases"
          :key="phase"
          class="text-right"
          :style="{ color: 'var(--pick-' + phase.toLowerCase() + ')' }"
          >{{ phase }} (s)</strong
        >
        <template v-for="row in plot.rows" :key="row.id">
          <span class="truncate font-mono font-semibold" :title="row.label">{{ row.label }}</span>
          <div class="relative mx-2 flex h-9 items-center">
            <div class="h-px w-full bg-base-content/20" />
            <div
              class="absolute inset-y-0 border-l border-dashed border-base-content/40"
              :style="{ left: plot.position(0) + '%' }" />
            <span
              v-for="(mark, index) in row.marks"
              :key="index"
              class="absolute h-2.5 w-2.5 -translate-x-1/2"
              :class="mark.phase === 'P' ? 'rounded-full bg-[var(--pick-p)]' : 'rotate-45 bg-[var(--pick-s)]'"
              :style="{ left: plot.position(mark.seconds) + '%' }"
              :title="mark.phase + ' · ' + formatTimeUTC(mark.timestamp, true) + ' UTC'" />
          </div>
          <span v-for="phase in phases" :key="phase" class="text-right font-mono">
            {{
              row.marks
                .filter((m) => m.phase === phase)
                .map((m) => m.seconds.toFixed(2))
                .join(' · ') || '—'
            }}
          </span>
        </template>
      </div>
    </div>
    <p
      v-if="plot?.rows.length"
      class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-base-content/70">
      <span class="inline-flex items-center gap-1"
        ><i class="h-2.5 w-2.5 rounded-full bg-[var(--pick-p)]" />Fase P</span
      >
      <span class="inline-flex items-center gap-1"><i class="h-2.5 w-2.5 rotate-45 bg-[var(--pick-s)]" />Fase S</span>
      <span class="inline-flex items-center gap-1"
        ><i class="h-3 border-l border-dashed border-base-content/40" />OT · waktu asal (0 s)</span
      >
    </p>
    <p v-if="event.arrival_source === 'p_pick'" class="mt-2 text-xs text-base-content/65">
      Sumber waktu tiba P adalah P-Pick. Fase S tidak dihitung.
    </p>
  </figure>
</template>
