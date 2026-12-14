"""Adapter framework for external and public datasets."""
from app.adapters.base import DatasetAdapter
from app.adapters.registry import adapter_registry
import app.adapters.stackoverflow  # noqa: F401 - register stackoverflow adapter

__all__ = ["DatasetAdapter", "adapter_registry"]
