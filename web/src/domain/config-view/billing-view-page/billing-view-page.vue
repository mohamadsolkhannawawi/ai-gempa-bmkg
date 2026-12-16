<script setup lang="ts">
import { getInvoices, markInvoice, openSandbox, syncInvoice } from '@src/api-service/platform'
import { EmptyState } from '@src/components/empty-state'
import { PageHeader } from '@src/components/page-header'
import useGetProfile from '@src/hooks/use-get-profile'
import { Invoice } from '@src/types/platform'
import { apiError, fmtCredits, fmtDate, fmtIdr, INVOICE_STATUS } from '@src/utils/platform'
import { useQueryClient } from '@tanstack/vue-query'
import { onMounted, ref } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

const route = useRoute()
const cache = useQueryClient()
const busy = ref(false)
const { data: profile } = useGetProfile()
const invoices = ref<Invoice[]>([])
const loading = ref(true)
const STATUS = INVOICE_STATUS

async function load() {
  loading.value = true
  try {
    invoices.value = await getInvoices()
  } finally {
    loading.value = false
  }
}
async function payment(invoice: Invoice, pay = false) {
  busy.value = true
  try {
    const current = await syncInvoice(invoice._id)
    Object.assign(invoice, current)
    if (current.status === 'paid') {
      await cache.invalidateQueries({ queryKey: ['profile'] })
      toast.success('Midtrans Sandbox mengonfirmasi pembayaran')
    } else if (current.status === 'void') toast.info('Transaksi berakhir. Buat invoice baru.')
    else if (pay) await openSandbox(invoice._id)
    else toast.info('Menunggu pembayaran di Midtrans Sandbox')
  } catch (error) {
    toast.error(apiError(error, 'Pembayaran belum bisa diperiksa'))
  } finally {
    busy.value = false
  }
}

onMounted(async () => {
  await load()
  const invoice = invoices.value.find(i => i._id === route.query.invoice)
  if (invoice?.provider === 'midtrans_sandbox' && profile.value?.role === 'org_admin') await payment(invoice)
})

async function mark(invoice: Invoice, status: 'paid' | 'void') {
  try {
    await markInvoice(invoice._id, status)
    toast.success(status === 'paid' ? 'Invoice ditandai lunas' : 'Invoice dibatalkan')
    await load()
  } catch (error) {
    toast.error(apiError(error, 'Invoice gagal diperbarui'))
  }
}
</script>

<template>
  <ConfigLayout>
    <div class="app-page">
      <PageHeader title="Invoice" description="Periksa status pembayaran dan cetak invoice plan atau top-up." />
      <section class="app-card overflow-x-auto">
        <EmptyState v-if="loading" title="Memuat invoice" loading />
        <EmptyState v-else-if="!invoices.length" title="Belum ada invoice" icon="ri-file-list-3-line" />
        <table v-else class="app-table w-full">
          <thead>
            <tr><th>Nomor</th><th>Isi</th><th class="text-right">Jumlah</th><th>Status</th><th>Dibuat</th><th></th></tr>
          </thead>
          <tbody>
            <tr v-for="invoice in invoices" :key="invoice._id">
              <td class="font-mono text-sm">{{ invoice.number }}
                <div v-if="invoice.provider === 'midtrans_sandbox'" class="mt-1 text-xs text-info">Midtrans Sandbox</div>
              </td>
              <td class="text-sm">
                <div v-for="(item, i) in invoice.items" :key="i">
                  {{ item.type === 'plan' ? `Plan ${item.name}` : `Top-up ${fmtCredits(item.credits)} kredit` }}
                </div>
              </td>
              <td class="text-right font-mono tabular-nums">{{ fmtIdr(invoice.amount_idr) }}</td>
              <td><span class="badge badge-outline" :class="STATUS[invoice.status][1]">{{ STATUS[invoice.status][0] }}</span></td>
              <td class="font-mono text-xs tabular-nums">{{ fmtDate(invoice.created_at, true) }}</td>
              <td class="whitespace-nowrap text-right">
                <RouterLink
                  :to="`/config/billing/print/${invoice._id}`"
                  class="btn btn-ghost btn-xs"
                  :aria-label="`Cetak ${invoice.number}`">
                  <v-icon name="ri-printer-line" scale="0.85" /> Cetak
                </RouterLink>
                <template v-if="invoice.provider === 'midtrans_sandbox'">
                  <template v-if="profile?.role === 'org_admin' && invoice.status === 'pending'">
                    <button class="btn btn-ghost btn-xs" :disabled="busy" @click="payment(invoice)">Cek status</button>
                    <button class="btn btn-primary btn-xs" :disabled="busy" @click="payment(invoice, true)">Lanjut bayar</button>
                  </template>
                </template>
                <template v-else-if="profile?.role === 'superadmin' && invoice.status === 'pending'">
                  <button class="btn btn-success btn-xs" @click="mark(invoice, 'paid')">Tandai lunas</button>
                  <button class="btn btn-ghost btn-xs" @click="mark(invoice, 'void')">Batalkan</button>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </section>
    </div>
  </ConfigLayout>
</template>
