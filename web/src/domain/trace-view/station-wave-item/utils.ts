import type { StationWaveForm } from '@src/types/waveform'

export const SAMPLE_FRESH_MS = 60_000
export const SAMPLE_OFFLINE_MS = 300_000

// Keep the 30-minute history even when a shorter range is selected. Redis may publish
// a packet while the initial snapshot is being read, or send one out of order.
export function mergePackets(history: StationWaveForm[], incoming: StationWaveForm[], now: number) {
  const packets = new Map<number, StationWaveForm>()
  for (const packet of [...history, ...incoming]) {
    const start = Date.parse(packet.starttime)
    const end = Date.parse(packet.endtime)
    if (!Number.isFinite(start) || !(end >= start && end >= now - 30 * 60_000 && end <= now + 5000)) continue
    if (!(packet.delta > 0) || !packet.waveform.length) continue
    const saved = packets.get(start)
    if (!saved || Date.parse(saved.endtime) <= end) packets.set(start, packet)
  }
  return Array.from(packets.entries())
    .sort(([a], [b]) => a - b)
    .map(([, packet]) => packet)
}
