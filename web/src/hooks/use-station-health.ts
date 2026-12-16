import { getOrgStations } from '@src/api-service/platform'
import { CatalogStation } from '@src/types/platform'
import { useQuery } from '@tanstack/vue-query'
import { useNow } from '@vueuse/core'
import { computed } from 'vue'

import useGetProfile from './use-get-profile'

/** Drop cached green badges when a connection stalls. Age advances from the server measurement,
 * so a local clock set to the wrong date does not make old data look live. */
export default function useStationHealth() {
  const { data: profile } = useGetProfile()
  const org = computed(() => profile.value?.org?.id ?? profile.value?.org_id ?? profile.value?._id)
  const { data, dataUpdatedAt, isPending, isError, isPaused } = useQuery({
    queryKey: ['station-health', org],
    enabled: computed(() => Boolean(org.value)),
    queryFn: getOrgStations,
    staleTime: 2500,
    refetchOnWindowFocus: true,
    refetchInterval: 5_000,
    refetchIntervalInBackground: true,
    retry: false
  })
  const now = useNow({ interval: 1000 })
  const elapsed = computed(() => Math.max(0, now.value.getTime() - dataUpdatedAt.value))
  const unavailable = computed(
    () => isError.value || isPaused.value || (!!dataUpdatedAt.value && elapsed.value > 15_000)
  )
  const stations = computed(() => (unavailable.value ? [] : (data.value ?? []).filter((s) => s.enabled)))
  const byId = computed(() => new Map(stations.value.map((s) => [s._id, s])))
  const sampleAge = (station?: CatalogStation) => {
    if (station?.sample_age_sec == null) return '—'
    const age = Math.floor(station.sample_age_sec + elapsed.value / 1000)
    if (age < 60) return `${age} dtk`
    if (age < 3600) return `${Math.floor(age / 60)} mnt`
    return `${Math.floor(age / 3600)} jam`
  }
  return { stations, byId, unavailable, isPending, sampleAge }
}
