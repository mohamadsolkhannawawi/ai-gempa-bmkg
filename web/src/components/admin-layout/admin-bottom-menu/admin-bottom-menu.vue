<script setup lang="ts">
import { menusFor } from '@src/constants/navbar'
import useGetProfile from '@src/hooks/use-get-profile'
import { isNavActive } from '@src/utils/nav'
import { computed } from 'vue'
import { RouterLink, useRoute } from 'vue-router'

const route = useRoute()
const { data: profile } = useGetProfile()
const menus = computed(() => menusFor(profile.value?.role))
</script>

<template>
  <nav class="hidden border-t border-base-300 bg-base-100 max-md:block" aria-label="Navigasi utama">
    <div class="grid" :style="{ gridTemplateColumns: `repeat(${menus.length}, minmax(0, 1fr))` }">
      <RouterLink
        v-for="menu in menus"
        :key="menu.path"
        :to="menu.path"
        :aria-label="menu.label"
        class="flex flex-col items-center gap-0.5 py-2 text-[11px] font-medium transition-colors"
        :class="isNavActive(menu.path, route.path) ? 'text-primary' : 'text-base-content/60'">
        <v-icon :name="menu.icon" scale="1.05" />
        <!-- below 420 px seven labels do not fit: icons only -->
        <span class="max-[420px]:sr-only">{{ menu.label }}</span>
      </RouterLink>
    </div>
  </nav>
</template>
