"""ORM models package — import all models here so Alembic can discover them."""
from app.models.tenant import Tenant
from app.models.role import Role
from app.models.user import User
from app.models.session import Session
from app.models.dataset import Dataset
from app.models.dataset_source import DatasetSource
from app.models.employee import Employee
from app.models.audit_log import AuditLog
from app.models.metric import (
    MetricRepresentation,
    MetricPromotionGap,
    MetricPayGap,
    MetricAttrition,
)
from app.models.ml import (
    Prediction,
    Explanation,
    ModelRegistry,
    GlobalImportance,
)
from app.models.alert import (
    Alert,
    AlertThreshold,
    AlertEvent,
)
from app.models.consent import Consent
from app.models.uk_gpg_benchmark import UKGPGBenchmark
from app.models.report import InclusionReport

__all__ = [
    "Tenant",
    "Role",
    "User",
    "Session",
    "Dataset",
    "DatasetSource",
    "Employee",
    "AuditLog",
    "Consent",
    "UKGPGBenchmark",
    "InclusionReport",
    "MetricRepresentation",
    "MetricPromotionGap",
    "MetricPayGap",
    "MetricAttrition",
    "Prediction",
    "Explanation",
    "ModelRegistry",
    "GlobalImportance",
    "Alert",
    "AlertThreshold",
    "AlertEvent",
]

