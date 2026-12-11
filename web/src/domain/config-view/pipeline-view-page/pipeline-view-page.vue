<script setup lang="ts">
import { applyPipeline, estimatePipeline, getPipelineCatalog, getPipelineProfile } from '@src/api-service/platform'
import { PageHeader } from '@src/components/page-header'
import useGetProfile from '@src/hooks/use-get-profile'
import {
  PipelineCatalog,
  PipelineEstimate,
  PipelineSpec,
  PipelineSummary,
  Stage,
  STAGE_DESCRIPTION,
  STAGE_LABEL,
  STAGES,
  Tier,
  TIER_LABEL,
  TIERS
} from '@src/types/platform'
import { ADMIN_ROLES, apiError, fmtCredits, fmtDate, hasRole } from '@src/utils/platform'
import { useQueryClient } from '@tanstack/vue-query'
import { useDebounceFn } from '@vueuse/core'
import { computed, onMounted, ref, watch } from 'vue'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

// AI pipeline (DESIGN §6.3): Default presets or a custom pipeline. Weights, statuses, credits
// and validation all come from the API; the page only shows them.
const { data: profile } = useGetProfile()
const queryClient = useQueryClient()
const canEdit = computed(() => hasRole(profile.value?.role, ADMIN_ROLES))

const catalog = ref<PipelineCatalog | null>(null)
const current = ref<PipelineSummary | null>(null)
const mode = ref<'default' | 'custom'>('default')
const draft = ref<PipelineSpec | null>(null)
const estimate = ref<PipelineEstimate | null>(null)
const saving = ref(false)
const loadError = ref<string | null>(null)

onMounted(async () => {
  try {
    const [cat, prof] = await Promise.all([getPipelineCatalog(), getPipelineProfile()])
    catalog.value = cat
    current.value = prof
    mode.value = prof.mode
    // copy of the plain API object (structuredClone throws on Vue's reactive proxies)
    draft.value = JSON.parse(JSON.stringify(prof.mode === 'custom' ? prof.spec : prof.draft_spec ?? prof.spec))
  } catch (error) {
    loadError.value = apiError(error, 'Katalog pipeline gagal dimuat')
  }
})

const rankOf = (tier: Tier) => TIERS.indexOf(tier)
const locked = (tier: Tier) => !!catalog.value?.max_tier && rankOf(tier) > rankOf(catalog.value.max_tier)

const estimating = ref(false)
const estimateError = ref<string | null>(null)

async function loadEstimate() {
  if (!draft.value) return
  estimating.value = true
  try {
    estimate.value = await estimatePipeline(draft.value)
    estimateError.value = null
  } catch (error) {
    estimateError.value = apiError(error, 'Estimasi gagal dimuat')
  } finally {
    estimating.value = false
  }
}
const refreshEstimate = useDebounceFn(loadEstimate, 300)

watch(draft, () => mode.value === 'custom' && refreshEstimate(), { deep: true })
// Opening the Custom tab fetches the summary at once, so the Ringkasan card is never left empty.
watch(mode, (value) => value === 'custom' && loadEstimate())

function toggleStage(stage: Stage) {
  if (!draft.value) return
  const entry = draft.value[stage]
  draft.value[stage] = entry.enabled ? { enabled: false } : { enabled: true, tier: catalog.value?.max_tier === 'low' ? 'low' : 'medium' }
}

function setTier(stage: Stage, tier: Tier) {
  if (!draft.value || !canEdit.value) return
  draft.value[stage] = { enabled: true, tier }
}

const issuesFor = (stage: Stage) => [
  ...(estimate.value?.errors ?? []).filter((e) => e.stage === stage),
  ...(estimate.value?.warnings ?? []).filter((w) => w.stage === stage && w.code !== 'TIER_PREVIEW')
]

async function useDefault(preset: string) {
  saving.value = true
  try {
    current.value = await applyPipeline({ mode: 'default', preset })
    mode.value = 'default'
    toast.success('Pipeline default diterapkan')
    await queryClient.invalidateQueries({ queryKey: ['profile'] })
  } catch (error) {
    toast.error(apiError(error, 'Pipeline gagal diterapkan'))
  } finally {
    saving.value = false
  }
}

async function applyCustom() {
  if (!draft.value) return
  saving.value = true
  try {
    current.value = await applyPipeline({ mode: 'custom', stages: draft.value })
    toast.success('Pipeline custom diterapkan')
    await queryClient.invalidateQueries({ queryKey: ['profile'] })
  } catch (error) {
    toast.error(apiError(error, 'Pipeline gagal diterapkan'))
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <ConfigLayout>
    <div class="app-page">
      <PageHeader title="AI Pipeline" description="Pilih fase yang dijalankan dan tier model tiap fase untuk data live organisasi.">
        <template #actions>
          <div class="app-segmented" role="tablist" aria-label="Mode pipeline">
            <button
              v-for="option in (['default', 'custom'] as const)"
              :key="option"
              role="tab"
              class="app-segment"
              :class="{ 'app-segment-active': mode === option }"
              :aria-selected="mode === option"
              @click="mode = option">
              {{ option === 'default' ? 'Default' : 'Custom' }}
            </button>
          </div>
        </template>
        <template #badge>
          <span v-if="current" class="badge badge-success badge-outline">
            Aktif: {{ current.mode === 'default' ? catalog?.presets.find((p) => p.id === current?.preset)?.name ?? 'Default' : 'Custom' }}
          </span>
        </template>
      </PageHeader>

      <p v-if="!canEdit" class="app-card-muted mb-4 p-3 text-sm text-base-content/70">
        Hanya admin organisasi yang dapat mengubah pipeline.
      </p>

      <div v-if="loadError" class="alert alert-error my-8 text-sm" role="alert">{{ loadError }}</div>
      <div v-else-if="!catalog || !draft" class="py-16 text-center text-sm text-base-content/60">Memuat katalog…</div>

      <!-- Default: presets -->
      <div v-else-if="mode === 'default'" class="grid gap-4 md:grid-cols-3">
        <article
          v-for="preset in catalog.presets"
          :key="preset.id"
          class="app-card flex flex-col p-5"
          :class="{ 'ring-2 ring-primary': current?.mode === 'default' && current.preset === preset.id }">
          <div class="flex items-center justify-between gap-2">
            <h3 class="text-lg font-semibold">{{ preset.name }}</h3>
            <span v-if="preset.default" class="badge badge-ghost">Default</span>
          </div>
          <p class="mt-1 text-sm text-base-content/70">4 fase · tier {{ TIER_LABEL[preset.tier] }}</p>
          <div class="mt-3 font-mono text-2xl tabular-nums">
            {{ preset.billing_weight }}
            <span class="text-sm font-normal text-base-content/60">kredit / jam-stasiun</span>
          </div>
          <p v-if="preset.billing_weight < preset.weight_per_station_hour" class="text-xs text-base-content/60">
            Normal <s class="font-mono tabular-nums">{{ preset.weight_per_station_hour }}</s> — sebagian tier masih Preview
          </p>
          <div class="flex-1" />
          <span v-if="locked(preset.tier)" class="mt-4 text-xs text-base-content/60">
            <v-icon name="ri-lock-line" scale="0.8" /> Butuh plan dengan tier {{ TIER_LABEL[preset.tier] }}.
            <RouterLink to="/config/plan" class="link link-primary">Upgrade plan</RouterLink>
          </span>
          <button
            v-else-if="canEdit && !(current?.mode === 'default' && current.preset === preset.id)"
            class="btn btn-outline btn-sm mt-4"
            :disabled="saving"
            @click="useDefault(preset.id)">
            Gunakan
          </button>
          <span
            v-else-if="current?.mode === 'default' && current.preset === preset.id"
            class="btn btn-ghost btn-sm pointer-events-none mt-4 text-primary">
            <v-icon name="io-checkmark" scale="0.85" /> Sedang dipakai
          </span>
        </article>
      </div>

      <!-- Custom: flow, stage cards, summary -->
      <div v-else class="grid gap-6 xl:grid-cols-[1fr_320px]">
        <div class="space-y-4">
          <ol class="flex flex-wrap items-center gap-2 text-sm" aria-label="Alur pipeline">
            <template v-for="(stage, i) in STAGES" :key="stage">
              <li
                class="app-chip"
                :class="draft[stage].enabled ? 'app-chip-primary' : 'opacity-50'">
                {{ i + 1 }} {{ STAGE_LABEL[stage] }}
                <span v-if="!draft[stage].enabled" class="text-[10px] uppercase">· Mati</span>
              </li>
              <li v-if="i < STAGES.length - 1" aria-hidden="true" class="text-base-content/40">→</li>
            </template>
          </ol>

          <article v-for="(stage, i) in STAGES" :key="stage" class="app-card p-5" :class="{ 'opacity-70': !draft[stage].enabled }">
            <div class="flex items-start justify-between gap-3">
              <div>
                <h3 class="font-semibold">{{ i + 1 }}. {{ STAGE_LABEL[stage] }}</h3>
                <p class="text-sm text-base-content/60">{{ STAGE_DESCRIPTION[stage] }}</p>
              </div>
              <input
                type="checkbox"
                class="toggle toggle-primary"
                :checked="draft[stage].enabled"
                :disabled="!canEdit"
                :aria-label="`${STAGE_LABEL[stage]} aktif`"
                @change="toggleStage(stage)" />
            </div>
            <div v-if="draft[stage].enabled" class="mt-4">
              <div class="app-segmented grid grid-cols-2 xl:grid-cols-4" role="radiogroup" :aria-label="`Tier ${STAGE_LABEL[stage]}`">
                <button
                  v-for="tier in TIERS"
                  :key="tier"
                  role="radio"
                  class="app-segment min-w-0 justify-center gap-1 px-2"
                  :class="{
                    'app-segment-active': draft[stage].tier === tier,
                    'app-segment-disabled': catalog.stages[stage][tier].status === 'planned' || locked(tier)
                  }"
                  :aria-checked="draft[stage].tier === tier"
                  :disabled="!canEdit || catalog.stages[stage][tier].status === 'planned' || locked(tier)"
                  :title="catalog.stages[stage][tier].status === 'planned' ? 'Segera' : locked(tier) ? 'Upgrade plan untuk tier ini' : ''"
                  @click="setTier(stage, tier)">
                  <v-icon v-if="locked(tier)" name="ri-lock-line" scale="0.75" />
                  {{ TIER_LABEL[tier] }}
                  <span class="font-mono text-[11px] tabular-nums opacity-70">{{ catalog.stages[stage][tier].weight }}</span>
                  <span v-if="catalog.stages[stage][tier].status === 'preview'" class="badge badge-warning badge-outline badge-xs">Preview</span>
                  <span v-if="catalog.stages[stage][tier].status === 'planned'" class="text-[10px]">Segera</span>
                </button>
              </div>
              <p
                v-if="draft[stage].tier && catalog.stages[stage][draft[stage].tier!].status === 'preview'"
                class="mt-2 text-xs text-base-content/60">
                Model khusus tier ini belum lulus benchmark; kredit dihitung
                {{ catalog.stages[stage][draft[stage].tier!].billing_weight }} (bukan
                {{ catalog.stages[stage][draft[stage].tier!].weight }}) per jam-stasiun.
              </p>
              <p v-if="draft[stage].tier && catalog.stages[stage][draft[stage].tier!].model_card" class="mt-2 text-xs text-base-content/70">
                Model {{ catalog.stages[stage][draft[stage].tier!].model_card!.model_id }} ·
                <span v-for="(value, key) in catalog.stages[stage][draft[stage].tier!].model_card!.metrics" :key="key" class="mr-2 font-mono tabular-nums">
                  {{ key }} {{ value }}
                </span>
              </p>
              <!-- which code runs this tier (DESIGN §5.4): a registered model or the builtin algorithm -->
              <p v-if="draft[stage].tier" class="mt-1 text-xs text-base-content/60">
                {{ catalog.stages[stage][draft[stage].tier!].model ? `Model terdaftar: ${catalog.stages[stage][draft[stage].tier!].model}` : 'Algoritma bawaan' }}
              </p>
            </div>
            <ul v-if="issuesFor(stage).length" class="mt-3 space-y-1 text-sm">
              <li
v-for="issue in issuesFor(stage)" :key="issue.code" class="flex gap-2"
                :class="estimate?.errors.includes(issue) ? 'text-error' : 'text-warning'">
                <v-icon name="ri-error-warning-line" scale="0.85" class="mt-0.5 shrink-0" />{{ issue.message }}
              </li>
            </ul>
          </article>
        </div>

        <aside class="app-card h-fit p-5 xl:sticky xl:top-4">
          <h3 class="font-semibold">Ringkasan</h3>
          <p v-if="!estimate" class="mt-3 text-sm" :class="estimateError ? 'text-error' : 'text-base-content/60'">
            <template v-if="estimateError">
              {{ estimateError }}.
              <button class="link link-primary" @click="loadEstimate">Coba lagi</button>
            </template>
            <template v-else>Menghitung estimasi…</template>
          </p>
          <table v-if="estimate" class="app-table mt-3 w-full text-sm">
            <tbody>
              <tr v-for="line in estimate.lines" :key="line.stage">
                <td>{{ STAGE_LABEL[line.stage] }}</td>
                <td>{{ line.enabled ? TIER_LABEL[line.tier!] : 'mati' }}</td>
                <td class="text-right font-mono tabular-nums">
                  {{ line.billing_weight }}
                  <s v-if="line.billing_weight < line.weight" class="text-base-content/50">{{ line.weight }}</s>
                </td>
              </tr>
            </tbody>
          </table>
          <dl v-if="estimate" class="app-dl mt-3">
            <div class="contents"><dt>Kredit / jam-stasiun</dt><dd class="font-mono tabular-nums">{{ estimate.billing_weight }}</dd></div>
            <div class="contents"><dt>Stasiun aktif</dt><dd class="font-mono tabular-nums">{{ estimate.station_count }}</dd></div>
            <div class="contents"><dt>Perkiraan / bulan</dt><dd class="font-mono tabular-nums">{{ fmtCredits(estimate.monthly_credits_estimate) }}</dd></div>
            <div class="contents"><dt>Sisa kredit</dt><dd class="font-mono tabular-nums">{{ fmtCredits(estimate.credits_left) }}</dd></div>
          </dl>
          <ul v-if="estimate" class="mt-3 space-y-1 text-sm">
            <li v-for="error in estimate.errors.filter((e) => !e.stage)" :key="error.code" class="text-error">{{ error.message }}</li>
            <li v-for="warning in estimate.warnings.filter((w) => !w.stage || w.code === 'CREDITS_INSUFFICIENT')" :key="warning.code" class="text-warning">
              {{ warning.message }}
              <span v-if="warning.code === 'CREDITS_INSUFFICIENT'">Perkiraan habis {{ fmtDate(estimate.exhaust_date_estimate) }}.</span>
            </li>
          </ul>
          <button
            v-if="canEdit"
            class="btn btn-primary btn-sm mt-4 w-full"
            :disabled="saving || !estimate?.valid"
            @click="applyCustom">
            <span v-if="saving" class="loading loading-spinner loading-xs" />
            Validasi &amp; terapkan
          </button>
        </aside>
      </div>
    </div>
  </ConfigLayout>
</template>
