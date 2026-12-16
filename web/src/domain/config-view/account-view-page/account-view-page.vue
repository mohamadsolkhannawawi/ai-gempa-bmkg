<script setup lang="ts">
import { changePassword } from '@src/api-service/platform'
import { accountUrl, isOidc } from '@src/auth'
import { Input } from '@src/components/input/input'
import { PageHeader } from '@src/components/page-header'
import useGetProfile from '@src/hooks/use-get-profile'
import { apiError, PASSWORD_POLICY, ROLE_LABEL } from '@src/utils/platform'
import { useQueryClient } from '@tanstack/vue-query'
import { computed, ref } from 'vue'
import { toast } from 'vue3-toastify'

import { ConfigLayout } from '../config-layout'

const { data: profile } = useGetProfile()
const queryClient = useQueryClient()
const oldPassword = ref('')
const newPassword = ref('')
const repeat = ref('')
const saving = ref(false)
const error = computed(() => {
  if (newPassword.value && newPassword.value.length < 8) return 'Minimal 8 karakter'
  if (repeat.value && repeat.value !== newPassword.value) return 'Password tidak sama'
  return ''
})

async function save() {
  if (!profile.value || error.value) return
  saving.value = true
  try {
    const result = await changePassword(profile.value._id, oldPassword.value, newPassword.value)
    if (!result.status) throw new Error(result.message)
    toast.success('Password diganti')
    oldPassword.value = newPassword.value = repeat.value = ''
    await queryClient.invalidateQueries({ queryKey: ['profile'] })
  } catch (e) {
    // 400 VALIDATION_ERROR carries the policy reason in Indonesian; a wrong old password is 200 status:false
    toast.error(
      (e as Error).message === 'please check your credentials'
        ? 'Password lama salah'
        : apiError(e, 'Password gagal diganti')
    )
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <ConfigLayout>
    <div class="app-page ml-0 max-w-2xl">
      <PageHeader title="Akun" description="Profil akun Anda dan penggantian password." />
      <section class="app-card mb-6 p-5">
        <dl class="app-dl app-dl-start">
          <div class="contents">
            <dt>Username</dt>
            <dd>{{ profile?.username }}</dd>
          </div>
          <div class="contents">
            <dt>Organisasi</dt>
            <dd>{{ profile?.org?.name ?? '—' }}</dd>
          </div>
          <div class="contents">
            <dt>Role</dt>
            <dd>{{ profile ? (ROLE_LABEL[profile.role as keyof typeof ROLE_LABEL] ?? profile.role) : '' }}</dd>
          </div>
        </dl>
      </section>
      <section v-if="isOidc()" class="app-card space-y-3 p-5">
        <h2 class="font-semibold">Password & keamanan</h2>
        <p class="text-sm text-base-content/70">Akun dikelola lewat Keycloak (single sign-on).</p>
        <a :href="accountUrl()" class="btn btn-primary btn-sm">Kelola akun</a>
      </section>
      <section v-else class="app-card space-y-3 p-5">
        <h2 class="font-semibold">Ganti password</h2>
        <p v-if="profile?.must_change_password" class="text-sm text-warning">
          Anda masuk dengan password sementara; ganti sekarang.
        </p>
        <Input v-model="oldPassword" label="Password saat ini" type="password" autocomplete="current-password" />
        <Input v-model="newPassword" label="Password baru" type="password" autocomplete="new-password" />
        <p class="text-xs text-base-content/60">{{ PASSWORD_POLICY }} Tidak boleh sama dengan 3 password terakhir.</p>
        <Input
          v-model="repeat"
          label="Ulangi password baru"
          type="password"
          autocomplete="new-password"
          :error="error" />
        <div class="flex justify-end">
          <button
            class="btn btn-primary btn-sm"
            :disabled="saving || !!error || !oldPassword || !newPassword || !repeat"
            @click="save">
            Simpan
          </button>
        </div>
      </section>
      <p class="mt-4 text-xs text-base-content/60">
        <RouterLink to="/terms" class="link link-hover">Ketentuan Layanan</RouterLink>
      </p>
    </div>
  </ConfigLayout>
</template>
