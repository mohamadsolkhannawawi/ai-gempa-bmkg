<script setup lang="ts">
import { TierBadges } from '@src/components/tier-badges'
import useGetProfile from '@src/hooks/use-get-profile'
import { ExecutionMeta, STAGES } from '@src/types/platform'
import { computed } from 'vue'

type Status = 'ENABLED' | 'DISABLED'

// Picks drawn here come from the organization's live lane: show its tiers (PRD FR-R1), or the
// fallback tier while credits are exhausted (the lane then runs every enabled stage at low).
const { data: profile } = useGetProfile()
const liveMeta = computed<ExecutionMeta | null>(() => {
  const pipeline = profile.value?.pipeline
  if (!pipeline) return null
  const degraded = !!profile.value?.credits?.exhausted
  const executed = STAGES.filter((s) => pipeline.spec[s]?.enabled)
  return {
    source: 'live',
    stages_executed: executed,
    stages_skipped: STAGES.filter((s) => !pipeline.spec[s]?.enabled),
    tiers: Object.fromEntries(executed.map((s) => [s, degraded ? 'low' : pipeline.spec[s].tier])),
    tier_status: {},
    degraded: degraded ? { reason: 'quota_exhausted' } : null
  }
})

defineProps<{
  status: Status
  page: number
  connected: boolean
  fresh: number
  visible: number
  totalPage: number
  totalEnabled: number
  totalDisabled: number
  filterConfig?: { low: number; high: number }
  isSettingsOpen?: boolean
}>()

defineEmits<{
  (e: 'change-status', newStatus: Status): void
  (e: 'next-page'): void
  (e: 'prev-page'): void
  (e: 'open-settings'): void
  (e: 'open-map'): void
}>()
</script>

<template>
  <div class="flex flex-wrap items-center justify-between gap-3 max-sm:gap-y-1 border-b border-base-300 bg-base-100 px-4 py-2.5">
    <div class="flex flex-wrap items-center gap-3 max-sm:contents">
      <div class="flex items-center gap-2">
        <h1 class="text-base font-semibold text-base-content">Trace</h1>
        <span
          class="inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 text-xs font-medium tabular-nums"
          title="Kanal di layar dengan sampel paling lama 60 detik"
          :class="
            !connected
              ? 'bg-warning/10 text-warning'
              : fresh
                ? 'bg-success/10 text-success'
                : 'bg-base-200 text-base-content/70'
          ">
          <span class="h-1.5 w-1.5 rounded-full bg-current" />
          {{ !connected ? 'Menghubungkan…' : visible ? fresh + '/' + visible + ' online' : 'Tanpa kanal' }}
        </span>
      </div>
      <div class="app-segmented" role="tablist" aria-label="Status stasiun">
        <button
          role="tab"
          class="app-segment !py-1"
          :class="{ 'app-segment-active': status === 'ENABLED' }"
          :aria-selected="status === 'ENABLED'"
          @click="$emit('change-status', 'ENABLED')">
          Aktif <span class="tabular-nums text-base-content/50">{{ totalEnabled }}</span>
        </button>
        <button
          role="tab"
          class="app-segment !py-1"
          :class="{ 'app-segment-active': status === 'DISABLED' }"
          :aria-selected="status === 'DISABLED'"
          @click="$emit('change-status', 'DISABLED')">
          Nonaktif <span class="tabular-nums text-base-content/50">{{ totalDisabled }}</span>
        </button>
      </div>
      <span class="app-chip" title="Filter bandpass waveform">
        <v-icon name="la-filter-solid" scale="0.75" />
        {{ filterConfig ? `${filterConfig.low}–${filterConfig.high} Hz` : 'Tanpa filter' }}
      </span>
      <TierBadges v-if="liveMeta" :meta="liveMeta" compact class="max-md:hidden" />
    </div>

    <div class="flex items-center gap-2">
      <div v-if="totalPage > 1" class="flex items-center gap-1 text-sm text-base-content/70">
        <button
          class="btn btn-ghost btn-sm btn-square"
          :disabled="page <= 1"
          aria-label="Halaman sebelumnya"
          @click="$emit('prev-page')">
          <v-icon name="ri-arrow-left-s-line" />
        </button>
        <span class="tabular-nums">{{ page }} / {{ totalPage }}</span>
        <button
          class="btn btn-ghost btn-sm btn-square"
          :disabled="page >= totalPage"
          aria-label="Halaman berikutnya"
          @click="$emit('next-page')">
          <v-icon name="ri-arrow-right-s-line" />
        </button>
      </div>
      <button aria-label="Peta stasiun" class="btn btn-sm btn-ghost border-base-300" @click="$emit('open-map')">
        <v-icon name="ri-base-station-line" scale="0.9" /> <span class="max-sm:hidden">Peta stasiun</span>
      </button>
      <button
        aria-label="Tampilan"
        class="btn btn-sm btn-ghost border-base-300"
        :class="{ 'btn-active': isSettingsOpen }"
        @click="$emit('open-settings')">
        <v-icon name="ri-settings-3-line" scale="0.9" /> <span class="max-sm:hidden">Tampilan</span>
      </button>
    </div>
  </div>
</template>
