<script setup lang="ts">
import useEventSocket from '@src/hooks/use-event-socket'
import useGetProfile from '@src/hooks/use-get-profile'
import useRecentEvents, { originMs, RECENT_EVENT_DAYS } from '@src/hooks/use-recent-events'
import useStationHealth from '@src/hooks/use-station-health'
import { STAGE_LABEL, TIER_LABEL } from '@src/types/platform'
import { eventLocation } from '@src/utils/event'
import { fmtCredits, fmtDate } from '@src/utils/platform'
import { formatDateTimeUTC, formatMagnitude, getDisplayMagnitude } from '@src/utils/string'
import { useNow } from '@vueuse/core'
import { computed } from 'vue'
import { RouterLink } from 'vue-router'

import { ActivityChart } from '../activity-chart'
import { HOMEPAGE_MENUS } from '../constants'
import { LatestEventCard } from '../latest-event-card'
import { MenuBox } from '../menu-box'
import { RecentFeed } from '../recent-feed'

const { data: profile } = useGetProfile()
const { data: recentEvents, isLoading: isEventsLoading, isError: eventsError, refetch } = useRecentEvents()
const { stations, sampleAge, unavailable, isPending } = useStationHealth()
useEventSocket(() => void refetch())
const now = useNow({ interval: 10_000 })

const greeting = computed(() => {
  const hour = now.value.getHours()
  if (hour < 11) return 'Selamat pagi'
  if (hour < 15) return 'Selamat siang'
  if (hour < 19) return 'Selamat sore'
  return 'Selamat malam'
})

const events = computed(() => recentEvents.value ?? [])
const latest = computed(() => events.value[0] ?? null)
const last24h = computed(() => events.value.filter((e) => now.value.getTime() - originMs(e) <= 86_400_000))
const strongest = computed(() =>
  events.value.reduce<(typeof events.value)[number] | null>((best, e) => {
    const m = getDisplayMagnitude(e.magnitudes)?.value ?? -Infinity
    const b = best ? (getDisplayMagnitude(best.magnitudes)?.value ?? -Infinity) : -Infinity
    return m > b ? e : best
  }, null)
)
const shallowCount = computed(() => events.value.filter((e) => e.depth < 70).length)

const latestSample = computed(
  () =>
    stations.value
      .filter((s) => s.last_sample_at)
      .sort((a, b) => Date.parse(b.last_sample_at!) - Date.parse(a.last_sample_at!))[0]
)
const online = computed(() => stations.value.filter((s) => s.status === 'online').length)
const healthNote = computed(() => {
  if (unavailable.value) return 'Pembaruan stasiun terputus'
  if (isPending.value) return 'Memeriksa sinyal…'
  if (!stations.value.length) return 'Belum ada stasiun aktif'
  if (stations.value.every((s) => s.status === 'unknown')) return 'Status sinyal belum diketahui'
  if (!latestSample.value) return 'Belum ada sampel sinyal'
  return `Sampel terbaru · ${latestSample.value.network}.${latestSample.value.code} · ${sampleAge(latestSample.value)} lalu`
})

const tiles = computed(() => [
  {
    label: 'Kandidat 24 jam',
    value: String(last24h.value.length),
    hint: `${events.value.length} dalam ${RECENT_EVENT_DAYS} hari`,
    icon: 'la-dot-circle'
  },
  {
    label: `Terbesar ${RECENT_EVENT_DAYS} hari`,
    value:
      strongest.value && getDisplayMagnitude(strongest.value.magnitudes)
        ? `M ${formatMagnitude(getDisplayMagnitude(strongest.value.magnitudes)?.value)}`
        : '-',
    hint: strongest.value ? eventLocation(strongest.value) : 'Belum ada data',
    icon: 'ri-pulse-line'
  },
  {
    label: 'Kandidat dangkal',
    value: String(shallowCount.value),
    hint: '< 70 km, 7 hari',
    icon: 'ri-focus-3-line'
  },
  {
    label: 'Stasiun online',
    value: stations.value.some((s) => s.status !== 'unknown') ? `${online.value}/${stations.value.length}` : '—',
    hint: 'Usia sampel ≤ 60 detik',
    icon: 'ri-base-station-line'
  }
])
</script>

<template>
  <div class="app-page flex flex-col gap-6">
    <header class="flex flex-col gap-2 md:flex-row md:items-end md:justify-between">
      <div>
        <h1 class="text-2xl font-bold tracking-tight text-base-content md:text-[28px]">
          {{ greeting }}<template v-if="profile?.org?.name">, {{ profile.org.name }}</template>
        </h1>
        <p class="mt-1 text-sm text-base-content/60">
          Deteksi otomatis dan jaringan stasiun · Hasil perlu verifikasi
        </p>
      </div>
      <RouterLink
        to="/trace-view"
        class="group flex items-center gap-3 self-start text-xs md:self-end"
        aria-label="Buka Trace untuk memantau sinyal">
        <span class="flex flex-col gap-1 md:items-end">
          <span class="inline-flex items-center gap-2 font-medium tabular-nums">
            <span
              class="h-2 w-2 rounded-full"
              :class="online ? 'bg-success' : isPending ? 'bg-base-300' : 'bg-warning'" />
            {{ healthNote }}
          </span>
          <span class="text-base-content/60 tabular-nums">{{
            latestSample ? formatDateTimeUTC(latestSample.last_sample_at) : 'Periksa sinyal di Trace'
          }}</span>
        </span>
        <span class="btn btn-outline btn-sm border-base-300 gap-1.5"
          ><v-icon name="gi-sound-waves" scale="0.9" /> Trace</span
        >
      </RouterLink>
    </header>
    <p v-if="eventsError" class="text-sm text-error" role="alert">
      Katalog gempa gagal diperbarui. Data terakhir mungkin sudah berubah.
    </p>

    <!-- Key figures -->
    <section class="grid grid-cols-2 gap-3 lg:grid-cols-4" aria-label="Ringkasan">
      <div v-for="tile in tiles" :key="tile.label" class="app-card flex flex-col gap-1 p-4">
        <div class="flex items-center justify-between gap-2 text-xs font-medium text-base-content/60">
          <span>{{ tile.label }}</span>
          <v-icon :name="tile.icon" scale="0.85" class="text-base-content/35" />
        </div>
        <div class="text-2xl font-bold tabular-nums tracking-tight text-base-content">{{ tile.value }}</div>
        <div class="truncate text-xs text-base-content/55" :title="tile.hint">{{ tile.hint }}</div>
      </div>
    </section>

    <!-- Plan, credits and the active pipeline (PRD FR-P1) -->
    <RouterLink
      v-if="profile?.plan && profile.credits"
      to="/config/plan"
      class="app-card flex flex-wrap items-center gap-x-6 gap-y-2 p-4 transition-colors hover:bg-base-200/40">
      <div>
        <div class="text-xs font-medium text-base-content/60">Plan</div>
        <div class="font-semibold">{{ profile.plan.name }}</div>
      </div>
      <div>
        <div class="text-xs font-medium text-base-content/60">Sisa kredit</div>
        <div class="font-mono font-semibold tabular-nums" :class="{ 'text-error': profile.credits.exhausted }">
          {{ fmtCredits(profile.credits.left) }} / {{ fmtCredits(profile.credits.available) }}
        </div>
      </div>
      <div>
        <div class="text-xs font-medium text-base-content/60">Perkiraan habis</div>
        <div class="font-mono tabular-nums">
          {{ profile.credits.lasts_period ? 'Cukup sampai akhir periode' : fmtDate(profile.credits.exhaust_date_estimate) }}
        </div>
      </div>
      <div v-if="profile.pipeline" class="min-w-0">
        <div class="text-xs font-medium text-base-content/60">
          Pipeline {{ profile.pipeline.mode === 'default' ? 'default' : 'custom' }}
        </div>
        <span class="flex flex-wrap gap-1">
          <span v-for="(tier, stage) in profile.pipeline.tiers" :key="stage" class="app-chip text-[11px]">
            {{ STAGE_LABEL[stage] }} · {{ TIER_LABEL[tier!] }}
          </span>
        </span>
      </div>
    </RouterLink>

    <!-- Latest event + activity | recent feed -->
    <div class="grid gap-4 lg:grid-cols-3">
      <div class="flex min-w-0 flex-col gap-4 lg:col-span-2">
        <LatestEventCard v-if="latest" :key="latest._id" :event="latest" :now="now" />
        <div v-else class="app-card px-5 py-10 text-center text-sm text-base-content/60">
          {{
            isEventsLoading
              ? 'Memuat gempa terbaru…'
              : eventsError
                ? 'Data gempa tidak tersedia.'
                : 'Belum ada gempa yang tercatat dalam tujuh hari terakhir.'
          }}
        </div>
        <ActivityChart :events="events" :days="RECENT_EVENT_DAYS" :now="now" />
      </div>
      <RecentFeed class="lg:max-h-[640px]" :events="events.slice(0, 12)" :now="now" :loading="isEventsLoading" />
    </div>

    <!-- Modules -->
    <section class="flex flex-col gap-3" aria-label="Modul">
      <h2 class="app-section-title">Modul</h2>
      <div class="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5">
        <MenuBox v-for="menu in HOMEPAGE_MENUS" :key="menu.url" :menu="menu" />
      </div>
    </section>
  </div>
</template>
