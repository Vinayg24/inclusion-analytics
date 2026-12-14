"""
Stack Overflow Annual Developer Survey Dataset Adapter.

Implements DatasetAdapter interface for ingesting official Stack Overflow survey responses
into the platform schema under the Open Database License (ODbL) 1.0.

Key Data Transformations:
- Respondent ID -> Pseudonymous salted SHA-256 hash (e.g. SO-a1b2c3d4e5f6).
- Role family -> Platform departments (Software Engineering, Data & AI, Platform & Infrastructure, etc.).
- Years of professional experience -> tenure (float) and job_level (Junior, Mid-Level, Senior, Lead, Principal).
- ConvertedCompYearly (Annual USD) -> salary with winsorization / outlier bounds.
- Demographics -> Single categorical classification ("Multiple / self-described" for multi-selects).
- Velocity metrics -> promoted_flag=None, attrited_flag=None (capabilities disabled).
"""
from __future__ import annotations

import csv
import hashlib
import io
import logging
import os
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple

import yaml

from app.adapters.base import DatasetAdapter
from app.adapters.registry import adapter_registry

logger = logging.getLogger(__name__)

PROFILE_PATH = Path(__file__).resolve().parent / "profiles" / "stackoverflow.yaml"


class StackOverflowAdapter(DatasetAdapter):
    """Adapter for Stack Overflow Annual Developer Survey data releases."""

    def __init__(self, profile_path: Path = PROFILE_PATH) -> None:
        self.profile_path = profile_path
        if profile_path.exists():
            with open(profile_path, "r", encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
        else:
            self.config = {}

    def describe(self) -> Dict[str, Any]:
        """Return descriptive metadata."""
        return {
            "name": self.config.get("name", "Stack Overflow Annual Developer Survey"),
            "version": str(self.config.get("version", "2026")),
            "source_repo": self.config.get("source_repo", "https://github.com/StackExchange/Survey"),
            "portal_url": self.config.get("portal_url", "https://survey.stackoverflow.co"),
            "licence": self.config.get("licence", "Open Database License (ODbL) 1.0"),
            "licence_url": self.config.get("licence_url", "https://opendatacommons.org/licenses/odbl/1-0/"),
            "contents_licence": self.config.get("contents_licence", "Database Contents License (DbCL) 1.0"),
            "attribution_text": self.config.get("attribution_text", "Data source: Stack Exchange Inc."),
        }

    def download(self, target_dir: Path, force: bool = False) -> Path:
        """Download official CSV directly from StackExchange/Survey archive."""
        target_dir.mkdir(parents=True, exist_ok=True)
        raw_files = self.config.get("raw_files", {})
        download_url = raw_files.get("download_url")
        filename = raw_files.get("results_csv", "survey_results_public.csv")
        target_file = target_dir / filename

        if target_file.exists() and not force:
            logger.info("Found existing survey file at %s", target_file)
            return target_file

        logger.info("Downloading %s from %s...", filename, download_url)
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) InclusionAnalytics/1.0"}
        req = urllib.request.Request(download_url, headers=headers)
        with urllib.request.urlopen(req) as resp, open(target_file, "wb") as out_file:
            shutil.copyfileobj(resp, out_file)

        logger.info("Successfully downloaded %s (%.1f MB)", target_file, target_file.stat().st_size / (1024 * 1024))
        return target_file

    def inspect(self, file_path: Path, sample_size: int = 20) -> Dict[str, Any]:
        """Inspect header and sample rows from the raw survey CSV."""
        if not file_path.exists():
            raise FileNotFoundError(f"Survey file not found at {file_path}")

        with open(file_path, "r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.reader(f)
            header = next(reader)
            samples = []
            for _ in range(sample_size):
                try:
                    samples.append(next(reader))
                except StopIteration:
                    break

        return {
            "file_path": str(file_path),
            "file_size_bytes": file_path.stat().st_size,
            "total_columns": len(header),
            "header": header,
            "sample_count": len(samples),
            "samples": samples,
        }

    def to_platform_schema(
        self,
        file_path: Path,
        salt: str,
        country_filter: str | None = None,
        min_salary: float = 15000.0,
        max_salary: float = 1000000.0,
        winsorize: bool = True,
    ) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Transform raw Stack Overflow records into the platform Employee schema.
        """
        if not salt or len(salt) < 8:
            raise ValueError("A secure salt of at least 8 characters is required for respondent pseudonymisation.")

        effective_country = country_filter or self.config.get("default_filters", {}).get("country", "United States of America")
        role_map = self.config.get("role_family_mapping", {})

        col_mappings = self.config.get("column_mappings", {})
        col_id = col_mappings.get("response_id", "ResponseId")
        col_country = col_mappings.get("country", "Country")
        col_role = col_mappings.get("role", "Role")
        col_exp = col_mappings.get("experience_years", "WorkExp")
        col_comp = col_mappings.get("annual_salary_usd", "ConvertedCompYearly")
        col_gender = col_mappings.get("gender", "Gender")

        # Step 1: First pass to parse and filter by country and valid compensation
        raw_rows = []
        salaries = []
        counts = {
            "raw_total": 0,
            "country_matched": 0,
            "excluded_missing_salary": 0,
            "excluded_salary_bounds": 0,
            "excluded_missing_role": 0,
            "winsorized_count": 0,
            "final_cleaned": 0,
        }

        with open(file_path, "r", encoding="utf-8-sig", errors="replace") as f:
            reader = csv.DictReader(f)
            for row in reader:
                counts["raw_total"] += 1
                country = row.get(col_country, "").strip()
                if effective_country and country != effective_country:
                    continue
                counts["country_matched"] += 1

                # Role check (supports either 'DevType' or 'Role' column names across survey years)
                role_raw = (row.get(col_role) or row.get("Role") or row.get("DevType") or "").strip()
                if not role_raw or role_raw == "NA":
                    counts["excluded_missing_role"] += 1
                    continue

                # Compensation check
                comp_str = row.get(col_comp, "").strip()
                if not comp_str or comp_str == "NA":
                    counts["excluded_missing_salary"] += 1
                    continue

                try:
                    comp_val = float(comp_str)
                    if comp_val <= 0:
                        counts["excluded_missing_salary"] += 1
                        continue
                except ValueError:
                    counts["excluded_missing_salary"] += 1
                    continue

                # Salary bound pre-filtering
                if comp_val < min_salary or comp_val > max_salary:
                    counts["excluded_salary_bounds"] += 1
                    continue

                salaries.append(comp_val)
                raw_rows.append(row)

        if not raw_rows:
            return [], counts

        # Step 2: Compute winsorization percentiles if requested
        lower_bound = min_salary
        upper_bound = max_salary
        if winsorize and len(salaries) > 50:
            sorted_sal = sorted(salaries)
            p1_idx = int(0.01 * len(sorted_sal))
            p99_idx = int(0.99 * len(sorted_sal))
            lower_bound = max(min_salary, sorted_sal[p1_idx])
            upper_bound = min(max_salary, sorted_sal[p99_idx])

        # Step 3: Produce platform schema employee records
        employees: List[Dict[str, Any]] = []
        for row in raw_rows:
            raw_id = row.get(col_id, "").strip()
            # Pseudonymous salted hash
            hash_digest = hashlib.sha256(f"{salt}:{raw_id}".encode("utf-8")).hexdigest()[:12]
            pseudonym = f"SO-{hash_digest}"

            # Role -> Department (handle multi-valued roles by primary first selection)
            raw_role = (row.get(col_role) or row.get("DevType") or row.get("Role") or "").strip()
            primary_role = raw_role.split(";")[0].strip() if ";" in raw_role else raw_role
            department = role_map.get(primary_role, role_map.get(raw_role, "Other Engineering"))

            # Experience -> Tenure & Job Level
            exp_str = row.get(col_exp, "").strip()
            try:
                exp_years = float(exp_str) if exp_str and exp_str != "NA" else 3.0
            except ValueError:
                exp_years = 3.0

            if exp_years <= 2.0:
                job_level = "Junior"
            elif exp_years <= 5.0:
                job_level = "Mid-Level"
            elif exp_years <= 10.0:
                job_level = "Senior"
            elif exp_years <= 15.0:
                job_level = "Lead / Staff"
            else:
                job_level = "Principal / Executive"

            # Salary winsorization
            raw_comp = float(row.get(col_comp, "0"))
            if raw_comp < lower_bound:
                final_salary = lower_bound
                counts["winsorized_count"] += 1
            elif raw_comp > upper_bound:
                final_salary = upper_bound
                counts["winsorized_count"] += 1
            else:
                final_salary = raw_comp

            # Demographics (Gender)
            raw_gender = row.get(col_gender, "").strip()
            if not raw_gender or raw_gender == "NA":
                gender = "Prefer not to say"
            elif ";" in raw_gender:
                # Multi-select survey response
                gender = "Multiple / self-described"
            elif raw_gender == "Man":
                gender = "Male"
            elif raw_gender == "Woman":
                gender = "Female"
            elif "Non-binary" in raw_gender or "genderqueer" in raw_gender:
                gender = "Multiple / self-described"
            elif "Prefer not to say" in raw_gender:
                gender = "Prefer not to say"
            else:
                gender = "Multiple / self-described"

            # Ethnicity is not collected in recent SO surveys
            ethnicity = "Not reported / Public Survey"

            employees.append(
                {
                    "employee_id": pseudonym,
                    "department": department,
                    "job_level": job_level,
                    "gender": gender,
                    "ethnicity": ethnicity,
                    "salary": round(final_salary, 2),
                    "tenure": round(exp_years, 1),
                    "promoted_flag": None,
                    "attrited_flag": None,
                    "hire_date": None,
                }
            )

        counts["final_cleaned"] = len(employees)
        counts["winsorized_lower_bound_usd"] = lower_bound
        counts["winsorized_upper_bound_usd"] = upper_bound
        counts["target_country"] = effective_country

        return employees, counts

    def provenance(self) -> Dict[str, Any]:
        """Return legal and provenance metadata."""
        return {
            "source_name": self.config.get("name", "Stack Overflow Annual Developer Survey"),
            "source_version": str(self.config.get("version", "2026")),
            "licence": self.config.get("licence", "Open Database License (ODbL) 1.0"),
            "licence_url": self.config.get("licence_url", "https://opendatacommons.org/licenses/odbl/1-0/"),
            "contents_licence": self.config.get("contents_licence", "Database Contents License (DbCL) 1.0"),
            "attribution_text": self.config.get(
                "attribution_text",
                "Data is published under the Open Database License (ODbL) 1.0. Data source: Stack Exchange Inc. (survey.stackoverflow.co)",
            ),
            "retrieved_at": datetime.now(timezone.utc).isoformat(),
        }

    def capabilities(self) -> Dict[str, bool]:
        """Return capabilities supported by cross-sectional public survey data."""
        return {
            "can_calculate_pay_gap": True,
            "can_calculate_representation": True,
            "can_calculate_promotion": False,
            "can_calculate_attrition": False,
            "can_run_ml": False,
        }

    def label_vocabulary(self) -> Dict[str, str]:
        """Return UI display label overrides."""
        return {
            "department": "Role",
            "tenure": "Experience",
        }


# Auto-register adapter in the central registry
adapter_registry.register("stackoverflow", StackOverflowAdapter)

