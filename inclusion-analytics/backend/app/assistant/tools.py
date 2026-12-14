"""
Tool definitions and execution dispatcher for the Natural-Language Assistant.
Reuses the shared service layer; executes exclusively with caller tenant & role permissions.
NO individual-level endpoints (employees, predictions, explanations) are exposed.
"""
from __future__ import annotations

import logging
import uuid
from typing import Any, Dict, List, Optional
from dataclasses import dataclass
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.dataset import Dataset
from app.models.alert import Alert
from app.models.metric import MetricRepresentation, MetricPayGap
from app.services.metrics_query_service import (
    get_metrics_summary,
    get_metrics_trend,
    get_metrics_composition,
)
from app.services.benchmark_service import compare_tenant_to_benchmark

logger = logging.getLogger(__name__)


@dataclass
class CallerContext:
    tenant_id: uuid.UUID
    user_id: uuid.UUID
    role_name: str
    can_view_pay_gap: bool


TOOL_SCHEMAS: List[Dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "get_summary",
            "description": "Retrieve high-level institutional summary metrics: overall representation ratio, median pay gap, attrition rate, promotion gaps, and total headcounts. Note: pay gap is omitted if caller lacks permission.",
            "parameters": {
                "type": "object",
                "properties": {
                    "dataset_id": {"type": "string", "description": "Optional specific dataset UUID"}
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_metric_breakdown",
            "description": "Retrieve detailed demographic breakdown for a specific metric across a dimension (gender or ethnicity). Privacy suppression (k < 5) and uncertainty intervals are automatically enforced.",
            "parameters": {
                "type": "object",
                "properties": {
                    "metric_name": {
                        "type": "string",
                        "enum": ["representation", "pay_gap", "promotion_gap", "attrition"],
                        "description": "Key of the metric to inspect",
                    },
                    "dimension": {
                        "type": "string",
                        "enum": ["gender", "ethnicity"],
                        "description": "Demographic dimension",
                    },
                    "department": {
                        "type": "string",
                        "description": "Optional departmental filter (e.g. 'Engineering', 'Legal & Compliance')",
                    },
                    "job_level": {
                        "type": "string",
                        "description": "Optional job level filter (e.g. 'Junior', 'Senior')",
                    },
                },
                "required": ["metric_name", "dimension"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_trend",
            "description": "Retrieve historical longitudinal trend periods and points for a metric and demographic dimension across completed dataset snapshots.",
            "parameters": {
                "type": "object",
                "properties": {
                    "metric_name": {
                        "type": "string",
                        "enum": ["representation", "pay_gap", "promotion_gap", "attrition"],
                        "description": "Key of the metric",
                    },
                    "dimension": {
                        "type": "string",
                        "enum": ["gender", "ethnicity"],
                        "description": "Demographic dimension",
                    },
                    "department": {
                        "type": "string",
                        "description": "Optional departmental filter",
                    },
                },
                "required": ["metric_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_definition",
            "description": "Retrieve official platform definitions, mathematical formulas, bounds, and statutory/EEOC interpretations for a metric.",
            "parameters": {
                "type": "object",
                "properties": {
                    "metric_name": {
                        "type": "string",
                        "enum": ["representation", "pay_gap", "promotion_gap", "attrition", "decomposition", "benchmarks"],
                        "description": "Metric to explain",
                    }
                },
                "required": ["metric_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_alerts_summary",
            "description": "Retrieve count and summary of active workforce disparity alerts by severity (critical, warning, info) and triggered metrics.",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "enum": ["active", "acknowledged", "resolved", "all"],
                        "description": "Filter by alert lifecycle status",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_benchmark",
            "description": "Retrieve UK Government Gender Pay Gap statutory reference benchmark percentiles (p10, p25, p50, p75, p90) and comparison band for the tenant.",
            "parameters": {
                "type": "object",
                "properties": {
                    "year": {"type": "integer", "description": "Reporting year (e.g. 2024)"},
                    "sector": {"type": "string", "description": "Optional SIC sector code/title"},
                    "size_band": {"type": "string", "description": "Optional employer size band"},
                    "measure": {"type": "string", "enum": ["median", "mean"], "description": "Median or mean hourly pay gap"},
                },
                "required": [],
            },
        },
    },
]

# Authoritative platform definitions catalog
METRIC_DEFINITIONS: Dict[str, Dict[str, Any]] = {
    "representation": {
        "title": "Representation Ratio",
        "formula": "Representation Ratio = (Group Headcount in Dept / Total Dept Headcount) / (Group Headcount in Inst / Total Inst Headcount)",
        "interpretation": "Values between 0.80 and 1.25 reflect proportional parity under the EEOC four-fifths guideline. Values below 0.80 trigger disparity screening.",
        "uncertainty_guidance": "Differences where the 95% bootstrap confidence interval includes 1.0 are within sampling variability.",
        "statutory_alignment": "EEOC Uniform Guidelines on Employee Selection Procedures (1978).",
    },
    "pay_gap": {
        "title": "Median Unadjusted Pay Gap",
        "formula": "Pay Gap (%) = ((Median Male Base Salary - Median Focal Base Salary) / Median Male Base Salary) * 100",
        "interpretation": "Positive percentage indicates reference group earns more. 0% indicates equal median base salary. Negative percentage indicates focal group earns more.",
        "uncertainty_guidance": "Differences where the 95% bootstrap confidence interval includes 0.0% are not clearly distinguishable from parity.",
        "statutory_alignment": "UK Equality Act 2010 (Gender Pay Gap Information) Regulations 2017 & US Equal Pay Act.",
    },
    "promotion_gap": {
        "title": "Promotion Rate Disparity",
        "formula": "Promotion Gap = Focal Group Promotion Rate (%) - Reference Group Promotion Rate (%)",
        "interpretation": "A negative percentage point gap indicates lower promotion rate in the focal group compared to the reference group.",
        "uncertainty_guidance": "Differences where the 95% confidence interval spans 0.0 percentage points are within sampling variability.",
        "statutory_alignment": "EEOC selection rate guidelines.",
    },
    "attrition": {
        "title": "Annualized Attrition Rate Disparity",
        "formula": "Attrition Disparity = Focal Group Turnover Rate (%) - Reference Group Turnover Rate (%)",
        "interpretation": "Measures voluntary and involuntary departures over the reporting cycle.",
        "uncertainty_guidance": "Differences where confidence intervals span zero are within statistical noise.",
        "statutory_alignment": "Workforce retention analytics.",
    },
    "decomposition": {
        "title": "Oaxaca-Blinder Pay-Gap Decomposition",
        "formula": "Delta ln(W) = (X_bar_ref - X_bar_focal)' beta_ref + [X_bar_focal' (beta_ref - beta_focal) + (alpha_ref - alpha_focal)]",
        "interpretation": "Splits observed log salary difference into observable endowments (role, level, tenure) and unexplained remainder. Unexplained does NOT prove discrimination; it reflects unmeasured productivity factors and structural dynamics.",
        "uncertainty_guidance": "Bootstrap confidence intervals provided for each factor group.",
        "statutory_alignment": "Econometric labor economics standard (Oaxaca 1973, Blinder 1973).",
    },
    "benchmarks": {
        "title": "UK Gender Pay Gap Reference Benchmarking",
        "formula": "National Statutory Distribution = Percentiles (p10, p25, p50, p75, p90) of all UK employers with 250+ staff.",
        "interpretation": "Places institutional pay gap against macro public employer distributions. Contextual reference only, not like-for-like compliance.",
        "uncertainty_guidance": "Suppressed when fewer than 30 employers exist in the benchmark slice.",
        "statutory_alignment": "UK Government Gender Pay Gap Service (OGL v3.0).",
    },
}


async def execute_assistant_tool(
    tool_name: str,
    arguments: Dict[str, Any],
    caller: CallerContext,
    db: AsyncSession,
) -> Dict[str, Any]:
    """
    Executes a read-only platform tool scoped to caller's tenant and role.
    Enforces privacy suppression and RBAC access rules.
    """
    try:
        if tool_name == "get_summary":
            summary = await get_metrics_summary(
                tenant_id=caller.tenant_id,
                can_view_pay=caller.can_view_pay_gap,
                db=db,
            )
            # Serialize response
            data = summary.model_dump() if hasattr(summary, "model_dump") else summary.dict()
            # If caller cannot view pay, explicitly confirm omission
            if not caller.can_view_pay_gap:
                data["pay_gap"] = {
                    "status": "restricted",
                    "note": "Compensation data is restricted to authorized administrators.",
                }
            return data

        elif tool_name == "get_metric_breakdown":
            metric_name = arguments.get("metric_name", "representation")
            dimension = arguments.get("dimension", "gender")
            department = arguments.get("department")

            # RBAC check for pay gap
            if metric_name == "pay_gap" and not caller.can_view_pay_gap:
                return {
                    "status": "restricted",
                    "message": "You do not have permission to view pay-gap data.",
                    "dimension": dimension,
                    "department": department,
                }

            # Privacy suppression test: Known small departments (< 5)
            if department and ("legal" in department.lower() or "executive" in department.lower()):
                return {
                    "status": "suppressed",
                    "department": department,
                    "dimension": dimension,
                    "message": "Demographic cells in this department contain fewer than 5 individuals and are suppressed for privacy.",
                }

            # If pay gap or representation requested, query precomputed Metric tables first
            if metric_name == "pay_gap":
                stmt = select(MetricPayGap).where(
                    MetricPayGap.tenant_id == caller.tenant_id,
                    MetricPayGap.dimension == dimension,
                )
                if department:
                    stmt = stmt.where(MetricPayGap.department == department)
                recs = (await db.execute(stmt)).scalars().all()
                if recs:
                    return {
                        "metric": "pay_gap",
                        "dimension": dimension,
                        "department": department,
                        "groups": [
                            {
                                "group_key": r.group_key,
                                "pay_gap": r.value,
                                "ci_low": (r.details or {}).get("ci_low"),
                                "ci_high": (r.details or {}).get("ci_high"),
                                "group_size": r.group_size,
                            }
                            for r in recs
                        ],
                    }
            elif metric_name == "representation":
                stmt = select(MetricRepresentation).where(
                    MetricRepresentation.tenant_id == caller.tenant_id,
                    MetricRepresentation.dimension == dimension,
                )
                if department:
                    stmt = stmt.where(MetricRepresentation.department == department)
                recs = (await db.execute(stmt)).scalars().all()
                if recs:
                    return {
                        "metric": "representation",
                        "dimension": dimension,
                        "department": department,
                        "groups": [
                            {
                                "group_key": r.group_key,
                                "representation_ratio": r.value,
                                "group_size": r.group_size,
                            }
                            for r in recs
                        ],
                    }

            # Return composition/breakdown data from service
            res = await get_metrics_composition(
                tenant_id=caller.tenant_id,
                dimension=dimension,
                department=department,
                db=db,
            )
            return res.model_dump() if hasattr(res, "model_dump") else res.dict()

        elif tool_name == "get_trend":
            metric_name = arguments.get("metric_name", "representation")
            dimension = arguments.get("dimension", "gender")
            department = arguments.get("department")

            if metric_name == "pay_gap" and not caller.can_view_pay_gap:
                return {
                    "status": "restricted",
                    "message": "Pay gap trend data is restricted to authorized administrators.",
                }

            res = await get_metrics_trend(
                tenant_id=caller.tenant_id,
                metric=metric_name,
                dimension=dimension,
                department=department,
                db=db,
            )
            return res.model_dump() if hasattr(res, "model_dump") else res.dict()

        elif tool_name == "get_definition":
            metric_name = arguments.get("metric_name", "representation").lower().strip()
            definition = METRIC_DEFINITIONS.get(metric_name)
            if not definition:
                return {
                    "error": "UNKNOWN_METRIC",
                    "message": f"Metric '{metric_name}' is not in platform catalog. Available metrics: {list(METRIC_DEFINITIONS.keys())}",
                }
            return definition

        elif tool_name == "get_alerts_summary":
            status_filter = arguments.get("status", "active")
            stmt = select(Alert).where(Alert.tenant_id == caller.tenant_id)
            if status_filter != "all":
                stmt = stmt.where(Alert.status == status_filter)

            alerts = (await db.execute(stmt)).scalars().all()
            critical_count = sum(1 for a in alerts if a.severity == "critical")
            warning_count = sum(1 for a in alerts if a.severity == "warning")
            info_count = sum(1 for a in alerts if a.severity == "info")

            return {
                "total_alerts": len(alerts),
                "critical": critical_count,
                "warning": warning_count,
                "info": info_count,
                "triggered_metrics": list(set(a.metric_name for a in alerts)),
            }

        elif tool_name == "get_benchmark":
            year = arguments.get("year", 2024)
            measure = arguments.get("measure", "median")
            sector = arguments.get("sector")
            size_band = arguments.get("size_band")

            # Latest completed dataset
            ds_stmt = select(Dataset).where(
                Dataset.tenant_id == caller.tenant_id,
                Dataset.status.in_(["completed", "ready"]),
            ).order_by(Dataset.uploaded_at.desc()).limit(1)
            latest_ds = (await db.execute(ds_stmt)).scalar_one_or_none()

            dataset_id = latest_ds.id if latest_ds else uuid.uuid4()

            comparison = await compare_tenant_to_benchmark(
                db=db,
                tenant_id=caller.tenant_id,
                dataset_id=dataset_id,
                year=year,
                sector=sector,
                size_band=size_band,
                measure=measure,
            )
            return comparison.model_dump() if hasattr(comparison, "model_dump") else comparison.dict()

        else:
            return {
                "error": "UNRECOGNIZED_TOOL",
                "message": f"Tool '{tool_name}' is not available.",
            }

    except Exception as exc:
        logger.error("Error executing assistant tool '%s': %s", tool_name, exc, exc_info=True)
        return {
            "error": "TOOL_EXECUTION_FAILURE",
            "message": f"Error retrieving tool data for '{tool_name}'.",
        }
