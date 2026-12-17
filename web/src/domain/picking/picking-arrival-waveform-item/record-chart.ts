import type { RecordStreamResponse } from '@src/api-service/record-stream'
import { newISODate } from '@src/utils/string'
import { themeColor } from '@src/utils/theme-colors'
import type { ScaleTime } from 'd3'

/** A response can start later than the requested range. Never stretch the trace to fill
 * the request or draw a line through a masked gap in a merged miniSEED stream. */
export function drawRecord(
  ctx: CanvasRenderingContext2D,
  record: RecordStreamResponse,
  scale: ScaleTime<number, number, never>,
  top: number,
  height: number,
  color = themeColor('--wave-stroke', 'teal')
) {
  const [start, end] = scale.domain().map(Number)
  const [left, right] = scale.range()
  const firstSample = newISODate(record.time_start).getTime()
  const dt = record.delta * 1000
  const first = Math.max(0, Math.ceil((start - firstSample) / dt))
  const last = Math.min(record.waveform.length - 1, Math.floor((end - firstSample) / dt))
  let min = Infinity
  let max = -Infinity
  for (let i = first; i <= last; i++) {
    const value = record.waveform[i]
    if (value === null || !Number.isFinite(value)) continue
    min = Math.min(min, value)
    max = Math.max(max, value)
  }
  if (max < min) return false
  const gain = (height - 12) / (max - min || 1)
  const middle = (min + max) / 2
  const pxPerMs = (right - left) / (end - start)
  ctx.beginPath()
  let gap = true
  for (let i = first; i <= last; i++) {
    const value = record.waveform[i]
    if (value === null || !Number.isFinite(value)) {
      gap = true
      continue
    }
    const x = left + (firstSample + i * dt - start) * pxPerMs
    const y = top + height / 2 - (value - middle) * gain
    if (gap) ctx.moveTo(x, y)
    else ctx.lineTo(x, y)
    gap = false
  }
  ctx.strokeStyle = color
  ctx.lineWidth = 1
  ctx.stroke()
  return true
}
