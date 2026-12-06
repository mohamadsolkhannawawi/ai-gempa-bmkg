// k6: PT-03, 100 dashboard clients hold the live event WebSocket (/wsevent) for 60 s.
// The upgrade (101) happens before the token check, so a client only counts as connected when
// the server's first message is {"status": "connected"}; a bad token closes with 4401 instead.
import http from 'k6/http'
import ws from 'k6/ws'
import { check } from 'k6'
import { Counter, Rate } from 'k6/metrics'

const BASE = __ENV.BASE_URL
const connected = new Rate('ws_connected')
const closes = new Counter('ws_closes') // tagged with the close code

export const options = {
  vus: 100, iterations: 100,
  thresholds: {
    ws_connected: ['rate>0.99'],
    ws_connecting: ['p(95)<1000'],
    'ws_closes{code:4401}': ['count==0'],
  },
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'max'],
}

export function setup() {
  const res = http.post(`${BASE}/api/v1/user/login`, JSON.stringify({ username: __ENV.K6_USER, password: __ENV.K6_PASS }),
    { headers: { 'Content-Type': 'application/json' } })
  const token = res.status === 200 ? res.json('data.access_token') : null
  if (!token) throw new Error(`login failed: HTTP ${res.status}`)
  return { token }
}

export default function (data) {
  const url = `${BASE.replace(/^http/, 'ws')}/wsevent?token=${encodeURIComponent(data.token)}`
  let first = null
  ws.connect(url, null, (socket) => {
    socket.on('message', (m) => {
      if (first === null) first = m
    })
    socket.on('close', (code) => closes.add(1, { code: String(code) }))
    socket.setTimeout(() => socket.close(), 60000)
  })
  let ok = false
  try {
    ok = first !== null && JSON.parse(first).status === 'connected'
  } catch (e) {
    ok = false
  }
  connected.add(ok)
  check(null, { 'first message status connected': () => ok })
}
