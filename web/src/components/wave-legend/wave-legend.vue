<script setup lang="ts">
import type { ChannelComponent } from '@src/utils/theme-colors'

// One legend for every waveform view, so a colour means the same thing on every page:
// trace colour = channel component, vertical line = phase/time marker.
withDefaults(
  defineProps<{
    components?: ChannelComponent[]
    phases?: ('P' | 'S')[]
    origin?: boolean
    unassociated?: boolean
    corrected?: boolean
    cursor?: string
  }>(),
  { components: () => [], phases: () => ['P', 'S'], cursor: undefined }
)

const COMPONENT_LABEL: Record<ChannelComponent, string> = {
  Z: 'Z · vertikal',
  N: 'N · utara–selatan',
  E: 'E · timur–barat'
}
const PHASE_LABEL = { P: 'Fase P', S: 'Fase S' } as const
</script>

<template>
  <div
    class="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-base-content/75"
    role="list"
    aria-label="Legenda">
    <span v-if="components.length" class="flex flex-wrap items-center gap-x-3 gap-y-1" role="listitem">
      <span class="font-medium text-base-content/60">Kanal</span>
      <span v-for="c in components" :key="c" class="inline-flex items-center gap-1">
        <i class="h-0.5 w-4 rounded-full" :style="{ background: `var(--wave-${c.toLowerCase()})` }" />{{
          COMPONENT_LABEL[c]
        }}
      </span>
    </span>
    <span class="flex flex-wrap items-center gap-x-3 gap-y-1" role="listitem">
      <span class="font-medium text-base-content/60">Penanda</span>
      <span v-if="origin" class="inline-flex items-center gap-1" title="Waktu asal (origin time) hasil lokasi">
        <svg viewBox="0 0 4 14" class="h-3.5 w-1" aria-hidden="true">
          <line
            x1="2"
            x2="2"
            y1="0"
            y2="14"
            stroke="var(--pick-origin)"
            stroke-width="1.5"
            stroke-dasharray="3 2" /></svg
        >OT · waktu asal
      </span>
      <span v-if="unassociated" class="inline-flex items-center gap-1" title="Pick P yang belum dikaitkan ke gempa">
        <i class="h-3 border-l-2" style="border-color: var(--pick-generic)" />P awal (belum terasosiasi)
      </span>
      <span
        v-for="phase in phases"
        :key="phase"
        class="inline-flex items-center gap-1"
        :title="`Waktu tiba ${phase} hasil pipeline`">
        <i class="h-3 border-l-2" :style="{ borderColor: `var(--pick-${phase.toLowerCase()})` }" />{{
          PHASE_LABEL[phase]
        }}
      </span>
      <span
        v-if="corrected"
        class="inline-flex items-center gap-1"
        title="Waktu tiba yang dipindahkan manual (belum/sudah disimpan)">
        <svg viewBox="0 0 4 14" class="h-3.5 w-1" aria-hidden="true">
          <line x1="2" x2="2" y1="0" y2="14" stroke="currentColor" stroke-width="3" stroke-dasharray="4 2" /></svg
        >Koreksi manual
      </span>
      <span v-if="cursor" class="inline-flex items-center gap-1">
        <svg viewBox="0 0 4 14" class="h-3.5 w-1" aria-hidden="true">
          <line
            x1="2"
            x2="2"
            y1="0"
            y2="14"
            stroke="var(--pick-cursor)"
            stroke-width="1"
            stroke-dasharray="1.5 2" /></svg
        >{{ cursor }}
      </span>
    </span>
  </div>
</template>
