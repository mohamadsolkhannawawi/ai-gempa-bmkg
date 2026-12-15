import assert from 'node:assert/strict'
import { test } from 'node:test'
import { arrivalTimeline, magnitudeSummary } from '../src/domain/origin-locator-view/measurements.ts'

const origin = '2026-12-14T23:59:59.500Z'
const utc = (timestamp) => new Date(timestamp)
const mark = (code, phase_type, timestamp) => ({ station_details: { code, network: 'GE' }, phase_type, timestamp })

test('arrival offsets use phase timestamps across midnight, grouped by station in observed order', () => {
  const timeline = arrivalTimeline(
    [
      mark('A', 'S', '2026-12-15T00:00:10Z'),
      mark('B', 'P', '2026-12-15T07:00:01+07:00'),
      mark('A', 'P', '2026-12-15T00:00:05.250Z'),
      mark('C', 'P', '2026-12-14T23:59:59.250Z'),
      mark('C', 'S', 'invalid')
    ],
    origin,
    utc
  )
  assert.deepEqual(
    timeline.rows.map((row) => row.label),
    ['GE.C', 'GE.B', 'GE.A']
  )
  assert.deepEqual(
    timeline.rows.map((row) => row.marks.map((m) => m.seconds)),
    [[-0.25], [1.5], [5.75, 10.5]]
  )
  assert.equal(timeline.position(timeline.left), 0)
  assert.equal(timeline.position(timeline.right), 100)
})

test('no inferred S, missing origin or broken time, and a real zero offset is plottable', () => {
  const picks = [mark('A', 'P', origin)]
  assert.equal(arrivalTimeline(picks, undefined, utc), null)
  assert.equal(arrivalTimeline(picks, 'bad', utc), null)
  assert.equal(arrivalTimeline([], origin, utc).rows.length, 0)
  const plot = arrivalTimeline(picks, origin, utc)
  assert.equal(plot.rows[0].marks.length, 1)
  assert.equal(plot.position(0), 0)
})

test('one Mw has no invented spread, and multiple values use their real range', () => {
  assert.equal(magnitudeSummary([{ value: null }]), null)
  assert.deepEqual(magnitudeSummary([{ type: 'Mw', value: 3.74 }]), {
    count: 1,
    value: 3.74,
    range: null,
    uncertainty: undefined
  })
  assert.equal(magnitudeSummary([{ value: 0, uncertainty: 0.02 }]).uncertainty, 0.02)
  assert.deepEqual(magnitudeSummary([{ value: 3 }, { value: 4 }]), {
    count: 2,
    value: 3.5,
    range: [3, 4],
    uncertainty: undefined
  })
})
