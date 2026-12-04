<script setup lang="ts">
import useGetProfile from '@src/hooks/use-get-profile'
import { ADMIN_ROLES, hasRole } from '@src/utils/platform'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

// Banners shown above every page (DESIGN §6.1): fallback after credits ran out, the 80% warning,
// and a forced password change after a reset.
const { data: profile } = useGetProfile()
const credits = computed(() => profile.value?.credits)
const isAdmin = computed(() => hasRole(profile.value?.role, ADMIN_ROLES))
</script>

<template>
  <div v-if="profile" class="space-y-0">
    <div
      v-if="profile.must_change_password"
      role="alert"
      class="alert rounded-none border-x-0 border-t-0 border-warning/30 bg-warning/10 py-2 text-sm text-base-content">
      <v-icon name="ri-lock-password-line" class="text-warning" />
      <span>Anda masuk dengan password sementara. Ganti password sebelum melanjutkan.</span>
      <RouterLink to="/config/account" class="btn btn-warning btn-xs">Ganti password</RouterLink>
    </div>
    <div
      v-if="credits?.exhausted"
      role="alert"
      class="alert rounded-none border-x-0 border-t-0 border-warning/30 bg-warning/10 py-2 text-sm text-base-content">
      <v-icon name="ri-error-warning-line" class="text-warning" />
      <span>Kredit habis — pipeline berjalan di tier Low untuk maksimal 5 stasiun, dan Workbench dihentikan.</span>
      <RouterLink v-if="isAdmin" to="/config/plan" class="btn btn-warning btn-xs">Top-up atau upgrade</RouterLink>
    </div>
    <div
      v-else-if="credits && credits.used_pct >= 80"
      role="status"
      class="alert rounded-none border-x-0 border-t-0 border-base-300 bg-base-100 py-2 text-sm text-base-content">
      <v-icon name="ri-error-warning-line" class="text-warning" />
      <span>{{ credits.used_pct }}% kredit bulan ini sudah terpakai.</span>
      <RouterLink to="/config/plan" class="link link-primary text-sm">Lihat pemakaian</RouterLink>
    </div>
    <div
      v-if="profile.simulate_live"
      role="status"
      class="alert rounded-none border-x-0 border-t-0 border-info/30 bg-info/10 py-2 text-sm text-base-content">
      <v-icon name="ri-flask-line" class="text-info" />
      <span>Mode demo: field tambahan tiap tier pada data live disimulasikan sampai model per tier tersedia (badge Simulasi).</span>
    </div>
  </div>
</template>
