<script setup lang="ts">
import useGetProfile from '@src/hooks/use-get-profile'
import { fmtCredits } from '@src/utils/platform'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

// Plan and remaining credits, always visible (PRD FR-P6). Numbers come from /user/me.
const { data: profile } = useGetProfile()
const credits = computed(() => profile.value?.credits)
const tone = computed(() => {
  if (!credits.value) return ''
  if (credits.value.exhausted) return 'error'
  return credits.value.used_pct >= 80 ? 'warning' : 'primary'
})
</script>

<template>
  <RouterLink
    v-if="profile?.plan && credits"
    to="/config/plan"
    class="app-chip gap-2 whitespace-nowrap"
    :class="{
      'app-chip-primary': tone === 'primary',
      'border-warning/40 bg-warning/10 text-warning': tone === 'warning',
      'border-error/40 bg-error/10 text-error': tone === 'error'
    }"
    :title="`Plan ${profile.plan.name}: ${fmtCredits(credits.left)} kredit tersisa`">
    <span class="font-medium">{{ profile.plan.name }}</span>
    <span class="font-mono tabular-nums">{{
      credits.exhausted ? 'Kredit habis' : `${fmtCredits(credits.left)} kredit`
    }}</span>
    <span class="hidden h-1.5 w-12 overflow-hidden rounded-full bg-base-300 min-[1700px]:block" aria-hidden="true">
      <span
        class="block h-full rounded-full"
        :class="tone === 'error' ? 'bg-error' : tone === 'warning' ? 'bg-warning' : 'bg-primary'"
        :style="{ width: `${Math.min(100, credits.used_pct)}%` }" />
    </span>
  </RouterLink>
</template>
