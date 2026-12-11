<script setup lang="ts">
import { menusFor } from '@src/constants/navbar'
import useGetProfile from '@src/hooks/use-get-profile'
import { isNavActive } from '@src/utils/nav'
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

import { SynerraLink } from '../synerra-link'
import { ThemeToggle } from '../theme-toggle'
import { AdminMenu } from './admin-menu'
import { CreditPill } from './credit-pill'
import { LatestEventChip } from './latest-event-chip'

const route = useRoute()
const { data: profile } = useGetProfile()

const filteredMenus = computed(() => menusFor(profile.value?.role).filter((menu) => menu.path !== '/'))
</script>

<template>
  <header
    class="z-[1000] border-b border-base-300 bg-base-100/95 backdrop-blur supports-[backdrop-filter]:bg-base-100/80">
    <div class="flex h-14 items-center gap-4 px-4 md:px-6">
      <RouterLink to="/" class="flex shrink-0 items-center gap-2.5" aria-label="Seisra beranda">
        <img src="/seisra.svg" alt="" class="h-7 w-7 object-contain" />
        <div class="leading-tight">
          <div class="text-[15px] font-bold tracking-tight text-base-content">Seisra</div>
          <div class="hidden text-[10px] font-medium uppercase tracking-[0.14em] text-base-content/50 sm:block">
            Seismic Monitoring
          </div>
        </div>
      </RouterLink>

      <!-- Labels only from 1360px: below that the menu shows icons (with a tooltip) so the bar never overflows. -->
      <nav
        class="ml-2 hidden min-w-0 items-center gap-1 overflow-x-auto md:flex min-[1360px]:ml-4"
        aria-label="Navigasi utama">
        <RouterLink
          v-for="menu in filteredMenus"
          :key="menu.path"
          :to="menu.path"
          class="app-nav-link shrink-0 whitespace-nowrap max-[1359px]:px-2.5"
          :class="{ 'app-nav-link-active': isNavActive(menu.path, route.path) }"
          :aria-current="isNavActive(menu.path, route.path) ? 'page' : undefined"
          :aria-label="menu.label"
          :title="menu.label">
          <v-icon :name="menu.icon" scale="0.95" />
          <span class="max-[1359px]:hidden">{{ menu.label }}</span>
        </RouterLink>
        <SynerraLink compact />
      </nav>

      <div class="ml-auto flex shrink-0 items-center gap-1">
        <LatestEventChip class="mr-2 max-[1699px]:hidden" />
        <CreditPill class="mr-1 max-lg:hidden" />
        <ThemeToggle />
        <AdminMenu />
      </div>
    </div>
  </header>
</template>
