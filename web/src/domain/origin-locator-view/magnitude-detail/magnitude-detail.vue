<script setup lang="ts">
import { OLPreviewMap } from '@src/components/ol-preview-map'
import type { EarthQuakeEvent } from '@src/types/event'
import type { Magnitude } from '@src/types/magnitude'
import { formatDateTimeUTC, formatDepth, getOriginTimeFromEvent } from '@src/utils/string'
import { computed } from 'vue'

import { magnitudeSummary } from '../measurements'

const { magnitudes, event } = defineProps<{
  event: EarthQuakeEvent
  magnitudes: Magnitude[]
}>()

const summary = computed(() => magnitudeSummary(magnitudes))
const selected = computed(() => magnitudes[0])
const uncertainty = computed(
  () => summary.value?.uncertainty ?? (event.magnitudes.length === 1 ? event.mag_uncertainty : undefined)
)
</script>

<template>
  <div class="grid gap-4 md:grid-cols-2">
    <section class="app-card self-start overflow-hidden">
      <div class="relative aspect-[4/3] w-full bg-base-200">
        <OLPreviewMap
          v-if="selected"
          :magnitude="selected"
          :event="event"
          :full-height="true"
          class="absolute inset-0" />
      </div>
    </section>
    <section v-if="summary" class="app-card self-start overflow-hidden">
      <div class="border-b border-base-300 bg-base-200/40 p-5">
        <h2 class="app-section-title">{{ summary.count === 1 ? 'Magnitudo kejadian' : 'Rata-rata magnitudo' }}</h2>
        <div class="mt-3 flex flex-wrap items-baseline gap-2">
          <strong class="text-4xl font-semibold tracking-tight tabular-nums">{{ summary.value.toFixed(2) }}</strong>
          <span class="text-lg font-medium text-base-content/70">{{ selected.type }}</span>
        </div>
      </div>
      <dl class="app-dl p-5">
        <dt>Jumlah nilai {{ selected.type }}</dt>
        <dd>{{ summary.count }}</dd>
        <template v-if="summary.range">
          <dt>Rentang nilai</dt>
          <dd>{{ summary.range[0].toFixed(2) }} – {{ summary.range[1].toFixed(2) }}</dd>
        </template>
        <template v-if="uncertainty != null && Number.isFinite(uncertainty)">
          <dt>Ketidakpastian</dt>
          <dd>± {{ uncertainty.toFixed(2) }}</dd>
        </template>
        <dt>Waktu asal</dt>
        <dd>{{ formatDateTimeUTC(getOriginTimeFromEvent(event)) }}</dd>
        <dt>Kedalaman</dt>
        <dd>{{ formatDepth(event.depth) }} km</dd>
        <dt>Kejadian tercatat</dt>
        <dd>{{ formatDateTimeUTC(event.created_at) }}</dd>
      </dl>
    </section>
  </div>
</template>
