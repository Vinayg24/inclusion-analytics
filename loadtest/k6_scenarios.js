/**
 * k6 Load & Performance Scenarios for Inclusion Analytics Platform.
 *
 * Enforces SLA performance thresholds:
 * - Summary latency p95 < 300ms (uncached) / < 50ms (cached)
 * - Drill-down latency p95 < 800ms
 * - Error rate < 1.0%
 */
import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  stages: [
    { duration: '30s', target: 50 },   // Warm-up to 50 concurrent users
    { duration: '1m', target: 100 },   // Ramp to 100 users
    { duration: '2m', target: 200 },   // Peak stress at 200 users
    { duration: '30s', target: 0 },    // Ramp down
  ],
  thresholds: {
    'http_req_duration{endpoint:summary}': ['p(95)<300', 'p(99)<500'],
    'http_req_duration{endpoint:drilldown}': ['p(95)<800', 'p(99)<1200'],
    'http_req_failed': ['rate<0.01'], // Global error rate < 1%
  },
};

const BASE_URL = __ENV.TARGET_URL || 'http://localhost:8000';

export default function () {
  const params = {
    headers: {
      'Content-Type': 'application/json',
      'X-Request-ID': `k6_${__VU}_${__ITER}`,
    },
  };

  // 1. Dashboard Summary Request
  const summaryRes = http.get(`${BASE_URL}/metrics/summary`, {
    ...params,
    tags: { endpoint: 'summary' },
  });
  check(summaryRes, {
    'summary status 200': (r) => r.status === 200,
  });

  // 2. Drill-down Heatmap Request
  const heatmapRes = http.get(`${BASE_URL}/metrics/heatmap?metric=attrition&dimension=gender`, {
    ...params,
    tags: { endpoint: 'drilldown' },
  });
  check(heatmapRes, {
    'heatmap status 200': (r) => r.status === 200,
  });

  // 3. ML Risk Summary Request
  const mlRes = http.get(`${BASE_URL}/ml/risk-summary`, {
    ...params,
    tags: { endpoint: 'ml' },
  });
  check(mlRes, {
    'ml risk summary status 200': (r) => r.status === 200,
  });

  sleep(0.5);
}

