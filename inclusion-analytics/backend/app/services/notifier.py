"""
Notification subsystem interface for the Alert Engine.
Provides in-app badge count management with pluggable architecture for future email/webhook dispatchers.
"""
from __future__ import annotations

import abc
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AlertNotificationPayload:
    """Immutable data transfer object for alert notifications."""
    alert_id: uuid.UUID
    tenant_id: uuid.UUID
    alert_type: str
    severity: str
    title: str
    message: str
    metric: str
    scope: Dict[str, Any]
    created_at: datetime


class BaseNotifier(abc.ABC):
    """Abstract base notifier interface."""

    @abc.abstractmethod
    async def notify(self, payload: AlertNotificationPayload) -> bool:
        """Dispatch notification to destination channel."""
        pass


class InAppNotifier(BaseNotifier):
    """
    Default in-app notifier.
    Maintains active notification badge state and logs event for client query.
    """

    async def notify(self, payload: AlertNotificationPayload) -> bool:
        logger.info(
            "InApp notification registered: alert_id=%s tenant_id=%s severity=%s title=%s",
            payload.alert_id,
            payload.tenant_id,
            payload.severity,
            payload.title,
        )
        # In-app notifications are surfaced in the navigation badge via GET /alerts/summary
        return True


class EmailNotifierStub(BaseNotifier):
    """
    Stub interface for future SMTP / AWS SES / SendGrid transactional dispatch.
    Not implemented for Phase 2.
    """

    def __init__(self, smtp_host: Optional[str] = None):
        self.smtp_host = smtp_host

    async def notify(self, payload: AlertNotificationPayload) -> bool:
        raise NotImplementedError(
            "Email notification dispatcher is not enabled in this deployment tier. "
            "Alerts are delivered via in-app navigation badges."
        )


_notifier_instance: Optional[BaseNotifier] = None


def get_notifier() -> BaseNotifier:
    """Dependency provider returning active notification dispatcher."""
    global _notifier_instance
    if _notifier_instance is None:
        _notifier_instance = InAppNotifier()
    return _notifier_instance

