<script setup lang="ts">
import usePlatformConfig from '@src/hooks/use-platform-config'
import useWeatherNear from '@src/hooks/use-weather-near'
import { WeatherForecastHour } from '@src/types/platform'
import { formatDateTimeUTC, formatTimeUTC } from '@src/utils/string'
import { computed } from 'vue'

// Weather around the event from Synerra, the partner weather platform (DESIGN §4.9, §6.8).
const { latitude, longitude } = defineProps<{ latitude?: number | null; longitude?: number | null }>()

const { data: platform } = usePlatformConfig()
const configured = computed(() => !!platform.value?.synerra_url)
const {
  data: weather,
  isLoading,
  isError
} = useWeatherNear(
  () => latitude,
  () => longitude,
  configured
)

const one = (value: number | null | undefined, digits = 1) =>
  value === null || value === undefined || !Number.isFinite(value) ? null : value.toFixed(digits)

const station = computed(() => weather.value?.station ?? null)
const observation = computed(() => {
  const obs = station.value?.observation
  if (!obs) return []
  return [
    { label: 'Suhu', value: one(obs.temperature), unit: '°C' },
    { label: 'Kelembapan', value: one(obs.humidity, 0), unit: '%' },
    { label: 'Hujan 1 jam terakhir', value: one(obs.rainfall_last_hour), unit: 'mm' },
    { label: 'Kecepatan angin', value: one(obs.wind_speed), unit: 'm/s' },
    { label: 'Waktu observasi', value: obs.time ? formatDateTimeUTC(obs.time) : null, unit: '' }
  ].filter((row) => row.value !== null)
})

const percent = (fraction: number | null | undefined) =>
  fraction === null || fraction === undefined ? null : one(fraction * 100, 0)

const hourLabel = (hour: WeatherForecastHour) => {
  const end = hour.interval_end ?? hour.interval_start
  if (end) return `${formatTimeUTC(end).slice(0, 5)} UTC`
  return hour.lead_hour !== undefined ? `+${hour.lead_hour} jam` : '-'
}
const forecast = computed(() =>
  (station.value?.forecast ?? []).slice(0, 6).map((hour) => ({
    label: hourLabel(hour),
    parts: [
      one(hour.rainfall) && `${one(hour.rainfall)} mm`,
      percent(hour.rain_probability) && `peluang ${percent(hour.rain_probability)}%`,
      one(hour.temperature) && `${one(hour.temperature)} °C`
    ].filter(Boolean)
  }))
)

const nowcast = computed(() => weather.value?.nowcast ?? null)
const nowcastItems = computed(() =>
  (nowcast.value?.items ?? []).filter((item) => Number.isFinite(item.rain_mm_h)).slice(0, 6)
)
const empty = computed(() => !!weather.value && !station.value && !nowcast.value)
const link = computed(
  () => weather.value?.url ?? (platform.value?.synerra_url ? `${platform.value.synerra_url}/` : null)
)
</script>

<template>
  <section v-if="configured" class="border-b border-base-300 px-4 py-3" aria-label="Cuaca di sekitar lokasi">
    <div class="mb-2 flex items-center justify-between gap-2">
      <span class="app-section-title">Cuaca di sekitar lokasi</span>
      <a v-if="link" :href="link" class="link link-primary inline-flex items-center gap-1 text-xs">
        Buka di Synerra <v-icon name="ri-external-link-line" scale="0.8" />
      </a>
    </div>

    <div v-if="isLoading" class="flex items-center text-sm text-base-content/60">
      <span class="loading loading-spinner loading-sm mr-2" /> Memuat cuaca…
    </div>
    <p v-else-if="isError" class="text-sm text-base-content/60">Data cuaca belum dapat diambil.</p>
    <p v-else-if="empty" class="text-sm text-base-content/60">Tidak ada data cuaca di sekitar lokasi ini.</p>

    <template v-else-if="weather">
      <div v-if="station" class="mb-2">
        <div class="flex items-center gap-1.5 text-sm font-medium text-base-content">
          <v-icon name="ri-map-pin-2-line" scale="0.85" class="text-base-content/60" />
          Stasiun {{ station.name }}
          <span class="font-normal text-base-content/60">· {{ one(station.distance_km, 0) }} km dari episenter</span>
        </div>
        <dl v-if="observation.length" class="app-dl mt-2">
          <template v-for="row in observation" :key="row.label">
            <dt>{{ row.label }}</dt>
            <dd>{{ row.value }}{{ row.unit ? ` ${row.unit}` : '' }}</dd>
          </template>
        </dl>
        <div v-if="forecast.length" class="mt-2">
          <div class="mb-1 text-xs font-medium text-base-content/60">Prakiraan per jam</div>
          <ul class="flex flex-wrap gap-1.5">
            <li v-for="hour in forecast" :key="hour.label" class="app-chip">
              <span class="font-medium">{{ hour.label }}</span>
              <span v-if="hour.parts.length" class="text-base-content/70">{{ hour.parts.join(' · ') }}</span>
            </li>
          </ul>
        </div>
      </div>

      <div v-if="nowcast && nowcastItems.length">
        <div class="mb-1 flex items-center gap-1.5 text-xs font-medium text-base-content/60">
          <v-icon name="ri-rainy-line" scale="0.85" /> Nowcast hujan di lokasi episenter
        </div>
        <ul class="flex flex-wrap gap-1.5">
          <li v-for="item in nowcastItems" :key="item.lead_minutes" class="app-chip">
            <span class="font-medium">+{{ item.lead_minutes }} mnt</span>
            <span class="text-base-content/70">{{ one(item.rain_mm_h) }} mm/jam</span>
          </li>
        </ul>
      </div>
    </template>
  </section>
</template>
