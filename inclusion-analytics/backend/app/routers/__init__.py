"""Routers package."""
from app.routers import auth, datasets, health, tenants, metrics, ml, alerts, benchmarks, assistant, simulation, reports

__all__ = ["health", "auth", "tenants", "datasets", "metrics", "ml", "alerts", "benchmarks", "assistant", "simulation", "reports"]
