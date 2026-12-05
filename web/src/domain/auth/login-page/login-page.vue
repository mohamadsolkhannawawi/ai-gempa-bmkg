<script setup lang="ts">
import { isOidc, login as oidcLogin, setLocalToken } from '@src/auth'
import { ThemeToggle } from '@src/components/theme-toggle'
import { LoginResponse } from '@src/types/auth'
import api from '@src/utils/api'
import { useMutation } from '@tanstack/vue-query'
import { AxiosError } from 'axios'
import { toast } from 'vue3-toastify'

import { LoginForm, LoginSchema } from '../login-form'

// Login error codes (DESIGN §4.8)
const LOGIN_ERROR: Record<string, string> = {
  INVALID_CREDENTIALS: 'Username atau password salah.',
  ACCOUNT_DISABLED: 'Akun ini dinonaktifkan oleh admin organisasi.',
  EMAIL_NOT_VERIFIED: 'Email belum diverifikasi. Buka tautan verifikasi di email Anda.'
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
  onError: (error: AxiosError<{ code?: string }>) => {
    toast.error(LOGIN_ERROR[error.response?.data?.code ?? ''] ?? 'Login gagal. Coba lagi beberapa saat lagi.')
  }
})
</script>

<template>
  <div class="relative flex min-h-full flex-col bg-base-200/50">
    <div class="absolute right-4 top-4"><ThemeToggle /></div>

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
          <LoginForm v-else :is-loading="isPending" @submit="login" />
        </div>

        <p class="mt-6 text-center text-xs text-base-content/50">Akses terbatas untuk operator terdaftar.</p>
      </div>
    </div>
  </div>
</template>
