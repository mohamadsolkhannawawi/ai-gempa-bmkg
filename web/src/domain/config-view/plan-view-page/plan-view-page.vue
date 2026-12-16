<script setup lang="ts">
import { checkout, createQuote, getPlans, getTopupConfig, getUsage, openSandbox } from '@src/api-service/platform'
import { PageHeader } from '@src/components/page-header'
import { UsageChart } from '@src/components/usage-chart'
import useGetProfile from '@src/hooks/use-get-profile'
import { Plan, PlanAction, Quote, QuoteItem, TIER_LABEL, TopupConfig, UsagePoint } from '@src/types/platform'
import { apiError, fmtCredits, fmtDate, fmtIdr } from '@src/utils/platform'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, onMounted, ref } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

// Plan & credits (DESIGN §6.2): balance, plans, usage, top-up. All prices, credits and actions
// come from the server; this page only renders them.
const router = useRouter()
const { data: profile } = useGetProfile()
const queryClient = useQueryClient()

const plans = ref<Plan[]>([])
const usage = ref<UsagePoint[]>([])
const topupConfig = ref<TopupConfig | null>(null)
const loadError = ref('')

const quote = ref<Quote | null>(null)
const topupCredits = ref(10_000)
const dialogError = ref('')
const busy = ref(false)

// Only the organization's own admin buys (quote/checkout answer 403 to superadmin).
const isAdmin = computed(() => profile.value?.role === 'org_admin')
const credits = computed(() => profile.value?.credits)
const plan = computed(() => profile.value?.plan)

const quoteDialog = ref<HTMLDialogElement | null>(null)
const topupDialog = ref<HTMLDialogElement | null>(null)

const ACTION_LABEL: Partial<Record<PlanAction, string>> = {
  renew: 'Perpanjang',
  upgrade: 'Upgrade',
  downgrade: 'Pindah di periode berikutnya'
}

const periodEndOutcome = computed(() => {
  if (!plan.value) return '—'
  if (plan.value.auto_renew) return `Perpanjang otomatis (${plan.value.next_plan.name})`
  if (plan.value.next_plan.paid) return `Lanjut ke ${plan.value.next_plan.name} (sudah dibayar)`
  return `Berakhir, pindah ke ${plan.value.next_plan.name}`
})

const topupError = computed(() => {
  if (!topupConfig.value) return ''
  const { step, max } = topupConfig.value
  const val = topupCredits.value
  if (!Number.isFinite(val) || !Number.isInteger(val) || val < step || val > max || val % step !== 0) {
    return `Masukkan kelipatan ${fmtCredits(step)} kredit (maksimal ${fmtCredits(max)}).`
  }
  return ''
})

const paymentMethodLabel = computed(() => {
  if (!quote.value) return ''
  if (quote.value.total_idr === 0) return 'Tanpa pembayaran (Rp 0)'
  if (quote.value.sandbox === 'ready') return 'Midtrans Sandbox (pembayaran uji tanpa uang nyata)'
  if (quote.value.sandbox === 'unconfigured') return 'Midtrans Sandbox (pembayaran uji belum tersedia)'
  return 'Invoice (konfirmasi pembayaran manual oleh pengelola Seisra)'
})

const confirmButtonLabel = computed(() => {
  if (!quote.value) return ''
  if (quote.value.total_idr === 0) return 'Konfirmasi perubahan'
  if (quote.value.sandbox) return busy.value ? 'Membuka Midtrans…' : 'Bayar sekarang'
  return 'Buat invoice'
})

function itemTitle(item: QuoteItem) {
  if (item.type === 'topup') return `Top-up ${fmtCredits(item.credits)} kredit`
  const action = ACTION_LABEL[item.action]
  return `Plan ${item.name}${action ? ` · ${action}` : ''} (${fmtCredits(item.monthly_credits)} kredit/bulan)`
}

function itemEffect(item: QuoteItem, totalIdr: number) {
  if (item.type === 'topup') return 'Segera setelah pembayaran lunas'
  if (item.action === 'upgrade') return totalIdr === 0 ? 'Segera setelah konfirmasi' : 'Segera setelah pembayaran lunas'
  if (item.action === 'renew') return `Melanjutkan periode mulai ${fmtDate(item.period_start)}`
  return `Mulai periode berikutnya (${fmtDate(item.period_start)})`
}

function itemPeriod(item: QuoteItem) {
  if (item.type === 'topup') return `Berlaku sampai ${fmtDate(item.expires_at)}`
  return `${fmtDate(item.period_start)} – ${fmtDate(item.period_end)}`
}

async function loadData() {
  loadError.value = ''
  try {
    ;[plans.value, usage.value, topupConfig.value] = await Promise.all([getPlans(), getUsage(30), getTopupConfig()])
    if (topupConfig.value) {
      topupCredits.value = topupConfig.value.packages[0] ?? topupConfig.value.step
    }
  } catch (error) {
    loadError.value = apiError(error, 'Data plan dan kredit gagal dimuat')
  }
}

onMounted(loadData)

function openTopupDialog() {
  dialogError.value = ''
  if (topupConfig.value) {
    topupCredits.value = topupConfig.value.packages[0] ?? topupConfig.value.step
  }
  topupDialog.value?.showModal()
}

async function startQuote(body: { plan_id?: string; topup_credits?: number }) {
  busy.value = true
  dialogError.value = ''
  try {
    quote.value = await createQuote(body)
    topupDialog.value?.close()
    quoteDialog.value?.showModal()
  } catch (error) {
    const message = apiError(error, 'Penawaran gagal dibuat')
    if (topupDialog.value?.open) dialogError.value = message
    else toast.error(message)
  } finally {
    busy.value = false
  }
}

async function confirmQuote() {
  if (!quote.value || busy.value || quote.value.sandbox === 'unconfigured') return
  busy.value = true
  dialogError.value = ''
  try {
    const invoice = await checkout(quote.value.quote_id)
    if (invoice.provider === 'midtrans_sandbox') {
      try {
        await openSandbox(invoice._id)
      } catch (error) {
        quoteDialog.value?.close()
        toast.error(apiError(error, 'Invoice tersimpan. Coba lagi dari halaman Invoice.'))
        await router.push('/config/billing')
      }
      return
    }
    quoteDialog.value?.close()
    toast.success(
      invoice.status === 'paid'
        ? 'Perubahan plan dijadwalkan'
        : `Invoice ${invoice.number} dibuat — menunggu konfirmasi pembayaran`
    )
    await Promise.all([queryClient.invalidateQueries({ queryKey: ['profile'] }), loadData()])
  } catch (error) {
    dialogError.value = apiError(error, 'Invoice gagal dibuat')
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
          <button v-if="isAdmin" class="btn btn-primary btn-sm" :disabled="!topupConfig" @click="openTopupDialog">
            Top-up kredit
          </button>
        </template>
      </PageHeader>

      <div v-if="loadError" role="alert" class="alert alert-error mb-6 text-sm">
        <span>{{ loadError }}</span>
      </div>

      <section v-if="credits && plan" class="app-card mb-6 p-5">
        <div class="flex flex-wrap items-end justify-between gap-3">
          <div>
            <div class="text-sm text-base-content/60">Total sisa kredit</div>
            <div class="font-mono text-3xl font-semibold tabular-nums">
              {{ fmtCredits(credits.left) }}
              <span class="text-base font-normal text-base-content/50">/ {{ fmtCredits(credits.available) }}</span>
            </div>
          </div>
          <span v-if="credits.exhausted" class="badge badge-error badge-outline">Kredit habis · fallback Low</span>
          <span v-else-if="credits.used_pct >= 80" class="badge badge-warning badge-outline">{{ credits.used_pct }}% terpakai</span>
        </div>

        <progress
          class="progress mt-3 w-full"
          :class="credits.exhausted ? 'progress-error' : credits.used_pct >= 80 ? 'progress-warning' : 'progress-primary'"
          :value="100 - credits.used_pct"
          max="100"
          :aria-label="`${100 - credits.used_pct}% kredit tersisa`" />

        <dl class="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 border-t border-base-300/70 pt-4 lg:grid-cols-4">
          <div class="min-w-0">
            <dt class="text-xs text-base-content/55">Sisa kredit paket</dt>
            <dd class="mt-0.5 font-mono text-sm font-medium tabular-nums text-base-content">
              {{ fmtCredits(credits.plan_left) }}
            </dd>
          </div>
          <div class="min-w-0">
            <dt class="text-xs text-base-content/55">Sisa kredit top-up</dt>
            <dd class="mt-0.5 font-mono text-sm font-medium tabular-nums text-base-content">
              {{ fmtCredits(credits.topup) }}
            </dd>
          </div>
          <div class="min-w-0">
            <dt class="text-xs text-base-content/55">Pemakaian jam berjalan</dt>
            <dd class="mt-0.5 font-mono text-sm font-medium tabular-nums text-base-content">
              {{ fmtCredits(credits.accrued) }}
            </dd>
          </div>
          <div class="min-w-0">
            <dt class="text-xs text-base-content/55">Laju sekarang</dt>
            <dd class="mt-0.5 font-mono text-sm font-medium tabular-nums text-base-content">
              {{ fmtCredits(credits.rate_per_hour) }} kredit/jam
            </dd>
          </div>
          <div class="col-span-2 min-w-0 sm:col-span-1">
            <dt class="text-xs text-base-content/55">Perkiraan habis</dt>
            <dd class="mt-0.5 font-mono text-sm font-medium tabular-nums text-base-content">
              {{ credits.lasts_period ? 'Cukup sampai akhir periode' : fmtDate(credits.exhaust_date_estimate) }}
            </dd>
          </div>
          <div class="min-w-0">
            <dt class="text-xs text-base-content/55">Akhir periode</dt>
            <dd class="mt-0.5 font-mono text-sm font-medium tabular-nums text-base-content">
              {{ fmtDate(plan.period_end) }}
            </dd>
          </div>
          <div class="col-span-2 min-w-0">
            <dt class="text-xs text-base-content/55">Di akhir periode</dt>
            <dd class="mt-0.5 text-sm font-medium text-base-content">{{ periodEndOutcome }}</dd>
          </div>
        </dl>

        <div
          v-if="!plan.auto_renew && !plan.next_plan.paid"
          role="status"
          class="app-card-muted mt-4 flex flex-wrap items-center justify-between gap-3 px-4 py-3 text-sm">
          <p class="text-base-content/80">
            Paket {{ plan.name }} berakhir pada <strong class="font-mono">{{ fmtDate(plan.period_end) }}</strong> dan
            organisasi akan pindah ke <strong>{{ plan.next_plan.name }}</strong> jika tidak diperpanjang.
          </p>
          <button
            v-if="isAdmin && plan.can_renew"
            class="btn btn-primary btn-xs shrink-0"
            :disabled="busy"
            @click="startQuote({ plan_id: plan.id })">
            Perpanjang
          </button>
        </div>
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
            v-if="isAdmin && item.action !== 'current' && item.action !== 'unavailable'"
            class="btn btn-outline btn-sm mt-4 h-auto min-h-8 py-1.5 leading-tight"
            :disabled="busy"
            @click="startQuote({ plan_id: item.plan_id })">
            {{ ACTION_LABEL[item.action] }}
          </button>
          <p v-else-if="item.contact_only && item.plan_id !== plan?.id" class="mt-4 text-xs text-base-content/60">
            Hubungi pengelola Seisra.
          </p>
        </article>
      </div>

      <section class="app-card p-5">
        <h2 class="app-section-title mb-3">Pemakaian 30 hari terakhir</h2>
        <UsageChart :points="usage" />
      </section>
    </div>

    <dialog ref="topupDialog" class="modal" aria-labelledby="topup-title">
      <div class="app-modal-box">
        <h3 id="topup-title" class="text-lg font-semibold">Top-up kredit</h3>
        <template v-if="topupConfig">
          <p class="mt-1 text-sm text-base-content/70">
            {{ fmtIdr(topupConfig.price_idr_per_step) }} per {{ fmtCredits(topupConfig.step) }} kredit · berlaku
            {{ topupConfig.validity_days }} hari. Kredit paket dipakai lebih dulu sebelum kredit top-up.
          </p>

          <div class="mt-4">
            <div class="mb-2 text-xs font-semibold uppercase tracking-wider text-base-content/60">Pilih paket</div>
            <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
              <button
                v-for="pkg in topupConfig.packages"
                :key="pkg"
                type="button"
                class="btn btn-sm font-mono tabular-nums"
                :class="topupCredits === pkg ? 'btn-primary' : 'btn-outline'"
                @click="topupCredits = pkg">
                {{ fmtCredits(pkg) }}
              </button>
            </div>
          </div>

          <label class="form-control mt-4">
            <span class="mb-1.5 text-sm font-medium">Jumlah khusus (kelipatan {{ fmtCredits(topupConfig.step) }})</span>
            <input
              v-model.number="topupCredits"
              type="number"
              :min="topupConfig.step"
              :max="topupConfig.max"
              :step="topupConfig.step"
              class="input input-bordered font-mono tabular-nums" />
          </label>
          <p v-if="topupError" class="mt-1.5 text-xs text-error">{{ topupError }}</p>
        </template>
        <p v-if="dialogError" role="alert" class="mt-3 text-sm text-error">{{ dialogError }}</p>
        <div class="modal-action">
          <button type="button" class="btn btn-ghost btn-sm" @click="topupDialog?.close()">Batal</button>
          <button
            type="button"
            class="btn btn-primary btn-sm"
            :disabled="busy || !topupConfig || !!topupError"
            @click="startQuote({ topup_credits: topupCredits })">
            Lanjut ke konfirmasi
          </button>
        </div>
      </div>
      <form method="dialog" class="modal-backdrop"><button>tutup</button></form>
    </dialog>

    <dialog ref="quoteDialog" class="modal" aria-labelledby="quote-title">
      <div v-if="quote" class="app-modal-box max-w-lg">
        <h3 id="quote-title" class="text-lg font-semibold">Konfirmasi pesanan</h3>

        <div class="mt-4 space-y-3">
          <div v-for="(item, i) in quote.items" :key="i" class="app-card-muted p-3.5 text-sm">
            <div class="font-semibold text-base-content">{{ itemTitle(item) }}</div>
            <dl class="app-dl !grid-cols-2 [&_dd]:!overflow-visible [&_dd]:!whitespace-normal mt-2 !gap-y-1.5 !text-xs">
              <div class="contents">
                <dt>{{ item.type === 'plan' ? 'Harga paket' : 'Harga top-up' }}</dt>
                <dd class="font-mono tabular-nums">
                  {{ fmtIdr(item.type === 'plan' ? item.list_price_idr : item.amount_idr) }}
                </dd>
              </div>
              <div v-if="item.type === 'plan' && item.discount_idr > 0" class="contents">
                <dt>Potongan sisa nilai paket sebelumnya</dt>
                <dd class="font-mono tabular-nums text-success">-{{ fmtIdr(item.discount_idr) }}</dd>
              </div>
              <div class="contents">
                <dt>Periode berlaku</dt>
                <dd>{{ itemPeriod(item) }}</dd>
              </div>
              <div class="contents">
                <dt>Mulai berlaku</dt>
                <dd>{{ itemEffect(item, quote.total_idr) }}</dd>
              </div>
            </dl>
          </div>

          <dl class="app-dl !grid-cols-2 [&_dd]:!overflow-visible [&_dd]:!whitespace-normal border-t border-base-300 pt-3">
            <div class="contents">
              <dt class="font-semibold text-base-content">Total pembayaran</dt>
              <dd class="font-mono text-base font-bold tabular-nums">{{ fmtIdr(quote.total_idr) }}</dd>
            </div>
            <div class="contents">
              <dt>Kredit sebelum</dt>
              <dd class="font-mono tabular-nums">{{ fmtCredits(quote.credits_before) }}</dd>
            </div>
            <div class="contents">
              <dt>Kredit sesudah</dt>
              <dd class="font-mono tabular-nums">
                {{ quote.credits_after === null ? 'Tetap hingga akhir periode' : fmtCredits(quote.credits_after) }}
              </dd>
            </div>
            <div class="contents">
              <dt>Metode pembayaran</dt>
              <dd>{{ paymentMethodLabel }}</dd>
            </div>
            <div class="contents">
              <dt>Penawaran berlaku sampai</dt>
              <dd class="font-mono tabular-nums">{{ fmtDate(quote.expires_at, true) }}</dd>
            </div>
          </dl>
        </div>

        <p v-if="quote.sandbox" class="mt-4 rounded-box border border-base-300 bg-base-200/60 p-3 text-xs text-base-content/80">
          <strong>Midtrans Sandbox</strong> ·
          {{
            quote.sandbox === 'ready'
              ? 'Pembayaran uji tanpa uang nyata melalui simulator Midtrans.'
              : 'Pembayaran uji belum tersedia.'
          }}
        </p>

        <p class="mt-3 text-xs text-base-content/60">
          Dengan melanjutkan, Anda menyetujui
          <RouterLink to="/terms" class="link link-primary" @click="quoteDialog?.close()">Ketentuan Layanan</RouterLink>.
        </p>

        <p v-if="dialogError" role="alert" class="mt-3 text-sm text-error">{{ dialogError }}</p>

        <div class="modal-action">
          <button type="button" class="btn btn-ghost btn-sm" @click="quoteDialog?.close()">Batal</button>
          <button
            type="button"
            class="btn btn-primary btn-sm"
            :disabled="busy || quote.sandbox === 'unconfigured'"
            @click="confirmQuote">
            {{ confirmButtonLabel }}
          </button>
        </div>
      </div>
      <form method="dialog" class="modal-backdrop"><button>tutup</button></form>
    </dialog>
  </ConfigLayout>
</template>
