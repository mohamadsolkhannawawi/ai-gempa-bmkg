<script setup lang="ts">
import { ExecutionMeta, reasonLabel, STAGE_LABEL, STAGES, TIER_LABEL } from '@src/types/platform'
import { computed } from 'vue'

// Which pipeline produced a result (DESIGN §6.6): one chip per executed stage with its tier and
// engine (tooltip), a Preview badge where the tier's own model has not passed benchmark, a count of
// tier fields that could not be computed with their reasons (PRD D10), dimmed chips for stages the
// pipeline skipped, and the fallback mark.
const props = defineProps<{ meta?: ExecutionMeta | null; compact?: boolean; hideSkipped?: boolean }>()
const stages = computed(() => STAGES.filter((s) => props.meta?.tiers?.[s]))
type StageKey = (typeof STAGES)[number]
const label = (stage: StageKey) => (props.compact ? STAGE_LABEL[stage].split(' ')[0] : STAGE_LABEL[stage])
const missing = (stage: StageKey) => Object.entries(props.meta?.unavailable?.[stage] ?? {})
const missingTitle = (stage: StageKey) =>
  'Tidak dihitung: ' + missing(stage).map(([field, reason]) => `${field} (${reasonLabel(reason)})`).join(', ')
</script>

<template>
  <span v-if="meta" class="inline-flex flex-wrap items-center gap-1">
    <span
      v-for="stage in stages"
      :key="stage"
      class="app-chip text-[11px]"
      :title="meta.model_variants?.[stage] ? `Mesin: ${meta.model_variants[stage]}` : undefined">
      {{ label(stage) }} · {{ TIER_LABEL[meta.tiers[stage]!] }}
      <span
        v-if="meta.tier_status?.[stage] === 'preview'"
        class="badge badge-warning badge-outline badge-xs ml-1"
        title="Model khusus tier ini belum lulus benchmark; kredit dihitung seperti tier di bawahnya.">
        Preview
      </span>
      <span v-if="missing(stage).length" class="badge badge-ghost badge-xs ml-1" :title="missingTitle(stage)">
        {{ missing(stage).length }} tak dihitung
      </span>
    </span>
    <template v-if="!hideSkipped">
      <span
        v-for="stage in meta.stages_skipped ?? []"
        :key="`off-${stage}`"
        class="app-chip text-[11px] opacity-50"
        title="Fase ini tidak aktif di pipeline yang membuat hasil ini">
        <s>{{ label(stage) }}</s> · mati
      </span>
    </template>
    <span v-if="meta.degraded" class="badge badge-error badge-outline badge-sm" title="Dibuat oleh pipeline cadangan saat kredit habis">
      Fallback Low
    </span>
  </span>
</template>
