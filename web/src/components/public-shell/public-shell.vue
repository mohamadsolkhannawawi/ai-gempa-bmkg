<script setup lang="ts">
import { SynerraLink } from '../synerra-link'
import { ThemeToggle } from '../theme-toggle'

// Layout of the pages reachable without signing in (same look as the login page).
defineProps<{ title: string; description?: string }>()
</script>

<template>
  <div class="relative flex min-h-full flex-col bg-base-200/50">
    <div class="absolute right-4 top-4 flex items-center gap-1"><SynerraLink /><ThemeToggle /></div>
    <div class="flex flex-1 items-center justify-center px-4 py-10">
      <div class="w-full max-w-[420px]">
        <div class="mb-8 flex flex-col items-center gap-3 text-center">
          <img src="/seisra.svg" alt="" class="h-12 w-12 object-contain" />
          <div>
            <div class="text-xs font-semibold uppercase tracking-[0.18em] text-base-content/50">Seisra</div>
            <h1 class="mt-1 text-2xl font-bold tracking-tight text-base-content">{{ title }}</h1>
            <p v-if="description" class="mt-1 text-sm text-base-content/60">{{ description }}</p>
          </div>
        </div>
        <div class="app-card p-6 sm:p-8">
          <slot />
        </div>
        <p class="mt-6 text-center text-xs text-base-content/50">
          <RouterLink to="/" class="link">Kembali ke halaman masuk</RouterLink>
        </p>
      </div>
    </div>
  </div>
</template>
