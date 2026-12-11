<script setup lang="ts">
// Classification line under an on-screen report (Security Requirement 6.b): who may read it,
// the period it covers and when it was produced, like the printed invoice.
defineProps<{ audience: string; period: string; producedAt: string }>()
</script>

<template>
  <p class="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-base-content/60">
    <v-icon name="ri-lock-line" scale="0.75" aria-hidden="true" />
    <span class="font-semibold text-base-content/80">Rahasia — hanya untuk {{ audience }}</span>
    <span>· Periode: {{ period }}</span>
    <span>· Ditampilkan: {{ producedAt }}</span>
  </p>
</template>
