<script setup lang="ts">
import { checkout, createQuote, getPlans, getUsage } from '@src/api-service/platform'
import { PageHeader } from '@src/components/page-header'
import { ReportLabel } from '@src/components/report-label'
import { UsageChart } from '@src/components/usage-chart'
import useGetProfile from '@src/hooks/use-get-profile'
import { Plan, Quote, TIER_LABEL, UsagePoint } from '@src/types/platform'
import { apiError, fmtCredits, fmtDate, fmtIdr } from '@src/utils/platform'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, onMounted, ref } from 'vue'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

// Plan & credits (DESIGN §6.2): balance, plans, usage, top-up. Upgrades and top-ups create an
// invoice that superadmin marks paid (PRD D2); no amount is computed here.
const { data: profile } = useGetProfile()
const queryClient = useQueryClient()
const plans = ref<Plan[]>([])
const usage = ref<UsagePoint[]>([])
const quote = ref<Quote | null>(null)
const topupCredits = ref(10000)
const busy = ref(false)
// Only the organization's own admin buys (quote/checkout answer 403 to superadmin).
const isAdmin = computed(() => profile.value?.role === 'org_admin')
const credits = computed(() => profile.value?.credits)
const plan = computed(() => profile.value?.plan)
const usagePeriod = computed(() =>
  usage.value.length ? `${fmtDate(usage.value[0].date)} s.d. ${fmtDate(usage.value[usage.value.length - 1].date)}` : '—')
const shownAt = fmtDate(new Date().toISOString(), true)
const quoteDialog = ref<HTMLDialogElement | null>(null)
const topupDialog = ref<HTMLDialogElement | null>(null)

onMounted(async () => {
  ;[plans.value, usage.value] = await Promise.all([getPlans(), getUsage(30)])
})

async function startQuote(body: { plan_id?: string; topup_credits?: number }) {
  busy.value = true
  try {
    quote.value = await createQuote(body)
    topupDialog.value?.close()
    quoteDialog.value?.showModal()
  } catch (error) {
    toast.error(apiError(error, 'Penawaran gagal dibuat'))
  } finally {
    busy.value = false
  }
}

async function confirmQuote() {
  if (!quote.value) return
  busy.value = true
  try {
    const invoice = await checkout(quote.value.quote_id)
    quoteDialog.value?.close()
    toast.success(
      invoice.status === 'paid'
        ? 'Perubahan plan dijadwalkan'
        : `Invoice ${invoice.number} dibuat — menunggu konfirmasi pembayaran`
    )
    await queryClient.invalidateQueries({ queryKey: ['profile'] })
  } catch (error) {
    toast.error(apiError(error, 'Invoice gagal dibuat'))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <ConfigLayout>
    <div class="app-page">
      <PageHeader title="Plan & Kredit" description="Kredit dipakai sesuai fase dan tier pipeline yang aktif.">
        <template #actions>
          <button v-if="isAdmin" class="btn btn-primary btn-sm" @click="topupDialog?.showModal()">Top-up kredit</button>
        </template>
      </PageHeader>

      <section v-if="credits && plan" class="app-card mb-6 p-5">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div class="text-sm text-base-content/60">Sisa kredit</div>
            <div class="font-mono text-3xl font-semibold tabular-nums">
              {{ fmtCredits(credits.left) }}
              <span class="text-base font-normal text-base-content/50">/ {{ fmtCredits(credits.monthly) }}</span>
            </div>
          </div>
          <span v-if="credits.exhausted" class="badge badge-error badge-outline">Kredit habis · fallback Low</span>
          <span v-else-if="credits.used_pct >= 80" class="badge badge-warning badge-outline">{{ credits.used_pct }}% terpakai</span>
        </div>
        <progress
          class="progress mt-3 w-full"
          :class="credits.exhausted ? 'progress-error' : credits.used_pct >= 80 ? 'progress-warning' : 'progress-primary'"
          :value="credits.used_pct"
          max="100"
          :aria-label="`${credits.used_pct}% kredit terpakai`" />
        <dl class="app-dl mt-4 grid gap-x-6 sm:grid-cols-2 lg:grid-cols-4">
          <div><dt>Perkiraan habis</dt><dd class="font-mono tabular-nums">{{ fmtDate(credits.exhaust_date_estimate) }}</dd></div>
          <div><dt>Periode baru</dt><dd class="font-mono tabular-nums">{{ fmtDate(plan.period_end) }}</dd></div>
          <div><dt>Laju sekarang</dt><dd class="font-mono tabular-nums">{{ fmtCredits(credits.rate_per_hour) }} kredit/jam</dd></div>
          <div><dt>Kredit top-up</dt><dd class="font-mono tabular-nums">{{ fmtCredits(credits.topup) }}</dd></div>
        </dl>
        <p v-if="plan.pending_plan_id" class="mt-3 text-sm text-base-content/70">
          Pindah ke plan <strong>{{ plans.find((p) => p.plan_id === plan?.pending_plan_id)?.name }}</strong> dijadwalkan di
          periode berikutnya.
        </p>
      </section>

      <h2 class="app-section-title mb-3">Pilihan plan</h2>
      <div class="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <article
          v-for="item in plans"
          :key="item.plan_id"
          class="app-card flex flex-col p-5"
          :class="{ 'ring-2 ring-primary': item.plan_id === plan?.id }">
          <div class="flex items-center justify-between gap-2">
            <h3 class="text-lg font-semibold">{{ item.name }}</h3>
            <span v-if="item.plan_id === plan?.id" class="badge badge-primary">Aktif</span>
          </div>
          <div class="mt-1 font-mono text-xl tabular-nums">
            {{ item.contact_only ? 'Sesuai kontrak' : `${fmtIdr(item.price_idr)}/bln` }}
          </div>
          <ul class="mt-3 flex-1 space-y-1 text-sm text-base-content/70">
            <li v-if="!item.contact_only"><span class="font-mono tabular-nums">{{ fmtCredits(item.monthly_credits) }}</span> kredit/bulan</li>
            <li v-if="!item.contact_only"><span class="font-mono tabular-nums">{{ item.station_quota }}</span> stasiun</li>
            <li>Tier sampai {{ TIER_LABEL[item.max_tier] }}</li>
          </ul>
          <button
            v-if="isAdmin && item.purchasable && item.plan_id !== plan?.id"
            class="btn btn-outline btn-sm mt-4"
            :disabled="busy"
            @click="startQuote({ plan_id: item.plan_id })">
            {{ item.monthly_credits > (plans.find((p) => p.plan_id === plan?.id)?.monthly_credits ?? 0) ? 'Upgrade' : 'Pindah' }}
          </button>
          <p v-else-if="item.contact_only" class="mt-4 text-xs text-base-content/60">Hubungi pengelola Seisra.</p>
        </article>
      </div>

      <section class="app-card p-5">
        <h2 class="app-section-title mb-3">Pemakaian 30 hari terakhir</h2>
        <UsageChart :points="usage" />
        <ReportLabel
          class="mt-3"
          :audience="`anggota ${profile?.org?.name ?? 'organisasi'}`"
          :period="usagePeriod"
          :produced-at="shownAt" />
      </section>
    </div>

    <dialog ref="topupDialog" class="modal" aria-labelledby="topup-title">
      <div class="app-modal-box">
        <h3 id="topup-title" class="text-lg font-semibold">Top-up kredit</h3>
        <p class="mt-1 text-sm text-base-content/60">Kelipatan 10.000 kredit, berlaku 12 bulan, dipakai setelah kredit plan habis.</p>
        <label class="form-control mt-4">
          <span class="mb-1.5 text-sm font-medium">Jumlah kredit</span>
          <input v-model.number="topupCredits" type="number" min="10000" step="10000" class="input input-bordered" />
        </label>
        <div class="modal-action">
          <button class="btn btn-ghost btn-sm" @click="topupDialog?.close()">Batal</button>
          <button class="btn btn-primary btn-sm" :disabled="busy" @click="startQuote({ topup_credits: topupCredits })">
            Lihat harga
          </button>
        </div>
      </div>
      <form method="dialog" class="modal-backdrop"><button>tutup</button></form>
    </dialog>

    <dialog ref="quoteDialog" class="modal" aria-labelledby="quote-title">
      <div v-if="quote" class="app-modal-box">
        <h3 id="quote-title" class="text-lg font-semibold">Ringkasan</h3>
        <table class="app-table mt-3 w-full">
          <tbody>
            <tr v-for="(item, i) in quote.items" :key="i">
              <td>{{ item.type === 'plan' ? `Plan ${item.name}` : `Top-up ${fmtCredits(item.credits)} kredit` }}</td>
              <td class="text-right font-mono tabular-nums">{{ fmtIdr(item.amount_idr) }}</td>
            </tr>
            <tr>
              <td class="font-semibold">Total</td>
              <td class="text-right font-mono font-semibold tabular-nums">{{ fmtIdr(quote.total_idr) }}</td>
            </tr>
          </tbody>
        </table>
        <p class="mt-3 text-xs text-base-content/60">
          Penawaran berlaku sampai {{ fmtDate(quote.expires_at, true) }}. Upgrade berlaku setelah invoice dikonfirmasi lunas;
          pindah ke plan lebih kecil berlaku di periode berikutnya.
        </p>
        <div class="modal-action">
          <button class="btn btn-ghost btn-sm" @click="quoteDialog?.close()">Batal</button>
          <button class="btn btn-primary btn-sm" :disabled="busy" @click="confirmQuote">Buat invoice</button>
        </div>
      </div>
      <form method="dialog" class="modal-backdrop"><button>tutup</button></form>
    </dialog>
  </ConfigLayout>
</template>
