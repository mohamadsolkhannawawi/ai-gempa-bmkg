<script setup lang="ts">
import { accountUrl, isOidc, logout } from '@src/auth'
import useGetProfile from '@src/hooks/use-get-profile'
import { Role } from '@src/types/platform'
import { ROLE_LABEL } from '@src/utils/platform'
import { computed } from 'vue'

const { data: profile } = useGetProfile()
const roleLabel = computed(() => ROLE_LABEL[profile.value?.role as Role] ?? profile.value?.role)

const initial = computed(() => profile.value?.username?.[0]?.toUpperCase() ?? '?')
</script>

<template>
  <div class="dropdown dropdown-end z-[9999]">
    <button tabindex="0" class="btn btn-ghost btn-sm flex-nowrap gap-2 whitespace-nowrap px-1.5" aria-label="Menu akun">
      <span
        class="flex h-8 w-8 items-center justify-center rounded-full bg-primary text-sm font-semibold text-primary-content">
        {{ initial }}
      </span>
      <span class="hidden text-left leading-tight min-[1700px]:block">
        <span class="block text-sm font-semibold text-base-content">{{ profile?.username }}</span>
        <span class="block text-[11px] font-normal text-base-content/50">{{ roleLabel }}</span>
      </span>
    </button>
    <div tabindex="0" class="dropdown-content mt-2 w-60 rounded-xl border border-base-300 bg-base-100 p-2 shadow-lg">
      <div class="px-3 py-2">
        <div class="truncate text-sm font-semibold text-base-content">{{ profile?.username }}</div>
        <div class="text-xs text-base-content/60">
          <span>{{ roleLabel }}</span>
          <span v-if="profile?.region"> · {{ profile.region }}</span>
        </div>
      </div>
      <div class="my-1 border-t border-base-300" />
      <a
        v-if="isOidc()"
        :href="accountUrl()"
        class="flex w-full items-center rounded-lg px-3 py-2 text-left text-sm font-medium text-base-content hover:bg-base-200">
        Kelola akun
      </a>
      <button
        class="flex w-full items-center rounded-lg px-3 py-2 text-left text-sm font-medium text-error hover:bg-error/10"
        @click="logout">
        Keluar
      </button>
    </div>
  </div>
</template>
