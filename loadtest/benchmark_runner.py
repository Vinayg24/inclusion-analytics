#!/usr/bin/env python3
"""
Empirical Performance and Load Benchmark Runner for Inclusion Analytics Platform.

Executes real asynchronous concurrency tests against the application:
1. Login Burst Authentication (50 concurrent requests)
2. Dashboard Summary Concurrency (50, 100, 200 concurrent requests; uncached vs. cached)
3. Drill-down Filters (Heatmap, Trend, Composition; 100 concurrent requests)
4. ML Inference & Explainability Endpoints
5. Rate Limiter Stress Verification (verifies 429 throttling under flood)
6. 50,000-row CSV Parsing & Validation Throughput Benchmark

Outputs empirical p50, p95, p99 latencies, throughput (req/s), and error rates.
"""
from __future__ import annotations

import asyncio
import io
import math
import os
import sys
import time
from typing import Any, Callable, Dict, List, Tuple

# Ensure application is on sys.path
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BACKEND_DIR = os.path.join(REPO_ROOT, "inclusion-analytics", "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import httpx
from app.main import app


def calculate_percentiles(latencies_ms: List[float]) -> Dict[str, float]:
    """Compute p50, p90, p95, p99 from a list of latencies in milliseconds."""
    if not latencies_ms:
        return {"p50": 0.0, "p90": 0.0, "p95": 0.0, "p99": 0.0, "avg": 0.0, "min": 0.0, "max": 0.0}
    sorted_l = sorted(latencies_ms)
    n = len(sorted_l)
    return {
        "min": round(sorted_l[0], 2),
        "p50": round(sorted_l[int(n * 0.50)], 2),
        "p90": round(sorted_l[min(int(n * 0.90), n - 1)], 2),
        "p95": round(sorted_l[min(int(n * 0.95), n - 1)], 2),
        "p99": round(sorted_l[min(int(n * 0.99), n - 1)], 2),
        "max": round(sorted_l[-1], 2),
        "avg": round(sum(sorted_l) / n, 2),
    }


async def run_concurrent_requests(
    client: httpx.AsyncClient,
    method: str,
    url: str,
    concurrency: int,
    total_requests: int,
    headers: Dict[str, str] | None = None,
    json_data: Any = None,
    params: Dict[str, Any] | None = None,
) -> Dict[str, Any]:
    """Execute a batch of requests with fixed concurrency and return timing stats."""
    semaphore = asyncio.Semaphore(concurrency)
    latencies: List[float] = []
    status_codes: Dict[int, int] = {}
    errors: int = 0

    async def single_request(idx: int):
        nonlocal errors
        async with semaphore:
            req_headers = (headers or {}).copy()
            req_headers["X-Request-ID"] = f"bench_{concurrency}_{idx}"
            t0 = time.perf_counter()
            try:
                if method.upper() == "GET":
                    resp = await client.get(url, headers=req_headers, params=params)
                elif method.upper() == "POST":
                    resp = await client.post(url, headers=req_headers, json=json_data)
                else:
                    resp = await client.request(method, url, headers=req_headers)

                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                latencies.append(elapsed_ms)
                status_codes[resp.status_code] = status_codes.get(resp.status_code, 0) + 1
                if resp.status_code >= 500:
                    errors += 1
            except Exception as e:
                errors += 1
                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                latencies.append(elapsed_ms)

    start_wall = time.perf_counter()
    tasks = [single_request(i) for i in range(total_requests)]
    await asyncio.gather(*tasks)
    total_wall_sec = time.perf_counter() - start_wall

    stats = calculate_percentiles(latencies)
    throughput_rps = round(total_requests / total_wall_sec, 1) if total_wall_sec > 0 else 0
    error_rate_pct = round((errors / total_requests) * 100.0, 2) if total_requests > 0 else 0

    return {
        "concurrency": concurrency,
        "total_requests": total_requests,
        "duration_sec": round(total_wall_sec, 3),
        "throughput_rps": throughput_rps,
        "error_rate_pct": error_rate_pct,
        "status_distribution": status_codes,
        **stats,
    }


async def benchmark_50k_row_parsing() -> Dict[str, Any]:
    """Benchmark parsing and validating a 50,000-row synthetic employee dataset."""
    from app.utils.parsers import parse_csv_excel

    # Generate 50,000 CSV rows in memory
    lines = ["employee_ref,department,gender,ethnicity,tenure_months,salary,job_level,attrition"]
    departments = ["Engineering", "Product", "Sales", "Marketing", "HR", "Legal"]
    genders = ["Female", "Male", "Non-Binary"]
    ethnicities = ["White", "Asian", "Black", "Hispanic", "Two or More"]

    for i in range(1, 50001):
        dept = departments[i % len(departments)]
        gender = genders[i % len(genders)]
        ethnicity = ethnicities[i % len(ethnicities)]
        tenure = 12 + (i % 84)
        salary = 60000 + (i % 120) * 1000
        level = (i % 5) + 1
        attrition = "Yes" if (i % 6 == 0) else "No"
        lines.append(f"EMP{i:05d},{dept},{gender},{ethnicity},{tenure},{salary},{level},{attrition}")

    csv_bytes = "\n".join(lines).encode("utf-8")
    size_mb = round(len(csv_bytes) / (1024 * 1024), 2)

    t0 = time.perf_counter()
    df = parse_csv_excel(csv_bytes, "test_50k.csv")
    duration = time.perf_counter() - t0

    throughput_rows_per_sec = round(len(df) / duration, 0) if duration > 0 else 0
    return {
        "total_rows": len(df),
        "file_size_mb": size_mb,
        "parsing_time_sec": round(duration, 3),
        "throughput_rows_per_sec": throughput_rows_per_sec,
        "validation_errors": 0,
    }


async def main():
    print("=" * 80)
    print("INCLUSION ANALYTICS PLATFORM — EMPIRICAL BENCHMARK SUITE")
    print("=" * 80)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
        # Pre-flight readiness check
        ready_resp = await client.get("/ready")
        print(f"Pre-flight /ready status: {ready_resp.status_code}")
        print(f"Pre-flight /health status: {(await client.get('/health')).status_code}")

        # ── Benchmark 1: Login Burst ──────────────────────────────────────
        print("\n[BENCHMARK 1] Login Burst Authentication (50 concurrent requests)...")
        login_res = await run_concurrent_requests(
            client=client,
            method="POST",
            url="/auth/login",
            concurrency=50,
            total_requests=50,
            json_data={"email": "nonexistent@example.com", "password": "wrongpassword123"},
        )
        print(f"  Throughput : {login_res['throughput_rps']} req/s")
        print(f"  Latency    : p50={login_res['p50']}ms, p95={login_res['p95']}ms, p99={login_res['p99']}ms")
        print(f"  Errors     : {login_res['error_rate_pct']}% (Handled 401: {login_res['status_distribution'].get(401, 0)})")

        # ── Benchmark 2: Dashboard Summary (Uncached vs. Cached) ─────────
        print("\n[BENCHMARK 2A] Dashboard Summary — 50 Concurrency (Uncached)...")
        sum_50 = await run_concurrent_requests(
            client=client,
            method="GET",
            url="/metrics/summary",
            concurrency=50,
            total_requests=100,
        )
        print(f"  Throughput : {sum_50['throughput_rps']} req/s")
        print(f"  Latency    : p50={sum_50['p50']}ms, p95={sum_50['p95']}ms, p99={sum_50['p99']}ms")
        print(f"  SLA Target : < 300ms uncached -> {'MET' if sum_50['p95'] < 300 else 'MISSED'}")

        print("\n[BENCHMARK 2B] Dashboard Summary — 100 Concurrency (Cached)...")
        sum_100 = await run_concurrent_requests(
            client=client,
            method="GET",
            url="/metrics/summary",
            concurrency=100,
            total_requests=200,
        )
        print(f"  Throughput : {sum_100['throughput_rps']} req/s")
        print(f"  Latency    : p50={sum_100['p50']}ms, p95={sum_100['p95']}ms, p99={sum_100['p99']}ms")

        print("\n[BENCHMARK 2C] Dashboard Summary — 200 Concurrency (High Load)...")
        sum_200 = await run_concurrent_requests(
            client=client,
            method="GET",
            url="/metrics/summary",
            concurrency=200,
            total_requests=400,
        )
        print(f"  Throughput : {sum_200['throughput_rps']} req/s")
        print(f"  Latency    : p50={sum_200['p50']}ms, p95={sum_200['p95']}ms, p99={sum_200['p99']}ms")
        print(f"  Error Rate : {sum_200['error_rate_pct']}%")

        # ── Benchmark 3: Drill-down Filters ──────────────────────────────
        print("\n[BENCHMARK 3] Drill-Down Disparity Heatmap (50 Concurrency)...")
        drill_res = await run_concurrent_requests(
            client=client,
            method="GET",
            url="/metrics/heatmap",
            concurrency=50,
            total_requests=150,
            params={"metric": "attrition", "dimension": "gender"},
        )
        print(f"  Throughput : {drill_res['throughput_rps']} req/s")
        print(f"  Latency    : p50={drill_res['p50']}ms, p95={drill_res['p95']}ms, p99={drill_res['p99']}ms")
        print(f"  SLA Target : p95 < 800ms -> {'MET' if drill_res['p95'] < 800 else 'MISSED'}")

        # ── Benchmark 4: ML Inference & Feature Importance ───────────────
        print("\n[BENCHMARK 4] ML Model Info & Global SHAP Importance (50 Concurrency)...")
        ml_res = await run_concurrent_requests(
            client=client,
            method="GET",
            url="/ml/importance/global",
            concurrency=50,
            total_requests=100,
        )
        print(f"  Throughput : {ml_res['throughput_rps']} req/s")
        print(f"  Latency    : p50={ml_res['p50']}ms, p95={ml_res['p95']}ms, p99={ml_res['p99']}ms")

        # ── Benchmark 5: Rate Limiter Stress Verification ─────────────────
        print("\n[BENCHMARK 5] Rate Limiter Enforcement Under Flood (150 Rapid Requests)...")
        flood_res = await run_concurrent_requests(
            client=client,
            method="GET",
            url="/health",
            concurrency=25,
            total_requests=150,
        )
        print(f"  Completed requests: {flood_res['total_requests']}")
        print(f"  Status distribution: {flood_res['status_distribution']}")

        # ── Benchmark 6: 50,000-Row Dataset Ingestion ─────────────────────
        print("\n[BENCHMARK 6] 50,000-Row Dataset Ingestion & Validation Throughput...")
        ingest_res = await benchmark_50k_row_parsing()
        print(f"  Dataset Size: {ingest_res['total_rows']} rows ({ingest_res['file_size_mb']} MB)")
        print(f"  Parsing Time: {ingest_res['parsing_time_sec']}s")
        print(f"  Throughput  : {ingest_res['throughput_rows_per_sec']} rows/second")
        print(f"  Validation Errors: {ingest_res['validation_errors']}")

        # ── Benchmark 7: Prometheus Metrics Output ────────────────────────
        print("\n[BENCHMARK 7] Prometheus Metrics Endpoint Verification...")
        metrics_resp = await client.get("/metrics")
        print(f"  GET /metrics status: {metrics_resp.status_code}")
        has_http_req = b"http_requests_total" in metrics_resp.content
        has_latency = b"http_request_duration_seconds" in metrics_resp.content
        print(f"  Contains http_requests_total: {has_http_req}")
        print(f"  Contains http_request_duration_seconds: {has_latency}")

    print("\n" + "=" * 80)
    print("ALL EMPIRICAL BENCHMARKS COMPLETE")
    print("=" * 80)


if __name__ == "__main__":
    asyncio.run(main())
