<script setup lang="ts">
import { getAuditLog, verifyAuditChain } from '@src/api-service/platform'
import { EmptyState } from '@src/components/empty-state'
import { PageHeader } from '@src/components/page-header'
import { ReportLabel } from '@src/components/report-label'
import useGetProfile from '@src/hooks/use-get-profile'
import { AuditChainCheck, AuditEntry } from '@src/types/platform'
import { apiError, fmtDate } from '@src/utils/platform'
import { computed, ref, watch } from 'vue'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

// Audit log (security events and admin changes). The API scopes it: superadmin sees every
// organization, org_admin only their own. Paged newest first with `before`.
const ACTION_LABEL: Record<string, string> = {
  'auth.login': 'Masuk',
  'auth.password_change': 'Ganti password',
  'auth.password_reset': 'Reset password',
  'org.signup': 'Daftar organisasi',
  'org.invite_create': 'Buat undangan',
  'org.invite_revoke': 'Batalkan undangan',
  'org.invite_accept': 'Terima undangan',
  'org.member_update': 'Ubah anggota',
  'org.member_deactivate': 'Nonaktifkan anggota',
  'org.settings_update': 'Ubah pengaturan organisasi',
  'station.enable': 'Aktifkan stasiun',
  'station.disable': 'Nonaktifkan stasiun',
  'station.create': 'Tambah stasiun',
  'station.update': 'Ubah stasiun',
  'station.delete': 'Hapus stasiun',
  'station.import': 'Impor stasiun',
  'pipeline.apply': 'Terapkan pipeline',
  'pipeline.revert_default': 'Kembali ke pipeline default',
  'billing.checkout': 'Checkout tagihan',
  'billing.invoice_mark': 'Ubah status invoice',
  'admin.org_create': 'Buat organisasi',
  'admin.org_update': 'Ubah organisasi',
  'admin.plan_update': 'Ubah plan',
  'admin.catalog_update': 'Ubah katalog tier',
  'admin.model_register': 'Daftarkan model card',
  'admin.alert_resolve': 'Selesaikan alert',
  'event.commit': 'Simpan koreksi event',
  'data.write': 'Ubah data (API lama)',
  'run.create': 'Buat run',
  'run.delete': 'Hapus run',
  'access.denied': 'Akses ditolak'
}
// detail.reason of a failed auth.login
const REASON_LABEL: Record<string, string> = {
  invalid_credentials: 'password salah',
  locked: 'akun dikunci',
  disabled: 'akun nonaktif',
  email_not_verified: 'email belum diverifikasi'
}
const reasonOf = (entry: AuditEntry) => {
  const reason = entry.result === 'failure' ? entry.detail?.reason : undefined
  return typeof reason === 'string' ? REASON_LABEL[reason] ?? reason : ''
}
const PAGE = 50

const { data: profile } = useGetProfile()
const items = ref<AuditEntry[]>([])
const nextBefore = ref<string | null>(null)
const action = ref('')
const loading = ref(false)

async function load(more = false) {
  loading.value = true
  try {
    const page = await getAuditLog({
      limit: PAGE,
      before: more ? nextBefore.value ?? undefined : undefined,
      action: action.value || undefined
    })
    items.value = more ? [...items.value, ...page.items] : page.items
    nextBefore.value = page.next_before
  } catch (error) {
    toast.error(apiError(error, 'Log audit gagal dimuat'))
  } finally {
    loading.value = false
  }
}
watch(action, () => load(), { immediate: true })

// superadmin only: recompute the hash chain over every entry (GET /admin/audit/verify)
const chain = ref<AuditChainCheck | null>(null)
const checking = ref(false)
async function checkChain() {
  checking.value = true
  try {
    chain.value = await verifyAuditChain()
  } catch (error) {
    toast.error(apiError(error, 'Integritas log audit gagal diperiksa'))
  } finally {
    checking.value = false
  }
}
watch(() => profile.value?.role, (role) => { if (role === 'superadmin') checkChain() }, { immediate: true })

const audience = computed(() =>
  profile.value?.role === 'superadmin' ? 'superadmin Seisra' : `admin ${profile.value?.org?.name ?? 'organisasi'}`)
const period = computed(() =>
  items.value.length ? `${fmtDate(items.value[items.value.length - 1].at, true)} s.d. ${fmtDate(items.value[0].at, true)}` : '—')
const shownAt = ref(fmtDate(new Date().toISOString(), true))
watch(items, () => { shownAt.value = fmtDate(new Date().toISOString(), true) })

const objectOf = (entry: AuditEntry) => [entry.object_type, entry.object_id].filter(Boolean).join(' · ') || '—'
</script>

<template>
  <ConfigLayout>
    <div class="app-page">
      <PageHeader
        title="Log Audit"
        :description="
          profile?.role === 'superadmin'
            ? 'Kejadian keamanan dan perubahan admin di semua organisasi.'
            : `Kejadian keamanan dan perubahan admin di ${profile?.org?.name ?? 'organisasi Anda'}.`
        ">
        <template #actions>
          <select v-model="action" class="select select-bordered select-sm" aria-label="Filter aksi">
            <option value="">Semua aksi</option>
            <option v-for="(label, key) in ACTION_LABEL" :key="key" :value="key">{{ label }}</option>
          </select>
        </template>
      </PageHeader>

      <section v-if="profile?.role === 'superadmin'" class="app-card mb-4 flex flex-wrap items-center gap-3 p-4">
        <v-icon
          :name="!chain ? 'ri-shield-line' : chain.intact ? 'ri-shield-check-line' : 'ri-shield-cross-line'"
          scale="1.4"
          :class="!chain ? 'text-base-content/50' : chain.intact ? 'text-success' : 'text-error'"
          aria-hidden="true" />
        <div class="min-w-0 flex-1 text-sm">
          <p class="font-medium">
            {{ !chain ? 'Integritas log audit belum diperiksa' : chain.intact ? 'Rantai hash log audit utuh' : `Rantai hash rusak mulai entri #${chain.broken_seq}` }}
          </p>
          <p v-if="chain" class="text-xs text-base-content/60">
            {{ chain.entries }} entri diperiksa ulang SHA-256 pada {{ fmtDate(chain.checked_at, true) }}
          </p>
        </div>
        <button class="btn btn-outline btn-sm" :disabled="checking" @click="checkChain">
          <span v-if="checking" class="loading loading-spinner loading-xs" />
          Periksa integritas
        </button>
      </section>

      <section class="app-card overflow-x-auto">
        <EmptyState v-if="loading && !items.length" title="Memuat log audit" loading />
        <EmptyState v-else-if="!items.length" title="Belum ada catatan" icon="ri-history-line" />
        <table v-else class="app-table w-full">
          <thead>
            <tr><th>Waktu</th><th>Pengguna</th><th>Aksi</th><th>Objek</th><th>IP</th><th>Hasil</th></tr>
          </thead>
          <tbody>
            <tr v-for="entry in items" :key="entry._id">
              <td class="whitespace-nowrap font-mono text-xs tabular-nums">{{ fmtDate(entry.at, true) }}</td>
              <td class="text-sm">{{ entry.actor_username ?? '—' }}</td>
              <td class="text-sm">
                <span :title="entry.action">{{ ACTION_LABEL[entry.action] ?? entry.action }}</span>
                <span v-if="reasonOf(entry)" class="block text-xs text-base-content/60">{{ reasonOf(entry) }}</span>
              </td>
              <td class="max-w-xs truncate font-mono text-xs" :title="entry.detail ? JSON.stringify(entry.detail) : undefined">
                {{ objectOf(entry) }}
              </td>
              <td class="font-mono text-xs">{{ entry.ip ?? '—' }}</td>
              <td>
                <span class="badge badge-outline" :class="entry.result === 'success' ? 'badge-success' : 'badge-error'">
                  {{ entry.result === 'success' ? 'Berhasil' : 'Gagal' }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
        <div v-if="items.length" class="border-t border-base-300 px-4 py-2">
          <ReportLabel :audience="audience" :period="period" :produced-at="shownAt" />
        </div>
        <div v-if="nextBefore && items.length" class="flex justify-center border-t border-base-300 p-3">
          <button class="btn btn-ghost btn-sm" :disabled="loading" @click="load(true)">
            <span v-if="loading" class="loading loading-spinner loading-xs" />
            Muat lagi
          </button>
        </div>
      </section>
    </div>
  </ConfigLayout>
</template>
