import type { CatalogStation } from '@src/types/platform'

export type Signal = NonNullable<CatalogStation['status']>
export type MapStation = Pick<
  CatalogStation,
  '_id' | 'code' | 'name' | 'network' | 'channel' | 'location' | 'latitude' | 'longitude' | 'elevation'
>

export const STATION_COLORS: Record<Signal, string> = {
  online: '#087943',
  late: '#ac6000',
  offline: '#c93140',
  unknown: '#586678'
}

// A green cluster must mean that all its stations are online.
export const clusterSignal = (signals: Signal[]): Signal => {
  if (signals.includes('offline')) return 'offline'
  if (signals.includes('late')) return 'late'
  if (!signals.length || signals.includes('unknown')) return 'unknown'
  return 'online'
}

// Keep geometry independent of the sample timestamp. A failed poll clears health, not the roster.
export function stationRoster(previous: MapStation[], rows: CatalogStation[], unavailable: boolean): MapStation[] {
  if (unavailable) return previous
  const roster = new Map<string, MapStation>()
  for (const row of rows) {
    if (!row.enabled || !Number.isFinite(row.latitude) || !Number.isFinite(row.longitude)) continue
    const { _id, code, network, location, latitude, longitude, elevation, name, channel } = row
    roster.set(_id, { _id, code, network, location, latitude, longitude, elevation, name, channel: channel ?? [] })
  }
  const next = [...roster.values()].sort((a, b) => a._id.localeCompare(b._id))
  return JSON.stringify(previous) === JSON.stringify(next) ? previous : next
}

export const stationTraceRoute = (station: MapStation) => ({
  path: '/trace-view',
  query: { stasiun: `${station.network}.${station.code}` }
})
