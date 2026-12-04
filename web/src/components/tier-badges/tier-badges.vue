<script setup lang="ts">
import { ExecutionMeta, STAGE_LABEL, STAGES, TIER_LABEL } from '@src/types/platform'
import { computed } from 'vue'

// Which pipeline produced a result (DESIGN §6.6): one chip per executed stage with its tier, a
// Preview badge where the tier's own model has not passed benchmark, a Simulasi badge where some
// of the stage's fields come from the tier's simulation profile (PRD D9), dimmed chips for stages
// the pipeline skipped, and the fallback / scenario marks.
const props = defineProps<{ meta?: ExecutionMeta | null; compact?: boolean; hideSkipped?: boolean }>()
const stages = computed(() => STAGES.filter((s) => props.meta?.tiers?.[s]))
const label = (stage: (typeof STAGES)[number]) => (props.compact ? STAGE_LABEL[stage].split(' ')[0] : STAGE_LABEL[stage])
</script>

<template>
  <span v-if="meta" class="inline-flex flex-wrap items-center gap-1">
    <span v-for="stage in stages" :key="stage" class="app-chip text-[11px]">
      {{ label(stage) }} · {{ TIER_LABEL[meta.tiers[stage]!] }}
      <span
        v-if="meta.tier_status?.[stage] === 'preview'"
        class="badge badge-warning badge-outline badge-xs ml-1"
        title="Model khusus tier ini belum lulus benchmark; kredit dihitung seperti tier di bawahnya.">
        Preview
      </span>
      <span
        v-if="meta.simulated?.[stage]?.length"
        class="badge badge-info badge-outline badge-xs ml-1"
        :title="`Disimulasikan dari profil tier sampai modelnya tersedia: ${meta.simulated[stage]!.join(', ')}`">
        Simulasi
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
    <span
      v-if="meta.scenario"
      class="badge badge-info badge-sm"
      title="Algoritma tidak menemukan hasil untuk fase ini, jadi Workbench menampilkan output skenario dari data run.">
      Skenario
    </span>
    <span v-if="meta.degraded" class="badge badge-error badge-outline badge-sm" title="Dibuat oleh pipeline cadangan saat kredit habis">
      Fallback Low
    </span>
  </span>
</template>
