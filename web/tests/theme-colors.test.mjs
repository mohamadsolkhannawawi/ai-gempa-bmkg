import assert from 'node:assert/strict'
import { test } from 'node:test'
import { channelColorToken, channelComponent, phaseColorToken } from '../src/utils/theme-colors.ts'

test('a channel keeps one colour per component on every page', () => {
  assert.equal(channelComponent('HHZ'), 'Z')
  assert.equal(channelComponent('IA.KIM08..BHN'), 'N')
  assert.equal(channelComponent('HH1'), 'N')
  assert.equal(channelComponent('HH2'), 'E')
  assert.equal(channelComponent('HHE'), 'E')
  assert.equal(channelComponent('LDO'), undefined)
  assert.equal(channelColorToken('GE.SANI..BHZ'), '--wave-z')
  assert.equal(channelColorToken('HHE'), '--wave-e')
  assert.equal(channelColorToken('LDO'), '--wave-stroke')
})

test('phase markers: P red, S blue, origin time neutral', () => {
  assert.equal(phaseColorToken('P'), '--pick-p')
  assert.equal(phaseColorToken('S'), '--pick-s')
  assert.equal(phaseColorToken('OT'), '--pick-origin')
})
