<script setup lang="ts">
import usePlatformConfig from '@src/hooks/use-platform-config'
import { computed } from 'vue'

// Link to Synerra, the partner weather platform; shown only when the server sets SYNERRA_URL.
// `compact` (in the signed-in menu row) follows the menu: icon with a tooltip below 1360px, label from there.
const { compact = false } = defineProps<{ compact?: boolean }>()

const { data } = usePlatformConfig()
const url = computed(() => (data.value?.synerra_url ? `${data.value.synerra_url}/` : null))
</script>

<template>
  <a
    v-if="url"
    :href="url"
    class="app-nav-link shrink-0 whitespace-nowrap"
    :class="{ 'max-[1359px]:px-2.5': compact }"
    title="Buka Synerra, platform prakiraan cuaca"
    aria-label="Cuaca · Synerra">
    <v-icon name="ri-cloudy-line" scale="0.95" />
    <span :class="{ 'max-[1359px]:hidden': compact }">Cuaca · Synerra</span>
  </a>
</template>
