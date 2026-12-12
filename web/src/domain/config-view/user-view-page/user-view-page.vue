<script setup lang="ts">
import {
  createInvite,
  deactivateMember,
  getInvites,
  getMembers,
  resetMemberPassword,
  revokeInvite,
  updateMember
} from '@src/api-service/platform'
import { isOidc } from '@src/auth'
import { EmptyState } from '@src/components/empty-state'
import { Input } from '@src/components/input/input'
import { PageHeader } from '@src/components/page-header'
import useGetProfile from '@src/hooks/use-get-profile'
import { Invite, Member, Role } from '@src/types/platform'
import { apiError, fmtDate, ROLE_LABEL } from '@src/utils/platform'
import { computed, onMounted, ref } from 'vue'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

// Members of the organization and invitations (DESIGN §6.5). Members are deactivated, never
// deleted, so their past corrections keep an author.
const { data: profile } = useGetProfile()
const members = ref<Member[]>([])
const invites = ref<Invite[]>([])
const loading = ref(true)
const assignable = computed<Role[]>(() =>
  profile.value?.role === 'superadmin'
    ? ['org_admin', 'operator', 'viewer', 'superadmin']
    : ['org_admin', 'operator', 'viewer']
)

async function load() {
  loading.value = true
  try {
    ;[members.value, invites.value] = await Promise.all([getMembers(), getInvites()])
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function changeRole(member: Member, role: Role) {
  try {
    await updateMember(member._id, { role })
    member.role = role
    toast.success('Role diperbarui')
  } catch (error) {
    toast.error(apiError(error, 'Role gagal diubah'))
  }
}

async function setActive(member: Member, active: boolean) {
  try {
    if (active) await updateMember(member._id, { is_active: true })
    else await deactivateMember(member._id)
    member.is_active = active
  } catch (error) {
    toast.error(apiError(error, 'Status gagal diubah'))
  }
}

const resetDialog = ref<HTMLDialogElement | null>(null)
const temporaryPassword = ref('')
async function reset(member: Member) {
  try {
    const result = await resetMemberPassword(member._id)
    if (isOidc()) return void toast.success('Email atur ulang password dikirim lewat Keycloak')
    temporaryPassword.value = result.temporary_password
    resetDialog.value?.showModal()
  } catch (error) {
    toast.error(apiError(error, 'Reset gagal'))
  }
}

const inviteDialog = ref<HTMLDialogElement | null>(null)
const inviteTarget = ref('')
const inviteRole = ref<Role>('operator')
const inviteLink = ref('')
async function sendInvite() {
  try {
    const result = await createInvite({ email_or_username: inviteTarget.value, role: inviteRole.value })
    if (isOidc()) {
      // Keycloak creates the account now and emails the activation link
      toast.success('Akun dibuat, email aktivasi dikirim')
      inviteDialog.value?.close()
      return void load()
    }
    inviteLink.value = result.link
    invites.value = await getInvites()
  } catch (error) {
    toast.error(apiError(error, 'Undangan gagal dibuat'))
  }
}
function openInvite() {
  inviteTarget.value = ''
  inviteRole.value = 'operator'
  inviteLink.value = ''
  inviteDialog.value?.showModal()
}
async function copy(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    toast.success('Disalin')
  } catch {
    toast.info('Salin tautan secara manual')
  }
}
async function revoke(invite: Invite) {
  await revokeInvite(invite._id)
  invites.value = invites.value.filter((i) => i._id !== invite._id)
}
</script>

<template>
  <ConfigLayout>
    <div class="app-page">
      <PageHeader title="Anggota" :description="`Pengguna organisasi ${profile?.org?.name ?? ''}`">
        <template #actions>
          <button class="btn btn-primary btn-sm" @click="openInvite">+ Undang</button>
        </template>
      </PageHeader>

      <section class="app-card mb-6 overflow-x-auto">
        <EmptyState v-if="loading" title="Memuat anggota" loading />
        <table v-else class="app-table w-full">
          <thead>
            <tr>
              <th>Pengguna</th>
              <th>Role</th>
              <th>Status</th>
              <th class="text-right">Aksi</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="member in members" :key="member._id">
              <td>
                <div class="font-semibold">{{ member.username }}</div>
                <div class="text-xs text-base-content/60">{{ member.email }}</div>
              </td>
              <td>
                <select
                  class="select select-bordered select-sm"
                  :value="member.role"
                  :disabled="member._id === profile?._id"
                  :aria-label="`Role ${member.username}`"
                  @change="changeRole(member, ($event.target as HTMLSelectElement).value as Role)">
                  <option v-for="role in assignable" :key="role" :value="role">{{ ROLE_LABEL[role] }}</option>
                </select>
              </td>
              <td>
                <span class="badge badge-outline" :class="member.is_active ? 'badge-success' : 'badge-ghost'">
                  {{ member.is_active ? 'Aktif' : 'Nonaktif' }}
                </span>
                <span v-if="member.must_change_password" class="badge badge-warning badge-outline ml-1"
                  >Password sementara</span
                >
              </td>
              <td class="whitespace-nowrap text-right">
                <template v-if="member._id !== profile?._id">
                  <button class="btn btn-ghost btn-xs" @click="reset(member)">Reset password</button>
                  <button class="btn btn-ghost btn-xs" @click="setActive(member, !member.is_active)">
                    {{ member.is_active ? 'Nonaktifkan' : 'Aktifkan' }}
                  </button>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </section>

      <h2 class="app-section-title mb-3">Undangan tertunda</h2>
      <section class="app-card overflow-x-auto">
        <EmptyState v-if="!invites.length" title="Tidak ada undangan" icon="ri-mail-line" />
        <table v-else class="app-table w-full">
          <thead>
            <tr>
              <th>Untuk</th>
              <th>Role</th>
              <th>Berlaku sampai</th>
              <th class="text-right">Aksi</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="invite in invites" :key="invite._id">
              <td>{{ invite.email_or_username }}</td>
              <td>{{ ROLE_LABEL[invite.role] }}</td>
              <td class="font-mono text-xs tabular-nums">
                {{ fmtDate(invite.expires_at, true) }}
                <span v-if="invite.expired" class="badge badge-ghost ml-1">kedaluwarsa</span>
              </td>
              <td class="text-right"><button class="btn btn-ghost btn-xs" @click="revoke(invite)">Batalkan</button></td>
            </tr>
          </tbody>
        </table>
      </section>
    </div>

    <dialog ref="inviteDialog" class="modal" aria-labelledby="invite-title">
      <div class="app-modal-box">
        <h3 id="invite-title" class="text-lg font-semibold">Undang anggota</h3>
        <template v-if="!inviteLink">
          <div class="mt-4 space-y-3">
            <Input v-model="inviteTarget" label="Email atau username" />
            <label class="form-control">
              <span class="mb-1.5 text-sm font-medium">Role</span>
              <select v-model="inviteRole" class="select select-bordered">
                <option v-for="role in assignable.filter((r) => r !== 'superadmin')" :key="role" :value="role">
                  {{ ROLE_LABEL[role] }}
                </option>
              </select>
            </label>
          </div>
          <div class="modal-action">
            <button class="btn btn-ghost btn-sm" @click="inviteDialog?.close()">Batal</button>
            <button class="btn btn-primary btn-sm" :disabled="!inviteTarget" @click="sendInvite">Buat undangan</button>
          </div>
        </template>
        <template v-else>
          <p class="mt-2 text-sm text-base-content/70">
            Kirim tautan ini (berlaku 72 jam). Jika email dikonfigurasi, tautan juga dikirim otomatis.
          </p>
          <div class="mt-3 flex gap-2">
            <input
              class="input input-bordered input-sm w-full font-mono text-xs"
              :value="inviteLink"
              readonly
              aria-label="Tautan undangan" />
            <button class="btn btn-sm" @click="copy(inviteLink)">Salin</button>
          </div>
          <div class="modal-action">
            <button class="btn btn-primary btn-sm" @click="inviteDialog?.close()">Selesai</button>
          </div>
        </template>
      </div>
      <form method="dialog" class="modal-backdrop"><button>tutup</button></form>
    </dialog>

    <dialog ref="resetDialog" class="modal" aria-labelledby="reset-title">
      <div class="app-modal-box">
        <h3 id="reset-title" class="text-lg font-semibold">Password sementara</h3>
        <p class="mt-2 text-sm text-base-content/70">Tampil sekali. Pengguna wajib menggantinya saat masuk.</p>
        <div class="mt-3 flex gap-2">
          <input
            class="input input-bordered input-sm w-full font-mono"
            :value="temporaryPassword"
            readonly
            aria-label="Password sementara" />
          <button class="btn btn-sm" @click="copy(temporaryPassword)">Salin</button>
        </div>
        <div class="modal-action">
          <button class="btn btn-primary btn-sm" @click="resetDialog?.close()">Tutup</button>
        </div>
      </div>
    </dialog>
  </ConfigLayout>
</template>
