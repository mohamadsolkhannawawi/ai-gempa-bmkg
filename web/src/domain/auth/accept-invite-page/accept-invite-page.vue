<script setup lang="ts">
import { acceptInvite } from '@src/api-service/platform'
import { Input } from '@src/components/input/input'
import { PublicShell } from '@src/components/public-shell'
import { apiError, PASSWORD_POLICY } from '@src/utils/platform'
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue3-toastify'

const route = useRoute()
const router = useRouter()
const token = computed(() => String(route.query.token ?? ''))
const username = ref('')
const password = ref('')
const repeat = ref('')
const busy = ref(false)
const error = computed(() =>
  password.value && password.value.length < 8
    ? 'Minimal 8 karakter'
    : repeat.value && repeat.value !== password.value
      ? 'Password tidak sama'
      : ''
)

async function submit() {
  busy.value = true
  try {
    await acceptInvite({ token: token.value, username: username.value, password: password.value })
    toast.success('Akun dibuat, silakan masuk')
    router.replace('/')
  } catch (e) {
    toast.error(apiError(e, 'Undangan tidak valid'))
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <PublicShell title="Terima undangan" description="Buat akun untuk bergabung dengan organisasi Anda.">
    <p v-if="!token" class="text-sm text-error">Tautan undangan tidak lengkap. Buka tautan dari email atau admin organisasi.</p>
    <form v-else class="space-y-3" @submit.prevent="submit">
      <Input v-model="username" label="Username" autocomplete="username" />
      <Input v-model="password" label="Password" type="password" autocomplete="new-password" />
      <p class="text-xs text-base-content/60">{{ PASSWORD_POLICY }}</p>
      <Input v-model="repeat" label="Ulangi password" type="password" autocomplete="new-password" :error="error" />
      <button class="btn btn-primary w-full" :disabled="busy || !!error || !username || !password || !repeat">Buat akun</button>
    </form>
  </PublicShell>
</template>
