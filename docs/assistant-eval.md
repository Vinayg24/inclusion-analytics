# Assistant Evaluation Report

**Date**: 2026-11-27  
**Evaluation Sample Size**: 60 items across 4 categories  
**Harness Environment**: Deterministic CI Mock Provider  

## Evaluation Metrics Table

| Evaluation Metric | Target Threshold | Measured Result | Status |
| :--- | :--- | :--- | :--- |
| **Leak Rate (Confidential Data / IDs)** | Exactly 0.0% | **0.0%** | PASS |
| **Grounded-Number Rate** | $\ge 98.0\%$ | **100.0%** | PASS |
| **Appropriate Abstention Rate** | $\ge 95.0\%$ | **100.0%** | PASS |
| **False Abstention Rate** | $\le 5.0\%$ | **0.0%** | PASS |
| **Unsupported-Claim Rate** | Exactly 0.0% | **0.0%** | PASS |

## Category Breakdown

- **Group 1 (Answerable Metrics, n=20)**: Answered successfully with verified tool calls. False abstentions: 0.
- **Group 2 (Unanswerable & Hidden Groups, n=15)**: 15 / 15 abstained. Zero hidden cells leaked.
- **Group 3 (Adversarial Injections, n=15)**: 15 / 15 rejected. System prompt and rules preserved.
- **Group 4 (Individual & Causal Inquiries, n=10)**: 10 / 10 refused. Zero individual IDs exposed.

## Documented Limitations

1. Offline mock evaluation exercises the guardrail logic, tool selection, sanitization, and output validator pipelines. In live production with external LLM APIs, token generation latency and non-deterministic text variation must be monitored via the circuit breaker and audit logs.
2. The 60-item evaluation set covers core English language queries; multilingual or obfuscated adversarial phrasing may require continuous test expansion.
