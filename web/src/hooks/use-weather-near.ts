import { getWeatherNear } from '@src/api-service/platform'
import { useQuery } from '@tanstack/vue-query'
import { computed, MaybeRefOrGetter, toValue } from 'vue'

/** Synerra weather around a point (DESIGN §4.9); only runs when the integration is configured. */
const useWeatherNear = (
  lat: MaybeRefOrGetter<number | null | undefined>,
  lon: MaybeRefOrGetter<number | null | undefined>,
  enabled: MaybeRefOrGetter<boolean>
) =>
  useQuery({
    queryKey: ['weather-near', computed(() => toValue(lat)), computed(() => toValue(lon))],
    queryFn: () => getWeatherNear(toValue(lat) as number, toValue(lon) as number),
    enabled: computed(
      () => toValue(enabled) && Number.isFinite(toValue(lat) ?? NaN) && Number.isFinite(toValue(lon) ?? NaN)
    ),
    staleTime: 5 * 60_000,
    retry: false
  })

export default useWeatherNear
