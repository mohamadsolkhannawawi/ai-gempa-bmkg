// node --experimental-strip-types --test tests/live-socket.test.mjs (Node 22+)
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { startLiveSocket } from '../src/utils/live-socket.ts'

function fixture(t) {
  const sockets = []
  const messages = []
  const states = []
  const timers = new Map()
  let seq = 0
  const originals = { window: globalThis.window, socket: globalThis.WebSocket }
  globalThis.window = {
    setTimeout(fn, delay) {
      timers.set(++seq, { fn, delay })
      return seq
    },
    clearTimeout(id) {
      timers.delete(id)
    }
  }
  globalThis.WebSocket = class {
    constructor(url) {
      this.url = url
      sockets.push(this)
    }
    close() {
      this.closed = true
      this.onclose?.({ code: 1000 })
    }
  }
  const stop = startLiveSocket(
    async () => 'ws://test/' + sockets.length,
    (data) => messages.push(data),
    (connecting) => states.push(connecting)
  )
  t.after(() => {
    stop()
    if (originals.window === undefined) delete globalThis.window
    else globalThis.window = originals.window
    globalThis.WebSocket = originals.socket
  })
  const tick = async (delay) => {
    assert.equal(timers.size, 1)
    const [key, timer] = timers.entries().next().value
    timers.delete(key)
    assert.equal(timer.delay, delay)
    await timer.fn()
  }
  return { sockets, stop, messages, states, timers, tick }
}

test('reconnect after a successful open, use a fresh URL, and discard callbacks from the previous socket', async (t) => {
  const { sockets, messages, states, tick, stop, timers } = fixture(t)
  await Promise.resolve()
  sockets[0].onopen?.()
  assert.deepEqual(states, [])
  sockets[0].onmessage({ data: 'one' })
  sockets[0].onclose({ code: 1006 })
  assert.equal(sockets[0].onmessage, null)
  await tick(1000)
  assert.equal(sockets[1].url, 'ws://test/1')
  sockets[1].onopen?.()
  sockets[1].onmessage({ data: 'two' })
  assert.deepEqual(messages, ['one', 'two'])
  assert.deepEqual(states, [false, true, false])
  stop()
  assert.equal(sockets[1].closed, true)
  assert.equal(timers.size, 0)
})

test('a timeout and a transport error back off, an auth rejection stops retries', async (t) => {
  const { sockets, tick, timers } = fixture(t)
  await Promise.resolve()
  await tick(20_000)
  assert.equal(sockets[0].closed, true)
  await tick(1000)
  sockets[1].onerror()
  await tick(2000)
  sockets[2].onopen?.()
  sockets[2].onclose({ code: 4401 })
  assert.equal(timers.size, 0)
})

test('unmount while resolving a URL prevents the connection', async (t) => {
  const { sockets, stop, timers } = fixture(t)
  stop()
  await Promise.resolve()
  assert.equal(sockets.length, 0)
  assert.equal(timers.size, 0)
})
