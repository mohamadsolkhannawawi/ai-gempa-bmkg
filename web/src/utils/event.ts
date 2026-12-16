/** Live LocMag candidates can arrive before a geographic place name is available. */
export const eventLocation = (event: { region?: string; sub_region?: string; latitude: number; longitude: number }) => {
  const place = [event.sub_region, event.region].filter(Boolean).join(', ')
  if (place) return place
  if (!Number.isFinite(event.latitude) || !Number.isFinite(event.longitude)) return 'Lokasi belum tersedia'
  return `${event.latitude.toFixed(3)}°, ${event.longitude.toFixed(3)}°`
}

export const getMagnitudeWidth = (magnitude: number) => magnitude * 5

export const getDepthColor = (depth: number) => {
  if (depth < 50) return '#FF0000'
  if (depth < 100) return '#FF7A00'
  if (depth < 250) return '#FFE500'
  if (depth < 600) return '#24FF00'
  return '#0500FF'
}

/** The summary event list does not expand station coordinates like the detail endpoint. */
export function mappedArrivals<T extends { station_details?: { latitude: number; longitude: number } }>(
  arrivals?: T[] | null
): T[] {
  return (arrivals ?? []).filter(
    (arrival) =>
      Number.isFinite(arrival.station_details?.latitude) && Number.isFinite(arrival.station_details?.longitude)
  )
}
