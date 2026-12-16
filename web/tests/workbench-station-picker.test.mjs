import assert from 'node:assert/strict'
import { createServer as httpServer } from 'node:http'
import { after, before, beforeEach, test } from 'node:test'
import { setTimeout as sleep } from 'node:timers/promises'
import { createServer } from 'vite'
import { createRenderer, createSSRApp, ssrContextKey, nextTick } from 'vue'
import { renderToString } from 'vue/server-renderer'

const station = (_id, network, code, name, longitude, extra = {}) => ({
  _id, network, code, name, longitude, latitude: 0, channel: ['BHZ'], server_fdsn: 'GEOFON', enabled: true, status: 'online', ...extra
})
const STATIONS = [
  station('a', 'GE', 'AAA', 'Alfa', 100),
  station('far', 'GE', 'FAR', 'Jauh', 120),
  station('off', 'IA', 'OFF', 'Mati', 101, { status: 'offline' }),
  station('bare', 'IA', 'BARE', 'Polos', 102, { server_fdsn: null, channel: ['SHZ'] }),
  station('near', 'IA', 'NEAR', 'Dekat', 103),
  station('dis', 'IA', 'DIS', 'Nonaktif', 100.5, { enabled: false, status: 'unknown' })
]

let vite, Page, requests
const apps = []
const stubs = {
  '@src/api-service/platform': `
    const api = globalThis.__workbenchApi
    export const getOrgStations = () => api.stations()
    export const getPipelineCatalog = async () => null
    export const getRuns = async () => []
    export const estimateRuns = (...args) => api.estimate(...args)
    export const createRuns = async () => []
    export const uploadRunFile = async () => null`,
  '@src/hooks/use-get-profile': `import { ref } from 'vue'; export default () => ({ data: ref(null) })`,
  'vue-router': `export const useRouter = () => ({ push() {} })`
}

before(async () => {
  globalThis.__workbenchApi = {
    stations: async () => STATIONS,
    estimate: (source) => new Promise((resolve, reject) => requests.push({ source, resolve, reject }))
  }
  vite = await createServer({
    server: { middlewareMode: true, hmr: { server: httpServer() }, watch: null },
    optimizeDeps: { disabled: true },
    plugins: [
      {
        name: 'workbench-stubs',
        enforce: 'pre',
        transform(code, id) {
          if (id.endsWith('/workbench-page.vue')) {
            for (const key in stubs) code = code.replaceAll("'" + key + "'", "'test:" + key + "'")
            return code
          }
        },
        resolveId: (id) => (id.startsWith('test:') ? `\0stub:${id.slice(5)}` : undefined),
        load: (id) => (id.startsWith('\0stub:') ? stubs[id.slice(6)] : undefined)
      }
    ]
  })
  Page = (await vite.ssrLoadModule('/src/domain/workbench/workbench-page/workbench-page.vue')).default
})
after(async () => {
  apps.forEach((app) => app.unmount())
  await vite.close()
})
beforeEach(() => (requests = []))

// Runs the page's real setup and lifecycle without a DOM
async function mount() {
  const noop = () => {}
  const node = () => ({})
  const { createApp } = createRenderer({
    insert: noop, remove: noop, patchProp: noop, setText: noop, setElementText: noop,
    createElement: node, createText: node, createComment: node, parentNode: () => null, nextSibling: () => null
  })
  const app = createApp({ ...Page, render: () => null })
  app.provide(ssrContextKey, { modules: new Set() })
  apps.push(app)
  app.mount({})
  const state = app._instance.setupState
  await sleep(0)
  state.source = 'snapshot'
  return state
}
const estimate = (credits) => ({ runs: [{ valid: true, errors: [], credits }], credits_left: 10 })

test('search matches code, name, network and channel', async () => {
  const s = await mount()
  const found = (text) => {
    s.search = text
    return s.filteredStations.map((x) => x._id)
  }
  assert.deepEqual(found('near'), ['near'])
  assert.deepEqual(found('alfa'), ['a'])
  assert.deepEqual(found('ge.'), ['a', 'far'])
  assert.deepEqual(found('ia shz'), ['bare'])
  assert.equal(found(' ').length, STATIONS.length)
})

test('nearest group is ordered by distance from the first station and skips unusable ones', async () => {
  const s = await mount()
  assert.equal(s.nearest.length, 0)
  s.toggleStation('a')
  s.radiusKm = 300
  assert.deepEqual(s.nearest.map((x) => x._id), ['bare'])
  s.radiusKm = 0
  assert.ok(Math.abs(s.distances.get('near') - 333.6) < 0.1)
  assert.deepEqual(s.nearest.map((x) => x._id), ['bare', 'near', 'far'])
  s.source = 'fdsn'
  assert.deepEqual(s.nearest.map((x) => x._id), ['off', 'bare', 'near', 'far'])
  s.server = 'station'
  s.nearestCount = 2
  s.addNearest()
  assert.deepEqual([...s.selectedStations], ['a', 'off', 'near'])
})

test('a station without its own server blocks a per-station FDSN run', async () => {
  const s = await mount()
  Object.assign(s, { source: 'fdsn', start: '2026-12-01T00:00', end: '2026-12-01T01:00', selectedStations: ['a', 'bare'] })
  assert.ok(s.runSource)
  s.server = 'station'
  assert.equal(s.runSource, null)
  await s.removeStations(['bare'])
  assert.deepEqual([...s.runSource.inputs.stations], ['a'])
})

test('a change drops the estimate at once and a late answer or error is ignored', async () => {
  const s = await mount()
  s.specA = {}
  s.toggleStation('a')
  await sleep(450)
  requests[0].resolve(estimate(1))
  await nextTick()
  await nextTick()
  assert.equal(s.canRun, true)

  s.toggleStation('near')
  assert.equal(s.estimates.length, 0)
  assert.equal(s.canRun, false)
  await sleep(450)
  s.toggleStation('far')
  requests[1].resolve(estimate(2)) // answer for the previous selection
  await sleep(0)
  assert.equal(s.estimates.length, 0)
  assert.equal(s.estimating, true)
  await sleep(450)
  s.toggleStation('far')
  requests[2].reject(new Error('late'))
  await sleep(450)
  assert.equal(s.estimateError, '')
  requests[3].resolve(estimate(4))
  await sleep(0)
  assert.equal(s.estimates[0].credits, 4)
  assert.equal(s.canRun, true)

  await s.removeStations(['a', 'near'])
  assert.equal(s.estimating, false)
  assert.equal(s.canRun, false)
})

test('picker renders labelled checkboxes, status, server availability and removable chips', async () => {
  const app = createSSRApp({
    ...Page,
    setup(props, ctx) {
      const s = Page.setup(props, ctx)
      s.stations.value = STATIONS
      s.stationsState.value = 'ready'
      s.source.value = 'fdsn'
      s.server.value = 'station'
      s.selectedStations.value = ['a']
      return s
    }
  })
  app.component('VIcon', { render: () => null })
  const html = await renderToString(app)
  assert.doesNotMatch(html, /<select[^>]*multiple/)
  assert.equal(html.match(/<label[^>]*><input type="checkbox"[^>]*checkbox-sm mt-0\.5/g).length, STATIONS.length)
  assert.match(html, /aria-label="Hapus GE\.AAA dari pilihan"/)
  for (const text of ['Online', 'Mati', 'Nonaktif', 'Tanpa server FDSN', 'Server FDSN terdaftar', '334 km']) assert.ok(html.includes(text), text)
})
