<script setup lang="ts">
import { verifyEmail } from '@src/api-service/platform'
import { PublicShell } from '@src/components/public-shell'
import { apiError } from '@src/utils/platform'
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const state = ref<'loading' | 'ok' | 'error'>('loading')
const message = ref('')

onMounted(async () => {
  try {
    message.value = (await verifyEmail(String(route.query.token ?? ''))).message
    state.value = 'ok'
  } catch (e) {
    message.value = apiError(e, 'Tautan verifikasi tidak valid')
    state.value = 'error'
  }
})
</script>

<template>
  <PublicShell title="Verifikasi email">
    <p v-if="state === 'loading'" class="text-sm text-base-content/70">
      <span class="loading loading-spinner loading-xs" /> Memeriksa tautan…
    </p>
    <div v-else class="space-y-4 text-sm">
      <p :class="state === 'ok' ? 'text-success' : 'text-error'">
        {{ state === 'ok' ? 'Email terverifikasi. Silakan masuk.' : message }}
      </p>
      <RouterLink to="/" class="btn btn-primary w-full">Masuk</RouterLink>
    </div>
  </PublicShell>
</template>
