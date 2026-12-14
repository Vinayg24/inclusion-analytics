"""
Prometheus Metrics Registry and Monitoring Instrumentation.

Exposes standard Prometheus operational metrics:
- Request rate, latency, and HTTP status codes per route
- Background job execution duration and outcome
- Cache hit and miss counters
- ML model scoring latency histograms
- Background job queue depth gauges
"""
from __future__ import annotations

import time
from typing import Callable

from fastapi import Request, Response
from prometheus_client import (
    CONTENT_TYPE_LATEST,
    CollectorRegistry,
    Counter,
    Gauge,
    Histogram,
    generate_latest,
)
from starlette.middleware.base import BaseHTTPMiddleware

# Central Prometheus registry
registry = CollectorRegistry(auto_describe=True)

# 1. HTTP Request Metrics
HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total count of HTTP requests processed by route and status code.",
    ["method", "handler", "status"],
    registry=registry,
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request latency histogram in seconds.",
    ["method", "handler"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 0.8, 1.0, 2.5, 5.0, 10.0),
    registry=registry,
)

HTTP_REQUESTS_IN_PROGRESS = Gauge(
    "http_requests_in_progress",
    "Number of HTTP requests currently being executed.",
    ["method", "handler"],
    registry=registry,
)

# 2. Background Job Metrics
BACKGROUND_JOB_DURATION_SECONDS = Histogram(
    "background_job_duration_seconds",
    "Execution duration of asynchronous background tasks in seconds.",
    ["job_type", "status"],
    buckets=(0.05, 0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0),
    registry=registry,
)

JOB_QUEUE_DEPTH = Gauge(
    "background_job_queue_depth",
    "Current number of pending or running background jobs by type.",
    ["job_type"],
    registry=registry,
)

# 3. Cache Performance Metrics
CACHE_HITS_TOTAL = Counter(
    "cache_hits_total",
    "Total number of cache hits.",
    ["cache_type"],
    registry=registry,
)

CACHE_MISSES_TOTAL = Counter(
    "cache_misses_total",
    "Total number of cache misses.",
    ["cache_type"],
    registry=registry,
)

# 4. ML Model Scoring Latency Metrics
MODEL_SCORING_DURATION_SECONDS = Histogram(
    "model_scoring_duration_seconds",
    "Machine learning inference scoring duration in seconds.",
    ["model_name", "model_version"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0),
    registry=registry,
)

CIRCUIT_BREAKER_STATE = Gauge(
    "circuit_breaker_state",
    "Circuit breaker state: 0=CLOSED (healthy), 1=HALF_OPEN (probing), 2=OPEN (failing fast).",
    ["service_name"],
    registry=registry,
)


def record_cache_hit(cache_type: str = "redis_metrics") -> None:
    CACHE_HITS_TOTAL.labels(cache_type=cache_type).inc()


def record_cache_miss(cache_type: str = "redis_metrics") -> None:
    CACHE_MISSES_TOTAL.labels(cache_type=cache_type).inc()


def record_model_scoring(model_name: str, model_version: str, duration_seconds: float) -> None:
    MODEL_SCORING_DURATION_SECONDS.labels(
        model_name=model_name, model_version=model_version
    ).observe(duration_seconds)


def record_background_job(job_type: str, status: str, duration_seconds: float) -> None:
    BACKGROUND_JOB_DURATION_SECONDS.labels(job_type=job_type, status=status).observe(
        duration_seconds
    )


def set_queue_depth(job_type: str, depth: int) -> None:
    JOB_QUEUE_DEPTH.labels(job_type=job_type).set(depth)


def set_circuit_state(service_name: str, state_value: int) -> None:
    CIRCUIT_BREAKER_STATE.labels(service_name=service_name).set(state_value)


class PrometheusMetricsMiddleware(BaseHTTPMiddleware):
    """
    Measures request rate, latency, and status code per route.
    """

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        path = request.url.path
        method = request.method

        # Normalize handler path to avoid label cardinality explosion on IDs
        handler = path
        if path.startswith("/datasets/") and len(path.split("/")) == 3:
            handler = "/datasets/{id}"
        elif path.startswith("/ml/explain/"):
            handler = "/ml/explain/{employee_ref}"
        elif path.startswith("/alerts/") and len(path.split("/")) >= 3:
            parts = path.split("/")
            handler = f"/alerts/{{id}}/{parts[3]}" if len(parts) > 3 else "/alerts/{id}"
        elif path.startswith("/privacy/employees/"):
            handler = "/privacy/employees/{employee_ref}"

        HTTP_REQUESTS_IN_PROGRESS.labels(method=method, handler=handler).inc()
        start_time = time.time()
        status_code = 500

        try:
            response = await call_next(request)
            status_code = response.status_code
            return response
        finally:
            duration = time.time() - start_time
            HTTP_REQUESTS_IN_PROGRESS.labels(method=method, handler=handler).dec()
            HTTP_REQUESTS_TOTAL.labels(
                method=method, handler=handler, status=str(status_code)
            ).inc()
            HTTP_REQUEST_DURATION_SECONDS.labels(
                method=method, handler=handler
            ).observe(duration)


def get_prometheus_metrics_payload() -> bytes:
    """Serialize registered Prometheus metrics into the standard Prometheus exposition format."""
    return generate_latest(registry)

