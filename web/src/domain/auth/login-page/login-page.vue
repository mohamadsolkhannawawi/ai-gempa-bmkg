<script setup lang="ts">
import { isOidc, login as oidcLogin, setLocalToken, signupAllowed, ssoClientConfig } from '@src/auth'
import { startSso, takeSsoError } from '@src/auth/sso'
import { SynerraLink } from '@src/components/synerra-link'
import { ThemeToggle } from '@src/components/theme-toggle'
import { IDLE_FLAG } from '@src/hooks/use-idle-logout'
import { LoginResponse } from '@src/types/auth'
import api from '@src/utils/api'
import { useMutation } from '@tanstack/vue-query'
import { AxiosError } from 'axios'
import { onMounted, ref } from 'vue'
import { toast } from 'vue3-toastify'

import { LoginForm, LoginSchema } from '../login-form'

// Login error codes (DESIGN §4.8)
const LOGIN_ERROR: Record<string, string> = {
  INVALID_CREDENTIALS: 'Username atau password salah.',
  ACCOUNT_LOCKED: 'Akun dikunci sementara karena terlalu banyak percobaan gagal. Coba lagi dalam 15 menit.',
  ACCOUNT_DISABLED: 'Akun ini dinonaktifkan oleh admin organisasi.',
  EMAIL_NOT_VERIFIED: 'Email belum diverifikasi. Buka tautan verifikasi di email Anda.'
}

// Signed out by useIdleLogout: say why once the page has reloaded.
try {
  if (sessionStorage.getItem(IDLE_FLAG)) {
    sessionStorage.removeItem(IDLE_FLAG)
    onMounted(() => toast.info('Sesi berakhir karena tidak ada aktivitas'))
  }
} catch {
  // storage unavailable
}

// SSO next to the password form (PRD D14); a refused SSO sign-in leaves its reason here.
const ssoOffered = !isOidc() && ssoClientConfig() !== null
const ssoError = ref(takeSsoError())
const ssoStarting = ref(false)
const signInWithSso = () => {
  ssoStarting.value = true
  void startSso()
}

const onLoginSuccess = (data: LoginResponse) => {
  if (data.data) setLocalToken(data.data.access_token)
  location.reload()
}

const { isPending, mutate: login } = useMutation({
  mutationFn: (data: LoginSchema) =>
    api<LoginResponse>({
      method: 'POST',
      url: '/user/login',
      data
    }),
  onSuccess({ data }) {
    if (data) onLoginSuccess(data)
  },
  onError: (error: AxiosError<{ code?: string; message?: string }>) => {
    const { code = '', message } = error.response?.data ?? {}
    // These carry the remaining attempts / lockout time in the API message.
    const fromApi = ['INVALID_CREDENTIALS', 'ACCOUNT_LOCKED'].includes(code) ? message : undefined
    toast.error(fromApi || LOGIN_ERROR[code] || 'Login gagal. Coba lagi beberapa saat lagi.')
  }
})
</script>

<template>
  <div class="relative flex min-h-full flex-col bg-base-200/50">
    <div class="absolute right-4 top-4 flex items-center gap-1"><SynerraLink /><ThemeToggle /></div>

    <div class="flex flex-1 items-center justify-center px-4 py-10">
      <div class="w-full max-w-[400px]">
        <div class="mb-8 flex flex-col items-center gap-3 text-center">
          <img src="/seisra.svg" alt="" class="h-12 w-12 object-contain" />
          <div>
            <div class="text-xs font-semibold uppercase tracking-[0.18em] text-base-content/50">Seisra</div>
            <h1 class="mt-1 text-2xl font-bold tracking-tight text-base-content">Masuk ke akun Anda</h1>
            <p class="mt-1 text-sm text-base-content/60">Pemantauan gempa dan jaringan seismik</p>
          </div>
        </div>

        <div class="app-card p-6 sm:p-8">
          <button v-if="isOidc()" class="btn btn-primary w-full" @click="oidcLogin()">Masuk dengan SSO</button>
          <template v-else>
            <LoginForm :is-loading="isPending" @submit="login" />
            <template v-if="ssoOffered">
              <div class="divider my-5 text-xs text-base-content/50">atau</div>
              <div v-if="ssoError" role="alert" class="alert alert-error mb-3 py-2 text-sm">{{ ssoError }}</div>
              <button
                type="button"
                class="btn btn-outline w-full"
                :disabled="ssoStarting || isPending"
                @click="signInWithSso">
                <span v-if="ssoStarting" class="loading loading-spinner loading-sm" />
                Masuk dengan SSO
              </button>
              <p class="mt-2 text-xs text-base-content/60">
                Satu akun untuk Synerra dan Seisra. Username SSO harus sama dengan akun Seisra Anda.
              </p>
            </template>
          </template>
        </div>

        <p v-if="signupAllowed()" class="mt-6 text-center text-sm text-base-content/70">
          Belum punya akun? <RouterLink to="/signup" class="link link-primary">Daftar</RouterLink>
        </p>
        <p v-else class="mt-6 text-center text-xs text-base-content/50">Akses terbatas untuk operator terdaftar.</p>
        <p class="mt-3 text-center text-xs text-base-content/60">
          <RouterLink to="/terms" class="link link-hover">Ketentuan Layanan</RouterLink>
        </p>
      </div>
    </div>
  </div>
</template>
