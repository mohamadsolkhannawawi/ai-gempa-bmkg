<script setup lang="ts">
import useIdleLogout from '@src/hooks/use-idle-logout'

import { AdminNavbar } from '../admin-navbar'
import { OnboardingModal } from '../onboarding-modal'
import { AccountBanners } from './account-banners'
import { AdminBottomMenu } from './admin-bottom-menu'

useIdleLogout() // only inside the signed-in shell
</script>

<template>
  <!-- print: only the page content, at its full height (printable invoice) -->
  <div class="flex h-dvh w-full flex-col overflow-hidden bg-base-200/40 print:block print:h-auto print:overflow-visible print:bg-transparent">
    <AdminNavbar class="print:hidden" />
    <AccountBanners class="print:hidden" />
    <main class="h-full flex-1 overflow-y-auto print:h-auto print:overflow-visible">
      <slot />
    </main>
    <AdminBottomMenu class="print:hidden" />
    <OnboardingModal />
  </div>
</template>
