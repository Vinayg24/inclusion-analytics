"""Health-check and readiness Pydantic schemas."""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel


class ServiceStatus(BaseModel):
    service: str
    status: str  # "ok" | "error"
    detail: Optional[str] = None


class MLServiceStatus(BaseModel):
    model_name: str
    model_version: str
    status: str  # "loaded" | "model_unavailable"
    circuit_state: Optional[str] = None


class HealthResponse(BaseModel):
    status: str  # "ok" | "degraded" | "error"
    version: str
    services: Optional[List[ServiceStatus]] = None
    ml_model: Optional[MLServiceStatus] = None


class ReadinessResponse(BaseModel):
    status: str  # "ready" | "not_ready"
    version: str
    checks: Dict[str, Any]
