import type { Arrival } from '@src/types/arrival'
import type { Magnitude } from '@src/types/magnitude'

type Mark = { phase: 'P' | 'S'; seconds: number; timestamp: string }
type StationRow = { id: string; label: string; marks: Mark[] }

/** Observed offsets from the origin. Retain negative values and repeated phases for review. */
export function arrivalTimeline(arrivals: Arrival[], origin: string | undefined, utc: (raw: string) => Date) {
  const start = origin ? utc(origin).getTime() : NaN
  if (!Number.isFinite(start)) return null

  const grouped = new Map<string, StationRow>()
  let min = 0
  let max = 0
  for (const arrival of arrivals) {
    const station = arrival.station_details
    const phase = arrival.phase_type?.toUpperCase()[0]
    if (!station?.code || !arrival.timestamp || (phase !== 'P' && phase !== 'S')) continue
    const seconds = (utc(arrival.timestamp).getTime() - start) / 1000
    if (!Number.isFinite(seconds)) continue
    const label = [station.network, station.code].filter(Boolean).join('.')
    const id = station._id || label
    const row = grouped.get(id) ?? { id, label, marks: [] as Mark[] }
    row.marks.push({ phase, seconds, timestamp: arrival.timestamp })
    grouped.set(id, row)
    min = Math.min(min, seconds)
    max = Math.max(max, seconds)
  }

  const rows = [...grouped.values()]
  for (const row of rows) row.marks.sort((a, b) => a.seconds - b.seconds)
  rows.sort((a, b) => a.marks[0].seconds - b.marks[0].seconds)
  const left = Math.floor(min)
  const right = Math.max(left + 1, Math.ceil(max))
  const position = (seconds: number) => ((seconds - left) / (right - left)) * 100
  return { rows, left, right, position }
}

export function magnitudeSummary(magnitudes: (Magnitude & { uncertainty?: number })[]) {
  const valid = magnitudes.filter((m) => Number.isFinite(m.value))
  const values = valid.map((m) => m.value)
  if (!values.length) return null
  const single = values.length === 1
  return {
    count: values.length,
    value: single ? values[0] : values.reduce((sum, value) => sum + value, 0) / values.length,
    range: single ? null : [Math.min(...values), Math.max(...values)],
    uncertainty: single && Number.isFinite(valid[0].uncertainty) ? valid[0].uncertainty : undefined
  }
}
