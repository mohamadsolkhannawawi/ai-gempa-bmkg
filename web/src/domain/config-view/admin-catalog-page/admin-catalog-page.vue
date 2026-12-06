<script setup lang="ts">
import {
  createAdminModel,
  createAdminOrg,
  getAdminAlerts,
  getAdminCatalog,
  getAdminModels,
  getAdminOrgs,
  getAdminPlans,
  resolveAdminAlert,
  updateAdminCatalog,
  updateAdminOrg,
  updateAdminPlan
} from '@src/api-service/platform'
import { PageHeader } from '@src/components/page-header'
import {
  AdminOrg,
  AdminPlan,
  AlertItem,
  CatalogRow,
  Stage,
  STAGE_LABEL,
  STAGES,
  Tier,
  TIER_LABEL,
  TIERS
} from '@src/types/platform'
import { apiError, fmtDate } from '@src/utils/platform'
import { onMounted, reactive, ref, watch } from 'vue'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

// Superadmin catalog (DESIGN §4.3): organizations, plans, tier weights and statuses, model cards,
// alerts from the jobs service. A tier becomes "available" only with a passing model card.
const tab = ref<'orgs' | 'plans' | 'catalog' | 'models' | 'alerts'>('orgs')
const orgs = ref<AdminOrg[]>([])
const plans = ref<AdminPlan[]>([])
const catalog = ref<CatalogRow[]>([])
const models = ref<Awaited<ReturnType<typeof getAdminModels>>>([])
const alerts = ref<AlertItem[]>([])
const newOrg = ref('')
const MODEL_STATUS: Record<string, string> = { preview: 'Preview', available: 'Lulus benchmark' }
const model = reactive({ stage: 'p_pick', tier: 'high', model_id: '', version: '', benchmark_version: '', metrics: '{"f1": 0.9}', status: 'preview' })

async function load() {
  const loaders = {
    // the plan picker of each organization lists the plans from the API
    orgs: async () => ([orgs.value, plans.value] = await Promise.all([getAdminOrgs(), getAdminPlans()])),
    plans: async () => (plans.value = await getAdminPlans()),
    catalog: async () => (catalog.value = await getAdminCatalog()),
    models: async () => (models.value = await getAdminModels()),
    alerts: async () => (alerts.value = await getAdminAlerts())
  }
  await loaders[tab.value]()
}
onMounted(load)
watch(tab, load)

async function run(action: () => Promise<unknown>, success: string) {
  try {
    await action()
    toast.success(success)
    await load()
  } catch (error) {
    toast.error(apiError(error))
  }
}

const row = (stage: string, tier: string) => catalog.value.find((r) => r.stage === stage && r.tier === tier)

async function addModel() {
  let metrics: Record<string, number>
  try {
    metrics = JSON.parse(model.metrics)
  } catch {
    toast.error('Metrics harus JSON, mis. {"f1": 0.9}')
    return
  }
  await run(() => createAdminModel({ ...model, metrics }), 'Model card disimpan')
}
</script>

<template>
  <ConfigLayout>
    <div class="app-page">
      <PageHeader title="Katalog platform" description="Organisasi, plan, bobot dan status tier, model card, dan temuan audit." />
      <div class="app-segmented mb-4 flex-wrap" role="tablist">
        <button
          v-for="(label, key) in { orgs: 'Organisasi', plans: 'Plan', catalog: 'Bobot tier', models: 'Model card', alerts: 'Alert' }"
          :key="key" role="tab" class="app-segment" :class="{ 'app-segment-active': tab === key }" :aria-selected="tab === key"
          @click="tab = key">{{ label }}</button>
      </div>

      <section v-if="tab === 'orgs'" class="app-card overflow-x-auto p-4">
        <div class="mb-3 flex gap-2">
          <input v-model="newOrg" class="input input-bordered input-sm w-64" placeholder="Nama organisasi baru" aria-label="Nama organisasi baru" />
          <button class="btn btn-primary btn-sm" :disabled="!newOrg" @click="run(() => createAdminOrg(newOrg).then(() => (newOrg = '')), 'Organisasi dibuat')">Buat</button>
        </div>
        <table class="app-table w-full">
          <thead><tr><th>Organisasi</th><th>Plan</th><th>Anggota</th><th>Status</th></tr></thead>
          <tbody>
            <tr v-for="org in orgs" :key="org._id">
              <td><div class="font-semibold">{{ org.name }}</div><div class="font-mono text-xs text-base-content/60">{{ org.slug }}</div></td>
              <td>
                <select
class="select select-bordered select-sm" :value="org.plan_id ?? ''" :aria-label="`Plan ${org.name}`"
                  @change="run(() => updateAdminOrg(org._id, { plan_id: ($event.target as HTMLSelectElement).value }), 'Plan ditetapkan')">
                  <option v-for="p in plans.filter((x) => x.plan_id !== 'topup')" :key="p.plan_id" :value="p.plan_id">{{ p.name }}</option>
                </select>
              </td>
              <td class="font-mono tabular-nums">{{ org.members }}</td>
              <td>
                <button
class="btn btn-xs" :class="org.status === 'frozen' ? 'btn-warning' : 'btn-ghost'"
                  @click="run(() => updateAdminOrg(org._id, { status: org.status === 'frozen' ? 'active' : 'frozen' }), 'Status diperbarui')">
                  {{ org.status === 'frozen' ? 'Dibekukan · aktifkan' : 'Aktif · bekukan' }}
                </button>
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <section v-else-if="tab === 'plans'" class="app-card overflow-x-auto p-4">
        <table class="app-table w-full">
          <thead><tr><th>Plan</th><th>Harga (Rp)</th><th>Kredit/bulan</th><th>Stasiun</th><th>Tier maks.</th><th></th></tr></thead>
          <tbody>
            <tr v-for="plan in plans.filter((p) => p.plan_id !== 'topup')" :key="plan.plan_id">
              <td class="font-semibold">{{ plan.name }}</td>
              <td><input v-model.number="plan.price_idr" type="number" class="input input-bordered input-xs w-32" :aria-label="`Harga ${plan.name}`" /></td>
              <td><input v-model.number="plan.monthly_credits" type="number" class="input input-bordered input-xs w-28" :aria-label="`Kredit ${plan.name}`" /></td>
              <td><input v-model.number="plan.station_quota" type="number" class="input input-bordered input-xs w-20" :aria-label="`Kuota ${plan.name}`" /></td>
              <td>
                <select v-model="plan.max_tier" class="select select-bordered select-xs" :aria-label="`Tier maksimal ${plan.name}`">
                  <option v-for="t in TIERS" :key="t" :value="t">{{ TIER_LABEL[t] }}</option>
                </select>
              </td>
              <td><button class="btn btn-ghost btn-xs" @click="run(() => updateAdminPlan(plan.plan_id, { price_idr: plan.price_idr, monthly_credits: plan.monthly_credits, station_quota: plan.station_quota, max_tier: plan.max_tier }), 'Plan disimpan')">Simpan</button></td>
            </tr>
          </tbody>
        </table>
        <p class="mt-3 text-xs text-base-content/60">Mengubah plan tidak mengubah penawaran yang sudah dibuat; perubahan bobot tier di tab berikutnya membatalkan penawaran terbuka.</p>
      </section>

      <section v-else-if="tab === 'catalog'" class="app-card overflow-x-auto p-4">
        <table class="app-table w-full">
          <thead><tr><th>Fase</th><th v-for="t in TIERS" :key="t">{{ TIER_LABEL[t] }}</th></tr></thead>
          <tbody>
            <tr v-for="stage in STAGES" :key="stage">
              <td class="font-semibold">{{ STAGE_LABEL[stage] }}</td>
              <td v-for="t in TIERS" :key="t">
                <div v-if="row(stage, t)" class="flex flex-col gap-1">
                  <input
type="number" min="1" class="input input-bordered input-xs w-16" :value="row(stage, t)!.weight" :aria-label="`Bobot ${stage} ${t}`"
                    @change="run(() => updateAdminCatalog(stage, t, { weight: Number(($event.target as HTMLInputElement).value) }), 'Bobot disimpan')" />
                  <select
class="select select-bordered select-xs" :value="row(stage, t)!.status" :aria-label="`Status ${stage} ${t}`"
                    @change="run(() => updateAdminCatalog(stage, t, { status: ($event.target as HTMLSelectElement).value }), 'Status disimpan')">
                    <option value="available">Tersedia</option><option value="preview">Preview</option><option value="planned">Segera</option>
                  </select>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <section v-else-if="tab === 'models'" class="space-y-4">
        <div class="app-card grid gap-2 p-4 md:grid-cols-4">
          <select v-model="model.stage" class="select select-bordered select-sm" aria-label="Fase"><option v-for="s in STAGES" :key="s" :value="s">{{ STAGE_LABEL[s] }}</option></select>
          <select v-model="model.tier" class="select select-bordered select-sm" aria-label="Tier"><option v-for="t in TIERS" :key="t" :value="t">{{ TIER_LABEL[t] }}</option></select>
          <input v-model="model.model_id" class="input input-bordered input-sm" placeholder="model_id" aria-label="model_id" />
          <input v-model="model.version" class="input input-bordered input-sm" placeholder="versi" aria-label="versi" />
          <input v-model="model.benchmark_version" class="input input-bordered input-sm" placeholder="versi benchmark" aria-label="versi benchmark" />
          <input v-model="model.metrics" class="input input-bordered input-sm font-mono md:col-span-2" aria-label="metrics JSON" />
          <select v-model="model.status" class="select select-bordered select-sm" aria-label="Status model"><option value="preview">Preview</option><option value="available">Lulus benchmark</option></select>
          <button class="btn btn-primary btn-sm md:col-span-4 md:justify-self-end" :disabled="!model.model_id || !model.version" @click="addModel">Simpan model card</button>
        </div>
        <div class="app-card overflow-x-auto">
          <table class="app-table w-full">
            <thead><tr><th>Fase · tier</th><th>Model</th><th>Metrik</th><th>Status</th><th>Rilis</th></tr></thead>
            <tbody>
              <tr v-for="card in models" :key="card._id">
                <td>{{ STAGE_LABEL[card.stage as Stage] ?? card.stage }} · {{ TIER_LABEL[card.tier as Tier] ?? card.tier }}</td>
                <td class="font-mono text-sm">{{ card.model_id }} {{ card.version }}</td>
                <td class="font-mono text-xs">{{ JSON.stringify(card.metrics) }}</td>
                <td>{{ MODEL_STATUS[card.status] ?? card.status }}</td>
                <td class="text-xs">{{ fmtDate((card as any).released_at) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>

      <section v-else class="app-card overflow-x-auto">
        <p v-if="!alerts.length" class="p-6 text-center text-sm text-base-content/60">Tidak ada temuan terbuka.</p>
        <table v-else class="app-table w-full">
          <thead><tr><th>Jenis</th><th>Detail</th><th>Waktu</th><th></th></tr></thead>
          <tbody>
            <tr v-for="alert in alerts" :key="alert._id">
              <td>{{ alert.type }}</td>
              <td class="max-w-md truncate font-mono text-xs">{{ JSON.stringify({ ...alert, _id: undefined, type: undefined, at: undefined }) }}</td>
              <td class="text-xs">{{ fmtDate(alert.at, true) }}</td>
              <td><button class="btn btn-ghost btn-xs" @click="run(() => resolveAdminAlert(alert._id), 'Ditandai selesai')">Selesai</button></td>
            </tr>
          </tbody>
        </table>
      </section>
    </div>
  </ConfigLayout>
</template>
