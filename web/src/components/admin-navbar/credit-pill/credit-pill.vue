<script setup lang="ts">
import useGetProfile from '@src/hooks/use-get-profile'
import { fmtCredits, fmtDate } from '@src/utils/platform'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

// Plan and remaining credits, always visible in the navbar (PRD FR-P6). Numbers come from /user/me.
const { data: profile } = useGetProfile()
const plan = computed(() => profile.value?.plan)
const credits = computed(() => profile.value?.credits)

const RING_RADIUS = 7
const RING_CIRCUMFERENCE = 2 * Math.PI * RING_RADIUS

const remainingPct = computed(() => {
  if (!credits.value || credits.value.exhausted) return 0
  return Math.max(0, Math.min(100, 100 - credits.value.used_pct))
})

const ringOffset = computed(() => RING_CIRCUMFERENCE * (1 - remainingPct.value / 100))

const tone = computed<'primary' | 'warning' | 'error'>(() => {
  if (!credits.value) return 'primary'
  if (credits.value.exhausted) return 'error'
  return credits.value.used_pct >= 80 ? 'warning' : 'primary'
})

const pillClass = computed(() => {
  if (tone.value === 'error') {
    return 'border-error/45 bg-error/10 text-error hover:border-error/70 hover:bg-error/15 focus-visible:ring-error/40'
  }
  if (tone.value === 'warning') {
    return 'border-warning/45 bg-warning/10 text-warning hover:border-warning/70 hover:bg-warning/15 focus-visible:ring-warning/40'
  }
  return 'border-base-300 bg-base-100 text-base-content hover:border-base-content/25 hover:bg-base-200/70 focus-visible:ring-primary/40'
})

const ringClass = computed(() =>
  tone.value === 'error' ? 'text-error' : tone.value === 'warning' ? 'text-warning' : 'text-primary'
)

const accessibleLabel = computed(() => {
  if (!plan.value || !credits.value) return ''
  if (credits.value.exhausted) return `Plan ${plan.value.name}: kredit habis, mode fallback Low`
  return `Plan ${plan.value.name}: sisa ${fmtCredits(credits.value.left)} kredit (${remainingPct.value}% tersisa)`
})
</script>

<template>
  <div v-if="plan && credits" class="group relative shrink-0">
    <RouterLink
      to="/config/plan"
      class="inline-flex h-8 items-center gap-2 whitespace-nowrap rounded-lg border px-2.5 transition-colors focus-visible:outline-none focus-visible:ring-2"
      :class="pillClass"
      :aria-label="accessibleLabel">
      <svg class="h-4 w-4 shrink-0" viewBox="0 0 20 20" aria-hidden="true">
        <circle
          cx="10"
          cy="10"
          :r="RING_RADIUS"
          fill="none"
          stroke="currentColor"
          stroke-width="2.25"
          class="text-base-content/15" />
        <circle
          v-if="remainingPct > 0"
          cx="10"
          cy="10"
          :r="RING_RADIUS"
          fill="none"
          stroke="currentColor"
          stroke-width="2.25"
          stroke-linecap="round"
          :stroke-dasharray="RING_CIRCUMFERENCE"
          :stroke-dashoffset="ringOffset"
          transform="rotate(-90 10 10)"
          :class="ringClass" />
      </svg>
      <span class="hidden text-xs font-medium text-base-content/60 sm:inline">{{ plan.name }}</span>
      <span class="hidden h-3 w-px bg-base-300 sm:inline-block" aria-hidden="true" />
      <span class="font-mono text-xs font-semibold tabular-nums sm:text-[13px]">
        {{ credits.exhausted ? 'Habis' : fmtCredits(credits.left) }}
      </span>
    </RouterLink>

    <div
      class="pointer-events-none invisible absolute right-0 top-[calc(100%+0.375rem)] z-[1100] w-64 max-w-[calc(100vw-2rem)] rounded-xl border border-base-300 bg-base-100 p-3.5 opacity-0 shadow-lg transition-opacity duration-150 before:absolute before:-top-2 before:inset-x-0 before:h-2 group-hover:pointer-events-auto group-hover:visible group-hover:opacity-100 group-focus-within:pointer-events-auto group-focus-within:visible group-focus-within:opacity-100"
      role="region"
      aria-label="Ringkasan kredit">
      <div class="flex items-center justify-between gap-2 border-b border-base-300 pb-2">
        <span class="text-xs font-semibold text-base-content">Plan {{ plan.name }}</span>
        <span
          class="text-[11px] font-medium tabular-nums"
          :class="tone === 'error' ? 'text-error' : tone === 'warning' ? 'text-warning' : 'text-base-content/60'">
          {{ credits.exhausted ? 'Kredit habis' : `${remainingPct}% tersisa` }}
        </span>
      </div>
      <dl class="app-dl mt-2.5 !gap-y-1.5 !text-xs">
        <div class="contents">
          <dt>Sisa kredit paket</dt>
          <dd class="font-mono">{{ fmtCredits(credits.plan_left) }}</dd>
        </div>
        <div class="contents">
          <dt>Kredit top-up</dt>
          <dd class="font-mono">{{ fmtCredits(credits.topup) }}</dd>
        </div>
        <div class="contents">
          <dt>Laju per jam</dt>
          <dd class="font-mono">{{ fmtCredits(credits.rate_per_hour) }} / jam</dd>
        </div>
        <div class="contents">
          <dt>Berakhirnya periode</dt>
          <dd class="font-mono">{{ fmtDate(plan.period_end) }}</dd>
        </div>
      </dl>
      <RouterLink
        to="/config/plan"
        class="mt-3 flex items-center justify-between border-t border-base-300 pt-2 text-xs font-medium text-primary hover:underline">
        <span>Plan &amp; Kredit</span>
        <v-icon name="ri-arrow-right-s-line" scale="0.85" />
      </RouterLink>
    </div>
  </div>
</template>
