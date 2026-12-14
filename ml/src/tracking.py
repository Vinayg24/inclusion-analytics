"""
Experiment tracking and structured logging module for Inclusion Analytics ML package.
Provides structured JSONL run logging and graceful MLflow integration.
"""
from __future__ import annotations

import os
import json
import uuid
from datetime import datetime, timezone
from typing import Dict, Any, Optional


DEFAULT_EXPERIMENT_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "experiments"
)


class RunTracker:
    """
    Manages experiment run tracking, saving structured JSON logs of parameters,
    cross-validation results, evaluation metrics, and artifact metadata.
    """

    def __init__(self, experiment_name: str = "attrition_modeling", experiment_dir: Optional[str] = None):
        self.experiment_name = experiment_name
        self.experiment_dir = experiment_dir or DEFAULT_EXPERIMENT_DIR
        os.makedirs(self.experiment_dir, exist_ok=True)
        self.run_id = f"run_{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}"
        self.start_time = datetime.now(timezone.utc).isoformat()
        self.run_data: Dict[str, Any] = {
            "run_id": self.run_id,
            "experiment_name": self.experiment_name,
            "created_at": self.start_time,
            "params": {},
            "metrics": {},
            "artifacts": {},
            "tags": {},
        }

    def log_param(self, key: str, value: Any) -> None:
        """Log a single hyperparameter or configuration value."""
        self.run_data["params"][key] = value

    def log_params(self, params: Dict[str, Any]) -> None:
        """Log a dictionary of hyperparameters."""
        self.run_data["params"].update(params)

    def log_metric(self, key: str, value: float) -> None:
        """Log an evaluation metric."""
        self.run_data["metrics"][key] = float(value)

    def log_metrics(self, metrics: Dict[str, float]) -> None:
        """Log a dictionary of evaluation metrics."""
        for k, v in metrics.items():
            if isinstance(v, (int, float, bool, np_number := (int, float))):
                self.run_data["metrics"][k] = float(v)

    def log_artifact(self, artifact_name: str, artifact_path: str) -> None:
        """Record an artifact location associated with this run."""
        self.run_data["artifacts"][artifact_name] = artifact_path

    def set_tag(self, key: str, value: Any) -> None:
        """Tag run with custom metadata."""
        self.run_data["tags"][key] = value

    def end_run(self) -> Dict[str, Any]:
        """Finalize the run and persist structured JSON records."""
        self.run_data["completed_at"] = datetime.now(timezone.utc).isoformat()

        # 1. Append to cumulative runs.jsonl
        jsonl_path = os.path.join(self.experiment_dir, "runs.jsonl")
        with open(jsonl_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(self.run_data) + "\n")

        # 2. Write individual latest run summary
        latest_path = os.path.join(self.experiment_dir, "latest_run.json")
        with open(latest_path, "w", encoding="utf-8") as f:
            json.dump(self.run_data, f, indent=2)

        return self.run_data

