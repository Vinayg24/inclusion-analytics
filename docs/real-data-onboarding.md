# Real Data Onboarding Guide — Adapter Framework

> **Status**: DRAFT - needs human and legal review  
> **Applies to version**: 1.0.0  

This guide provides technical instructions for software and data engineers adding new public benchmarks or external dataset releases to the Explainable Inclusion Analytics Platform using the `DatasetAdapter` framework.

---

## 1. Architecture Overview

External datasets must pass through the `DatasetAdapter` pipeline (`app/adapters/`) before reaching database models:

```
[External CSV / API] 
       │
       ▼
[DatasetAdapter] ──▶ 1. Download & verify SHA-256 Checksum
       │           2. Inspect schema & log sample rows
       │           3. Pseudonymise respondent IDs (Salted SHA-256)
       │           4. Map role families & experience bands
       │           5. Clean & winsorize compensation
       │           6. Consolidate demographics ("Multiple / self-described")
       │           7. Disable velocity metrics & ML flags
       ▼
[Database Persistence]
       ├── `datasets` (data_provenance = "public_survey")
       ├── `dataset_sources` (ODbL / DbCL licence metadata & cleaning log)
       └── `employees` (pseudonymised benchmark records)
       │
       ▼
[Metric Computation Engine] (Representation & Pay Gap ONLY)
```

---

## 2. Step-by-Step Implementation

### Step 1: Create the Source Profile (`app/adapters/profiles/<source>.yaml`)
Define the metadata, legal licence terms, raw column mappings, and capability flags:

```yaml
name: "Example Public Survey"
version: "2026"
licence: "Open Database License (ODbL) 1.0"
licence_url: "https://opendatacommons.org/licenses/odbl/1-0/"
attribution_text: "Data source: Example Organization."

capabilities:
  can_calculate_pay_gap: true
  can_calculate_representation: true
  can_calculate_promotion: false  # Cross-sectional surveys lack promotion history
  can_calculate_attrition: false   # No leaver events
  can_run_ml: false                # Benchmark subjects must not be scored by internal ML

label_vocabulary:
  department: "Role"
  tenure: "Experience"
```

### Step 2: Implement the `DatasetAdapter` Subclass
Create `app/adapters/<source>.py` inheriting from `DatasetAdapter`:

```python
from app.adapters.base import DatasetAdapter
from app.adapters.registry import adapter_registry

class ExampleAdapter(DatasetAdapter):
    def describe(self) -> dict: ...
    def download(self, target_dir: Path, force: bool = False) -> Path: ...
    def inspect(self, file_path: Path, sample_size: int = 20) -> dict: ...
    def to_platform_schema(self, file_path: Path, salt: str, **kwargs) -> tuple[list[dict], dict]: ...
    def provenance(self) -> dict: ...
    def capabilities(self) -> dict: ...
    def label_vocabulary(self) -> dict: ...

adapter_registry.register("example_source", ExampleAdapter)
```

### Step 3: Implement Deterministic Salted Pseudonymisation
Never store raw external respondent IDs bare. Hash each ID with an environment-controlled secret salt:

```python
hash_digest = hashlib.sha256(f"{salt}:{raw_id}".encode("utf-8")).hexdigest()[:12]
employee_id = f"EX-{hash_digest}"
```

### Step 4: Map Demographics Conservatively
When surveys permit multi-select demographic responses, consolidate multi-select respondents into `"Multiple / self-described"`. Never discard respondents simply because they selected multiple demographic attributes:

```python
if ";" in raw_gender:
    gender = "Multiple / self-described"
elif raw_gender in ("Man", "Male"):
    gender = "Male"
elif raw_gender in ("Woman", "Female"):
    gender = "Female"
else:
    gender = "Multiple / self-described"
```

### Step 5: Write the Ingestion CLI Script
Create `scripts/load_<source>.py` to run the ingestion, verify checksums, insert `dataset_sources`, and invoke `recompute_metrics()`.

---

## 3. Mandatory Safety & Honesty Rules

1. **Inspect Real Files**: Never guess column names or question structures. Run `adapter.inspect()` on official release archives and document exact question names.
2. **Never Simulate Survey Rows**: If raw data is unavailable due to network isolation, instruct the user to download the official archive and place it in `data/raw/`. Synthetic rows must never be passed off as public survey data.
3. **Keep Raw Data Out of Version Control**: `data/raw/` and `data/processed/` are strictly ignored by `.gitignore`. Check in only checksums and download scripts.
4. **Disable Inapplicable Analytics**: Cross-sectional public survey data MUST NOT be used for promotion gap analysis, attrition rate analysis, or individual ML predictions.

