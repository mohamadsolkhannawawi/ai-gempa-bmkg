<script setup lang="ts">
import useGetProfile from '@src/hooks/use-get-profile'
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { configMenuFor } from '../constants'

const route = useRoute()
const { data: profile } = useGetProfile()
const menus = computed(() => configMenuFor(profile.value?.role))
</script>

<template>
  <nav class="flex flex-col gap-1 p-3" aria-label="Konfigurasi">
    <div class="app-section-title px-3 pb-2 pt-3">Konfigurasi</div>
    <RouterLink
      v-for="menu in menus"
      :key="menu.label"
      :to="menu.url"
      class="flex items-start gap-3 rounded-lg px-3 py-2.5 transition-colors"
      :class="
        route.name === menu.routeName
          ? 'bg-primary/10 text-primary'
          : 'text-base-content/70 hover:bg-base-200 hover:text-base-content'
      ">
      <v-icon :name="menu.icon" scale="0.95" class="mt-0.5 shrink-0" />
      <span class="min-w-0">
        <span class="block text-sm font-semibold">{{ menu.label }}</span>
        <span class="block truncate text-xs opacity-70">{{ menu.description }}</span>
      </span>
    </RouterLink>
    <div class="mt-2 border-t border-base-300 pt-2">
      <RouterLink
        to="/terms"
        class="flex items-center gap-3 rounded-lg px-3 py-2 text-sm text-base-content/70 transition-colors hover:bg-base-200 hover:text-base-content">
        <v-icon name="ri-file-list-3-line" scale="0.95" class="shrink-0" />
        <span>Ketentuan Layanan</span>
      </RouterLink>
    </div>
  </nav>
</template>
