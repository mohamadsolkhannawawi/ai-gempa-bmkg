// node --experimental-strip-types --test tests/trace.test.mjs (Node 22+)
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { mergePackets } from '../src/domain/trace-view/station-wave-item/utils.ts'
import { createBandpassFilter } from '../src/utils/filter.ts'

test('history and pushed packets merge without duplication, including late and partial packets', () => {
  const now = Date.now()
  const iso = (t) => new Date(now + t * 1000).toISOString()
  const packet = (t, duration = 1) => ({
    starttime: iso(t),
    endtime: iso(t + duration),
    waveform: [0, 1, 2, 3, 4, 5],
    delta: 0.2
  })
  const first = packet(-10)
  const late = packet(-4)
  const recent = packet(-2)
  const partial = packet(-2, 0.4)
  const incoming = [recent, first, late, packet(10), packet(-2100)]
  const expected = [first, late, recent]
  // A second subscriber can receive the live delta before its own history.
  assert.deepEqual(mergePackets([recent], [first, late], now), expected)
  assert.deepEqual(mergePackets([first, partial], incoming, now), expected)
  assert.deepEqual(mergePackets(expected, [partial], now), expected)
  assert.deepEqual(mergePackets(expected, [], now + 1_802_000), [])
})

test('Trace filter remains bounded, rejects DC, attenuates out-of-band signals and preserves in-band motion', () => {
  const filter = () => createBandpassFilter(5, 0.7, 2)
  assert.throws(() => createBandpassFilter(5, 0.7, 2.5), RangeError)
  assert.deepEqual(filter()(Array(80).fill(1000)), Array(80).fill(0))
  const amplitude = (hz) => {
    const input = Array.from({ length: 9000 }, (_, i) => 1000 + 50 * Math.sin((2 * Math.PI * hz * i) / 5))
    const values = filter()(input)
    assert.ok(values.every(Number.isFinite))
    const steady = values.slice(100)
    return Math.sqrt((2 * steady.reduce((s, x) => s + x * x, 0)) / steady.length)
  }
  assert.ok(amplitude(0.1) < 2)
  assert.ok(amplitude(2.4) < 3)
  const passed = amplitude(1.2)
  assert.ok(passed > 45 && passed <= 50)
})

test('filter carries state across a packet boundary', () => {
  const input = Array.from({ length: 80 }, (_, i) => 1000 + 50 * Math.sin(i * 0.2))
  const run = createBandpassFilter(5, 0.7, 2)
  const separate = [...run(input.slice(0, 32)), ...run(input.slice(32))]
  assert.deepEqual(separate, createBandpassFilter(5, 0.7, 2)(input))
  assert.ok(Math.max(...separate.map(Math.abs)) < 50)
})
