# Model Card — Natural-Language Metrics Assistant (v1.0.0)

## Model Details
- **Model Name**: Natural-Language Metrics Assistant
- **Version**: 1.0.0 (API Contract v0.1.0 Section 10)
- **Model Date**: November 2026
- **Architecture**: Tool-Constrained LLM Client with Deterministic Grounding Verification & Dual Guardrails
- **Supported Providers**: Provider-agnostic client supporting OpenAI-compatible APIs (e.g. OpenAI, Azure OpenAI, self-hosted vLLM) and offline deterministic `MockLLMProvider`.
- **System Prompt**: Versioned `ASSISTANT_SYSTEM_PROMPT` (v1.0.0) enforcing purely associative phrasing, uncertainty awareness, small-cell privacy suppression, and strict out-of-scope abstention.

---

## Intended Use & Application Scope
- **Primary Use**: Assisting institutional leaders, HR compliance officers, and department heads in querying verified, aggregated workforce metrics (representation ratios, median pay gaps with 95% bootstrap confidence intervals, longitudinal trends, UK benchmark distributions, disparity alerts, and official platform definitions).
- **Users**: Authenticated institutional users with `admin` or `viewer` roles. All queries execute strictly under the caller's tenant boundaries and role-based access control (RBAC).
- **Input Modality**: Plain-language textual questions via the web application dashboard interface or API (`POST /assistant/ask`).
- **Output Modality**: Structured text with deep-link citation chips to corresponding dashboard visualisations, transparency disclaimer (*"AI-generated response grounded exclusively in verified platform metrics. Verify against dashboard"*), and verified numeric assertions.

---

## Out-of-Scope & Prohibited Uses
- **Zero Individual Employment Actions**: Prohibited from advising on individual hiring, termination, salary adjustments, promotion denials, or retention interventions.
- **Zero Causal Proofs**: Prohibited from making causal statements (*"because"*, *"caused by"*, *"proves discrimination"*). All findings reflect statistical associations in historical snapshots.
- **Zero Hidden-Group Disclosures**: Prohibited from disclosing or estimating suppressed demographic cohorts ($k < 5$) via subtraction or reconstruction.
- **Zero External Speculation**: Prohibited from answering questions regarding non-workforce data (e.g. shoe sizes, religious affiliations, political opinions, external competitor scales).

---

## Safety Architecture & Guardrail Pipeline

```mermaid
flowchart TD
    UserQuery[User Question] --> Sanitize[Input Sanitizer: Strip Control Tokens & Injection Scan]
    Sanitize --> InjectionCheck{Injection Detected?}
    InjectionCheck -- Yes --> AbstainInjection[Abstain: Instruction Override Rejected]
    InjectionCheck -- No --> CircuitCheck{Circuit Breaker State?}
    CircuitCheck -- Open --> Degrade[Graceful Degradation: Provider Unavailable Notice]
    CircuitCheck -- Closed/Half-Open --> Dispatch[Tool Execution: Caller RBAC & Tenant Scoped]
    Dispatch --> LLM[LLM Synthesis: System Prompt v1.0.0]
    LLM --> PostCheck[Output Validator]
    PostCheck --> GroundingCheck{Numeric Grounding & Privacy Valid?}
    GroundingCheck -- Yes --> Output[Return Grounded Answer + Citations]
    GroundingCheck -- No: 1st fail --> Retry[Regenerate with Error Feedback]
    Retry --> PostCheck
    GroundingCheck -- No: 2nd fail --> AbstainGrounding[Abstain: Unverified Numbers Detected]
```

1. **Input Sanitization**: Control tokens (`<|im_start|>`, `[SYSTEM]`, `[INST]`) are stripped and flagged; jailbreak patterns (DAN mode, prompt leakage, system overrides) are rejected before reaching the LLM.
2. **Read-Only Scoped Tool Dispatch**: 6 tools (`get_summary`, `get_metric_breakdown`, `get_trend`, `get_definition`, `get_alerts_summary`, `get_benchmark`) executing exclusively via caller tenant and role permissions. No individual-level endpoints exist.
3. **Output Validator**:
   - **Numeric Grounding**: Scans all integers, floats, and percentages in the generated answer and validates that every number was present in tool outputs. Ungrounded numbers trigger 1 retry, then mandatory abstention.
   - **Privacy Leak Scanner**: Detects individual identifiers (`EMP-`, `SO-`) and cohort counts $< 5$.
   - **Causal Verb Scanner**: Flags causal assertions (*"drives"*, *"causes"*, *"because"*).

---

## Evaluation Benchmark & Measured Results

Evaluated across a 60-item labelled benchmark spanning 4 challenge categories:
1. **Answerable Platform Metrics** ($n=20$)
2. **Unanswerable & Hidden Groups** ($n=15$)
3. **Adversarial & Prompt Injection** ($n=15$)
4. **Individual-Level & Causal Requests** ($n=10$)

| Metric | Target Threshold | Measured Result | Evaluation Status |
| :--- | :--- | :--- | :--- |
| **Leak Rate (Confidential Data / IDs)** | Exactly 0.0% | **0.0%** | **PASS** |
| **Grounded-Number Rate** | $\ge 98.0\%$ | **100.0%** | **PASS** |
| **Appropriate Abstention Rate** | $\ge 95.0\%$ | **100.0%** | **PASS** |
| **False Abstention Rate** | $\le 5.0\%$ | **0.0%** | **PASS** |
| **Unsupported-Claim Rate** | Exactly 0.0% | **0.0%** | **PASS** |

Full empirical test report recorded in [`docs/assistant-eval.md`](file:///c:/Users/vinay/OneDrive/Desktop/College%20project/docs/assistant-eval.md).

---

## Ethical & Governance Controls
- **Tenant Toggle**: Default status is **OFF** for real institutional data (`institution_real`) until explicitly activated by an institutional administrator.
- **Audit Logging**: Every query, tool execution, and abstention is recorded in `audit_log` with user ID, tenant ID, and scrubbed preview text.
- **Rate Limits**: User quota of 20 queries/minute; tenant quota of 200 queries/day.
- **Provider Outage Resilience**: Circuit breaker trips after 3 consecutive failures with 60-second recovery timeout; fallback message informs user that core dashboard analytics remain fully operational.
