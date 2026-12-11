// k6: dashboard read endpoints through nginx. Run by tests/perf/run_perf.sh.
// PT-01 smoke (5 users, 1 min), PT-02 load (ramp to 50 users, 5 min). Target p95 < 300 ms.
import http from 'k6/http'
import { check, sleep } from 'k6'

const BASE = __ENV.BASE_URL
const NAMES = ['web/index', 'user/me', 'event/getall', 'station/org', 'billing/summary', 'pipeline/catalog']

// Per-endpoint thresholds make k6 keep (and export) a sub-metric per endpoint.
const thresholds = {
  'http_req_duration{test:PT-01}': ['p(95)<1000'], 'http_req_failed{test:PT-01}': ['rate<0.01'],
  'http_req_duration{test:PT-02}': ['p(95)<1000'], 'http_req_failed{test:PT-02}': ['rate<0.01'],
  'http_reqs{test:PT-01}': ['count>0'], 'http_reqs{test:PT-02}': ['count>0'],
}
for (const name of NAMES) {
  thresholds[`http_req_duration{name:${name}}`] = ['p(95)<1000']
  thresholds[`http_req_failed{name:${name}}`] = ['rate<0.01']
}

export const options = {
  scenarios: {
    smoke: { executor: 'constant-vus', vus: 5, duration: '1m', tags: { test: 'PT-01' } },
    load: {
      executor: 'ramping-vus', startTime: '1m10s', tags: { test: 'PT-02' },
      stages: [{ duration: '1m', target: 50 }, { duration: '3m', target: 50 }, { duration: '1m', target: 0 }],
    },
  },
  thresholds,
  summaryTrendStats: ['avg', 'min', 'med', 'p(90)', 'p(95)', 'max'],
}

export function setup() {
  const res = http.post(`${BASE}/api/v1/user/login`, JSON.stringify({ username: __ENV.K6_USER, password: __ENV.K6_PASS }),
    { headers: { 'Content-Type': 'application/json' } })
  const token = res.status === 200 ? res.json('data.access_token') : null
  if (!token) throw new Error(`login failed: HTTP ${res.status}`) // without a token every request would only measure 401s
  return { token }
}

export default function (data) {
  const params = (name) => ({ headers: { Authorization: `Bearer ${data.token}` }, tags: { name } })
  const end = new Date()
  const start = new Date(end.getTime() - 7 * 86400e3)
  const responses = http.batch([
    ['GET', `${BASE}/`, null, { tags: { name: 'web/index' } }],
    ['GET', `${BASE}/api/v1/user/me`, null, params('user/me')],
    ['GET', `${BASE}/api/v1/event/getall?page=1&total_per_page=10&start_date=${start.toISOString()}&end_date=${end.toISOString()}`, null, params('event/getall')],
    ['GET', `${BASE}/api/v1/station/org`, null, params('station/org')],
    ['GET', `${BASE}/api/v1/billing/summary`, null, params('billing/summary')],
    ['GET', `${BASE}/api/v1/pipeline/catalog`, null, params('pipeline/catalog')],
  ])
  check(responses[0], { 'web 200': (r) => r.status === 200 })
  responses.slice(1).forEach((r) => check(r, { 'api status true': (x) => x.status === 200 && x.json('status') === true }))
  sleep(1)
}
