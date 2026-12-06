<script setup lang="ts">
import { computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue3-toastify'

import { AdminLayout } from './components/admin-layout'
import { FullScreenLoading } from './components/full-screen-loading'
import { LoginPage } from './domain/auth/login-page'
import useGetProfile from './hooks/use-get-profile'

const route = useRoute()
const router = useRouter()
const { data: profile, isLoading } = useGetProfile()
const isPublic = computed(() => route.meta.public === true)

window.socketData = {}

// Pages limited to some roles (route meta.roles): others go back home (DESIGN §2.1).
watch(
  [() => route.fullPath, profile],
  () => {
    const roles = route.meta.roles
    if (profile.value && roles && !roles.includes(profile.value.role as never)) {
      toast.error('Anda tidak punya akses ke halaman ini')
      router.replace('/')
    }
  },
  { immediate: true }
)
</script>

<template>
  <div class="w-full h-dvh print:h-auto">
    <RouterView v-if="isPublic" />
    <FullScreenLoading v-else-if="isLoading" />
    <LoginPage v-else-if="!profile" />
    <AdminLayout v-else>
      <RouterView />
    </AdminLayout>
  </div>
</template>
