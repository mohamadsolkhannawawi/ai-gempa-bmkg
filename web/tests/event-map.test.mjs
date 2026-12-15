import { test } from 'node:test'
import assert from 'node:assert/strict'
import { eventLocation, mappedArrivals } from '../src/utils/event.ts'

test('the dashboard map can plot summary events with no expanded stations', () => {
  assert.deepEqual(mappedArrivals(undefined), [])
  assert.deepEqual(mappedArrivals(null), [])
  const valid = { station_details: { latitude: 0, longitude: 103 } }
  assert.deepEqual(mappedArrivals([{}, { station_details: { latitude: NaN } }, valid]), [valid])
  assert.equal(eventLocation({ latitude: -12.741, longitude: 128.388 }), '-12.741°, 128.388°')
})
