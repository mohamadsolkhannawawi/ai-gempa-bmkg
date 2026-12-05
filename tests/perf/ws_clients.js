// k6: PT-03, 100 dashboard clients hold the live event WebSocket (/wsevent) for 60 s.
import http from 'k6/http'
import ws from 'k6/ws'
import { check } from 'k6'

const BASE = __ENV.BASE_URL
export const options = {
  vus: 100, iterations: 100,
  thresholds: { checks: ['rate>0.99'], ws_connecting: ['p(95)<1000'] },
}

export function setup() {
  const res = http.post(`${BASE}/api/v1/user/login`, JSON.stringify({ username: __ENV.K6_USER, password: __ENV.K6_PASS }),
    { headers: { 'Content-Type': 'application/json' } })
  return { token: res.json('data.access_token') }
}

export default function (data) {
  const url = `${BASE.replace(/^http/, 'ws')}/wsevent?token=${encodeURIComponent(data.token)}`
  const res = ws.connect(url, null, (socket) => {
    socket.setTimeout(() => socket.close(), 60000)
  })
  check(res, { 'upgraded (101)': (r) => r && r.status === 101 })
}
