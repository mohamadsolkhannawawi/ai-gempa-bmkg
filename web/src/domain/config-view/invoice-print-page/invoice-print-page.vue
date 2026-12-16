<script setup lang="ts">
import { getAdminOrgs, getInvoices } from '@src/api-service/platform'
import { EmptyState } from '@src/components/empty-state'
import useGetProfile from '@src/hooks/use-get-profile'
import { Invoice } from '@src/types/platform'
import { apiError, fmtCredits, fmtDate, fmtIdr, INVOICE_STATUS } from '@src/utils/platform'
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

// Print-friendly invoice. Every amount is the API's integer Rupiah, only formatted here.
// The sheet always uses the light theme so it prints black on white.
const route = useRoute()
const { data: profile } = useGetProfile()
const invoice = ref<Invoice | null>(null)
const orgName = ref('')
const loading = ref(true)
const error = ref('')
const printedAt = new Date().toLocaleString('id-ID', { dateStyle: 'long', timeStyle: 'short' })

onMounted(async () => {
  try {
    // shortcut: no GET /billing/invoices/:id yet, so pick it from the list (max 200 rows)
    invoice.value = (await getInvoices()).find((i) => i._id === route.params.id) ?? null
    if (!invoice.value) return void (error.value = 'Invoice tidak ditemukan')
    orgName.value =
      invoice.value.org_id === profile.value?.org?.id
        ? profile.value.org.name
        : profile.value?.role === 'superadmin'
          ? (await getAdminOrgs()).find((o) => o._id === invoice.value?.org_id)?.name ?? invoice.value.org_id
          : profile.value?.org?.name ?? ''
  } catch (e) {
    error.value = apiError(e, 'Invoice gagal dimuat')
  } finally {
    loading.value = false
  }
})

const month = (iso: string) => new Date(iso).toLocaleString('id-ID', { month: 'long', year: 'numeric' })
const itemLabel = (item: Invoice['items'][number]) =>
  item.type === 'plan'
    ? `Plan ${item.name ?? item.plan_id}${item.monthly_credits ? ` (${fmtCredits(item.monthly_credits)} kredit/bulan)` : ''}`
    : `Top-up ${fmtCredits(item.credits)} kredit`
const print = () => window.print()
</script>

<template>
  <div class="app-page max-w-3xl print:max-w-none print:p-0">
    <div class="mb-4 flex items-center justify-between gap-2 print:hidden">
      <RouterLink to="/config/billing" class="btn btn-ghost btn-sm">
        <v-icon name="ri-arrow-left-line" /> Kembali ke invoice
      </RouterLink>
      <button class="btn btn-primary btn-sm" :disabled="!invoice" @click="print">
        <v-icon name="ri-printer-line" /> Cetak
      </button>
    </div>

    <EmptyState v-if="loading" title="Memuat invoice" loading />
    <EmptyState v-else-if="!invoice" :title="error" icon="ri-file-list-3-line" />

    <article
      v-else
      data-theme="seisra"
      class="app-card bg-base-100 p-6 text-base-content sm:p-10 print:rounded-none print:border-0 print:p-0 print:shadow-none">
      <header class="flex flex-wrap items-start justify-between gap-4 border-b border-base-300 pb-6">
        <div class="flex items-center gap-3">
          <img src="/seisra.svg" alt="" class="h-10 w-10 object-contain" />
          <div>
            <div class="text-lg font-bold tracking-tight">Seisra</div>
            <div class="text-xs text-base-content/60">Seismic Monitoring</div>
          </div>
        </div>
        <div class="text-right">
          <h1 class="text-2xl font-bold tracking-tight">Invoice</h1>
          <div class="font-mono text-sm">{{ invoice.number }}</div>
          <span class="badge badge-outline mt-2" :class="INVOICE_STATUS[invoice.status][1]">
            {{ INVOICE_STATUS[invoice.status][0] }}
          </span>
        </div>
      </header>

      <dl class="app-dl mt-6 max-w-md">
        <div class="contents">
          <dt>Ditagihkan kepada</dt>
          <dd>{{ orgName }}</dd>
        </div>
        <div class="contents">
          <dt>Tanggal invoice</dt>
          <dd>{{ fmtDate(invoice.created_at, true) }}</dd>
        </div>
        <div class="contents">
          <!-- invoices carry no period of their own: the billing month is the month of issue -->
          <dt>Bulan tagihan</dt>
          <dd>{{ month(invoice.created_at) }}</dd>
        </div>
        <div v-if="invoice.marked_at" class="contents">
          <dt>{{ invoice.status === 'void' ? 'Dibatalkan' : 'Dibayar' }}</dt>
          <dd>{{ fmtDate(invoice.marked_at, true) }}</dd>
        </div>
      </dl>

      <table class="app-table mt-8 w-full">
        <thead>
          <tr><th>Rincian</th><th class="text-right">Jumlah</th></tr>
        </thead>
        <tbody>
          <tr v-for="(item, i) in invoice.items" :key="i">
            <td>{{ itemLabel(item) }}</td>
            <td class="text-right font-mono tabular-nums">{{ fmtIdr(item.amount_idr) }}</td>
          </tr>
        </tbody>
        <tfoot>
          <tr>
            <th class="text-right">Total</th>
            <th class="text-right font-mono text-base tabular-nums">{{ fmtIdr(invoice.amount_idr) }}</th>
          </tr>
        </tfoot>
      </table>

      <p class="mt-6 text-xs text-base-content/60">
        {{ invoice.provider === 'midtrans_sandbox' ? 'Midtrans Sandbox. Transaksi uji tanpa uang asli. Tidak berlaku sebagai bukti pembayaran riil.' : 'Pembayaran dikonfirmasi manual oleh pengelola Seisra.' }}
      </p>

      <footer class="mt-10 flex flex-wrap justify-between gap-2 border-t border-base-300 pt-4 text-xs text-base-content/60">
        <span class="font-semibold">Rahasia — hanya untuk organisasi penerima</span>
        <span>Dicetak: {{ printedAt }} oleh {{ profile?.username }}</span>
      </footer>
    </article>
  </div>
</template>
