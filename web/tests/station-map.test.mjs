import assert from 'node:assert/strict'
import test from 'node:test'

import { clusterSignal, STATION_COLORS, stationRoster, stationTraceRoute } from '../src/utils/station-map.ts'

const sensor = {
  _id: 'abc',
  network: 'GE',
  code: 'BKB',
  enabled: true,
  latitude: -1.2,
  longitude: 116.9,
  channel: ['BHZ']
}

test('map uses enabled organization IDs, ignoring unlinked or disabled uploads with the same code', () => {
  const rows = [
    sensor,
    sensor,
    { ...sensor, _id: 'disabled', enabled: false },
    { ...sensor, _id: 'upload', enabled: undefined }
  ]
  const roster = stationRoster([], rows, false)
  assert.deepEqual(
    roster.map((s) => s._id),
    ['abc']
  )
  assert.deepEqual(stationTraceRoute(roster[0]), { path: '/trace-view', query: { stasiun: 'GE.BKB' } })
})

test('new sample times, row order and failed polls preserve map geometry while a successful removal clears it', () => {
  const other = { ...sensor, _id: 'def', code: 'KAPI' }
  const roster = stationRoster([], [sensor, other], false)
  const poll = [
    { ...other, status: 'offline' },
    { ...sensor, sample_age_sec: 42, status: 'online' }
  ]
  assert.equal(stationRoster(roster, poll, false), roster)
  assert.equal(stationRoster(roster, [], true), roster)
  assert.deepEqual(stationRoster(roster, [], false), [])
  assert.notEqual(stationRoster(roster, [sensor, { ...other, longitude: 120 }], false), roster)
})

test('markers and clusters never show green if a member is late, missing or offline', () => {
  assert.equal(clusterSignal([]), 'unknown')
  assert.equal(clusterSignal(['online', 'online']), 'online')
  assert.equal(clusterSignal(['online', 'unknown']), 'unknown')
  assert.equal(clusterSignal(['unknown', 'late', 'online']), 'late')
  assert.equal(clusterSignal(['late', 'offline', 'online']), 'offline')
  assert.equal(new Set(Object.values(STATION_COLORS)).size, 4)
})
