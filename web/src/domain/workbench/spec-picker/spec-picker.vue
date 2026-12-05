<script setup lang="ts">
import {
  PipelineCatalog,
  PipelineSpec,
  STAGE_LABEL,
  STAGES,
  Tier,
  TIER_LABEL,
  TIERS
} from '@src/types/platform'
import { computed, ref, watch } from 'vue'

// Pipeline of one Workbench run: a preset, the organization's live pipeline, or custom tiers.
const props = defineProps<{ catalog: PipelineCatalog; live: PipelineSpec | null; label: string }>()
const model = defineModel<PipelineSpec | null>({ required: true }) // null until the first watch run

const choice = ref<string>('standard')
const presetSpec = (tier: Tier): PipelineSpec =>
  Object.fromEntries(STAGES.map((s) => [s, { enabled: true, tier }])) as PipelineSpec
const custom = ref<PipelineSpec>(presetSpec('medium'))
const locked = (tier: Tier) =>
  !!props.catalog.max_tier && TIERS.indexOf(tier) > TIERS.indexOf(props.catalog.max_tier)

const resolved = computed<PipelineSpec>(() => {
  if (choice.value === 'live' && props.live) return props.live
  if (choice.value === 'custom') return custom.value
  const preset = props.catalog.presets.find((p) => p.id === choice.value)
  return presetSpec(preset?.tier ?? 'medium')
})
// JSON copy: `custom` and `live` are Vue reactive proxies, which structuredClone refuses
watch(resolved, (spec) => (model.value = JSON.parse(JSON.stringify(spec))), { immediate: true, deep: true })
</script>

<template>
  <div class="space-y-2">
    <label class="form-control">
      <span class="mb-1 text-sm font-medium">{{ label }}</span>
      <select v-model="choice" class="select select-bordered select-sm">
        <option v-for="preset in catalog.presets" :key="preset.id" :value="preset.id" :disabled="locked(preset.tier)">
          {{ preset.name }} ({{ preset.billing_weight }} kredit/jam-stasiun){{ locked(preset.tier) ? ' — butuh upgrade' : '' }}
        </option>
        <option v-if="live" value="live">Pipeline live organisasi</option>
        <option value="custom">Custom…</option>
      </select>
    </label>
    <div v-if="choice === 'custom'" class="space-y-1.5 rounded-box border border-base-300 p-2">
      <div v-for="stage in STAGES" :key="stage" class="flex items-center gap-2 text-sm">
        <input
          type="checkbox"
          class="checkbox checkbox-xs checkbox-primary"
          :checked="custom[stage].enabled"
          :aria-label="`${STAGE_LABEL[stage]} aktif`"
          @change="custom[stage] = custom[stage].enabled ? { enabled: false } : { enabled: true, tier: 'medium' }" />
        <span class="w-28">{{ STAGE_LABEL[stage] }}</span>
        <select
          v-if="custom[stage].enabled"
          v-model="custom[stage].tier"
          class="select select-bordered select-xs"
          :aria-label="`Tier ${STAGE_LABEL[stage]}`">
          <option
            v-for="tier in TIERS"
            :key="tier"
            :value="tier"
            :disabled="locked(tier) || catalog.stages[stage][tier].status === 'planned'">
            {{ TIER_LABEL[tier] }} ({{ catalog.stages[stage][tier].weight }}){{ catalog.stages[stage][tier].status === 'preview' ? ' · Preview' : '' }}
          </option>
        </select>
      </div>
    </div>
  </div>
</template>
