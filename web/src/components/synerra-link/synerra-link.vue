<script setup lang="ts">
import usePlatformConfig from '@src/hooks/use-platform-config'
import { computed } from 'vue'

// Link to Synerra, the partner weather platform; shown only when the server sets SYNERRA_URL.
const { compact = false } = defineProps<{ compact?: boolean }>()

const { data } = usePlatformConfig()
const url = computed(() => (data.value?.synerra_url ? `${data.value.synerra_url}/` : null))
</script>

<template>
  <a
    v-if="url"
    :href="url"
    class="app-nav-link whitespace-nowrap"
    title="Buka Synerra, platform prakiraan cuaca"
    aria-label="Cuaca · Synerra">
    <v-icon name="ri-cloudy-line" scale="0.95" />
    <span :class="{ 'max-lg:hidden': compact }">Cuaca · Synerra</span>
  </a>
</template>
