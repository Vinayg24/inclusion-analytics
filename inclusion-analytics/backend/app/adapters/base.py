"""
Base DatasetAdapter interface for external and public datasets.

Every adapter implements:
- describe(): metadata, license, edition, source description
- download(): retrieves and verifies raw data files into target directory
- inspect(): examines raw data headers, row counts, and sample records
- to_platform_schema(): cleans, hashes, winsorizes, and transforms rows into platform Employee schema
- provenance(): returns structured provenance record for database persistence
- capabilities(): returns capability gating flags
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Tuple


class DatasetAdapter(ABC):
    """Abstract base class for external dataset ingestion adapters."""

    @abstractmethod
    def describe(self) -> Dict[str, Any]:
        """Return adapter name, survey year/version, description, and source URL."""
        raise NotImplementedError

    @abstractmethod
    def download(self, target_dir: Path, force: bool = False) -> Path:
        """Download raw dataset from official source, verify checksum, and return path."""
        raise NotImplementedError

    @abstractmethod
    def inspect(self, file_path: Path, sample_size: int = 20) -> Dict[str, Any]:
        """Inspect header, column list, and return sample records from raw file."""
        raise NotImplementedError

    @abstractmethod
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
        Transform raw survey rows into platform Employee dictionary records.

        Returns:
            Tuple of (cleaned_employee_rows, cleaning_metadata)
        """
        raise NotImplementedError

    @abstractmethod
    def provenance(self) -> Dict[str, Any]:
        """Return legal licence, attribution notice, and retrieval metadata."""
        raise NotImplementedError

    @abstractmethod
    def capabilities(self) -> Dict[str, bool]:
        """
        Return supported and disabled feature capability flags for this dataset.
        For public cross-sectional surveys:
          can_calculate_pay_gap: True
          can_calculate_representation: True
          can_calculate_promotion: False (no longitudinal promotion events)
          can_calculate_attrition: False (no departure events)
          can_run_ml: False (cross-sectional respondents are not internal employees)
        """
        raise NotImplementedError

    @abstractmethod
    def label_vocabulary(self) -> Dict[str, str]:
        """Return UI display label overrides (e.g. {'department': 'Role', 'tenure': 'Experience'})."""
        raise NotImplementedError

