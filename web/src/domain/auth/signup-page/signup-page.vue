<script setup lang="ts">
import { signup } from '@src/api-service/platform'
import { Input } from '@src/components/input/input'
import { PublicShell } from '@src/components/public-shell'
import { apiError, PASSWORD_POLICY } from '@src/utils/platform'
import { computed, ref } from 'vue'

// Self-signup (only when the server sets ALLOW_SELF_SIGNUP=true): a new organization on the free
// plan with the default pipeline, after email verification (PRD FR-A3).
const form = ref({ org_name: '', username: '', email: '', password: '' })
const busy = ref(false)
const done = ref(false)
const error = ref('')
const passwordError = computed(() => (form.value.password && form.value.password.length < 8 ? 'Minimal 8 karakter' : ''))

async function submit() {
  busy.value = true
  error.value = ''
  try {
    await signup(form.value)
    done.value = true
  } catch (e) {
    error.value = apiError(e, 'Pendaftaran belum dibuka di server ini')
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PublicShell title="Daftar organisasi" description="Mulai gratis: 5 stasiun dan 30.000 kredit per bulan.">
    <div v-if="done" class="space-y-2 text-sm">
      <p class="font-semibold">Periksa email Anda.</p>
      <p class="text-base-content/70">Klik tautan verifikasi untuk mengaktifkan akun, lalu masuk.</p>
    </div>
    <form v-else class="space-y-3" @submit.prevent="submit">
      <Input v-model="form.org_name" label="Nama organisasi" />
      <Input v-model="form.email" label="Email" type="email" autocomplete="email" />
      <Input v-model="form.username" label="Username" autocomplete="username" />
      <Input v-model="form.password" label="Password" type="password" autocomplete="new-password" :error="passwordError" />
      <p class="text-xs text-base-content/60">{{ PASSWORD_POLICY }}</p>
      <p v-if="error" class="text-sm text-error">{{ error }}</p>
      <p class="text-xs text-base-content/60">
        Dengan mendaftar, Anda menyetujui <RouterLink to="/terms" class="link link-primary">Ketentuan Layanan</RouterLink>.
      </p>
      <button class="btn btn-primary w-full" :disabled="busy || !!passwordError || Object.values(form).some((v) => !v)">
        Daftar
      </button>
    </form>
  </PublicShell>
</template>
