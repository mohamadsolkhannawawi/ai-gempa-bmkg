import assert from 'node:assert/strict'
import { createServer as httpServer } from 'node:http'
import { test } from 'node:test'
import { createServer } from 'vite'
import { h } from 'vue'
import { renderToString } from 'vue/server-renderer'

test('Workbench aligns UTC picks with waveform samples regardless of browser timezone', async (t) => {
  const previous = process.env.TZ
  t.after(() => {
    if (previous === undefined) delete process.env.TZ
    else process.env.TZ = previous
  })
  // Attach Vite to an unbound HTTP server so tests do not listen on a port.
  const vite = await createServer({
    server: { middlewareMode: true, hmr: { server: httpServer() }, watch: null },
    optimizeDeps: { disabled: true }
  })
  t.after(() => vite.close())
  const { default: Waveform } = await vite.ssrLoadModule('/src/domain/workbench/run-waveform/run-waveform.vue')
  const trace = { station: 'AU.KIM05', components: { N: { start: '2026-12-15T15:48:00.000000Z', delta: 1, data: Array(120).fill(0) } } }
  const markers = [
    { time: '2026-12-15T15:48:53.050000', phase: 'P', run: 0 },
    { time: '2026-12-15T22:49:00+07:00', phase: 'S', run: 1 },
    { time: '2026-12-15T15:47:59Z', phase: 'P', run: 0 }
  ]
  for (const tz of ['Asia/Jakarta', 'UTC', 'America/New_York']) {
    process.env.TZ = tz
    const svg = await renderToString(h(Waveform, { trace, markers }))
    const lines = [...svg.matchAll(/<line [^>]*?x1="([^"]+)"[^>]*?stroke="var\(--pick-([ps])\)"/g)]
    assert.deepEqual(lines.map(([, x, phase]) => [Math.round(Number(x)), phase]), [[442, 'p'], [500, 's']], tz)
  }
})
