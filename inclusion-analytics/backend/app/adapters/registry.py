"""Adapter registry — dynamic discovery and retrieval of registered dataset adapters."""
from __future__ import annotations

import logging
from typing import Dict, Type

from app.adapters.base import DatasetAdapter

logger = logging.getLogger(__name__)


class AdapterRegistry:
    """Registry maintaining active dataset adapters by identifier."""

    def __init__(self) -> None:
        self._adapters: Dict[str, Type[DatasetAdapter]] = {}

    def register(self, name: str, adapter_cls: Type[DatasetAdapter]) -> None:
        """Register a new DatasetAdapter subclass."""
        if name in self._adapters:
            logger.warning("Overwriting registered adapter %r", name)
        self._adapters[name.lower()] = adapter_cls
        logger.info("Registered dataset adapter: %s (%s)", name, adapter_cls.__name__)

    def get(self, name: str) -> DatasetAdapter:
        """Instantiate and return the requested adapter."""
        key = name.lower()
        if key not in self._adapters:
            raise KeyError(
                f"Adapter {name!r} not found in registry. Registered: {list(self._adapters.keys())}"
            )
        return self._adapters[key]()

    def list_adapters(self) -> Dict[str, Dict]:
        """Return descriptions of all registered adapters."""
        result = {}
        for key, cls in self._adapters.items():
            instance = cls()
            result[key] = {
                "name": key,
                "description": instance.describe(),
                "capabilities": instance.capabilities(),
                "provenance": instance.provenance(),
                "label_vocabulary": instance.label_vocabulary(),
            }
        return result


adapter_registry = AdapterRegistry()

