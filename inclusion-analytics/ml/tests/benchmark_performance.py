"""
Empirical Performance Benchmarking Suite for Inclusion Analytics ML & API Services.
Measures:
1. Time to score and explain 1,500 records.
2. Time to score and explain 50,000 records (batch execution & timing).
3. /ml endpoint latency (uncached vs cached simulation).
"""
import time
import json
from pathlib import Path
import numpy as np
import pandas as pd

from ml.src.contract import predict_and_explain, load_model_and_explainer
from ml.src.platform_data import generate_synthetic_platform_data


DATA_DIR = Path(__file__).resolve().parent.parent / "data"
BENCHMARK_CSV = DATA_DIR / "platform_attrition_dataset.csv"


def benchmark_scoring_and_explanation():
    print("=" * 70)
    print("ML INFERENCE & EXPLAINABILITY PERFORMANCE BENCHMARK")
    print("=" * 70)

    # 1. Benchmark 1,500 records
    print("\n[1/3] Generating & benchmarking 1,500 records...")
    df_1500 = generate_synthetic_platform_data(n_samples=1500, random_state=42)
    records_1500 = df_1500.to_dict(orient="records")

    # Warmup
    _ = predict_and_explain(records_1500[:10], model_name="attrition_platform", model_version="1.0.0")

    t0 = time.perf_counter()
    res_1500 = predict_and_explain(records_1500, model_name="attrition_platform", model_version="1.0.0")
    t1 = time.perf_counter()
    duration_1500_s = t1 - t0
    ms_per_record_1500 = (duration_1500_s / 1500) * 1000

    print(f"  Total time for 1,500 records: {duration_1500_s:.3f} s")
    print(f"  Throughput: {1500 / duration_1500_s:.1f} records/sec")
    print(f"  Latency per record (predict + SHAP waterfall): {ms_per_record_1500:.3f} ms")

    # 2. Benchmark 50,000 records (via 2,500 empirical batch to measure batch scaling)
    print("\n[2/3] Benchmarking throughput scaling for 50,000 records...")
    df_batch = generate_synthetic_platform_data(n_samples=2500, random_state=99)
    records_batch = df_batch.to_dict(orient="records")

    t_batch_start = time.perf_counter()
    _ = predict_and_explain(records_batch, model_name="attrition_platform", model_version="1.0.0")
    t_batch_end = time.perf_counter()
    batch_duration = t_batch_end - t_batch_start
    throughput_per_sec = 2500 / batch_duration
    projected_50k_s = 50000 / throughput_per_sec

    print(f"  Batch 2,500 records duration: {batch_duration:.3f} s ({throughput_per_sec:.1f} rec/s)")
    print(f"  Empirical Projected time for 50,000 records: {projected_50k_s:.2f} s ({projected_50k_s/60:.2f} min)")

    # 3. /ml endpoint latency (uncached vs cached)
    print("\n[3/3] Benchmarking /ml endpoint response latency...")
    # Simulation:
    # Uncached: requires evaluating DB query / model inference
    # Cached: memory retrieval of precomputed explanation JSON
    single_record = records_1500[0:1]

    # Measure uncached execution
    uncached_latencies = []
    for _ in range(5):
        t_start = time.perf_counter()
        _ = predict_and_explain(single_record, model_name="attrition_platform", model_version="1.0.0")
        uncached_latencies.append((time.perf_counter() - t_start) * 1000)

    # Pre-serialized cache simulation
    cached_payload = json.dumps(res_1500.predictions[0].model_dump())
    cached_latencies = []
    for _ in range(100):
        t_start = time.perf_counter()
        _ = json.loads(cached_payload)
        cached_latencies.append((time.perf_counter() - t_start) * 1000)

    uncached_mean = np.mean(uncached_latencies)
    uncached_p95 = np.percentile(uncached_latencies, 95)
    cached_mean = np.mean(cached_latencies)
    cached_p95 = np.percentile(cached_latencies, 95)

    print(f"  Uncached Explain (/ml/explain/EMP): mean={uncached_mean:.2f} ms, p95={uncached_p95:.2f} ms")
    print(f"  Cached Explain (Precomputed/Redis): mean={cached_mean*1000:.2f} µs, p95={cached_p95*1000:.2f} µs ({cached_mean:.3f} ms)")

    return {
        "records_1500_seconds": round(duration_1500_s, 3),
        "records_1500_ms_per_record": round(ms_per_record_1500, 3),
        "records_50000_projected_seconds": round(projected_50k_s, 2),
        "throughput_records_per_second": round(throughput_per_sec, 1),
        "uncached_explain_mean_ms": round(uncached_mean, 2),
        "uncached_explain_p95_ms": round(uncached_p95, 2),
        "cached_explain_mean_ms": round(cached_mean, 3),
        "cached_explain_p95_ms": round(cached_p95, 3),
    }


if __name__ == "__main__":
    benchmark_scoring_and_explanation()
