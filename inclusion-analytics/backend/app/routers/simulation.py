"""
Workforce Representation Scenario Simulation API router.
Provides POST /simulate with caching, rate limiting, and capability gating.
"""
from __future__ import annotations

import hashlib
import json
import logging
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.core.cache import get_metrics_cache, set_metrics_cache
from app.core.limiter import limiter
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.models.user import User
from app.schemas.simulation import SimulationRequest, SimulationResponse
from app.services.simulation_service import (
    run_scenario_simulation,
    SimulationCapabilityGatedError,
)
from app.services.audit_service import log_audit_event

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter(tags=["simulation"])


@router.post(
    "/simulate",
    response_model=SimulationResponse,
    status_code=status.HTTP_200_OK,
    summary="Run workforce representation scenario simulation",
    description="Projects workforce representation across job levels under adjustable promotion, attrition, and hiring assumptions using Monte Carlo uncertainty bands.",
)
@limiter.limit("30/minute")
async def simulate_scenario(
    http_request: Request,
    request: SimulationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> SimulationResponse:
    # 1. Check Cache
    cache_params = {
        "dataset_id": str(request.dataset_id) if request.dataset_id else "latest",
        "dimension": request.dimension,
        "focal_group": request.focal_group,
        "reference_group": request.reference_group or "auto",
        "years": request.years,
        "n_simulations": request.n_simulations,
        "seed": request.seed or 42,
        "promo": request.promotion_gap_reduction_pct,
        "att": request.attrition_delta_pct,
        "hire": request.target_hiring_pct if request.target_hiring_pct is not None else "auto",
    }
    param_hash = hashlib.sha256(json.dumps(cache_params, sort_keys=True).encode("utf-8")).hexdigest()[:16]
    cache_key = f"simulation:{current_user.tenant_id}:{param_hash}"

    cached_data = await get_metrics_cache(cache_key)
    if cached_data:
        logger.debug("Simulation cache hit for tenant %s (key %s)", current_user.tenant_id, cache_key)
        return SimulationResponse(**cached_data)

    # 2. Execute Simulation
    try:
        response = await run_scenario_simulation(
            db=db,
            tenant_id=current_user.tenant_id,
            request=request,
        )
    except SimulationCapabilityGatedError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        logger.exception("Unexpected error during scenario simulation: %s", e)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Scenario simulation failed due to an unexpected calculation error.",
        )

    # 3. Cache Result (600s TTL)
    try:
        response_dict = response.model_dump()
        await set_metrics_cache(cache_key, response_dict, ttl_seconds=600)
    except Exception as e:
        logger.warning("Failed to cache simulation response: %s", e)

    # 4. Audit Log
    try:
        await log_audit_event(
            db=db,
            user_id=current_user.id,
            tenant_id=current_user.tenant_id,
            action="SIMULATION_EXECUTED",
            resource="simulation",
            details={
                "dimension": request.dimension,
                "focal_group": request.focal_group,
                "years": request.years,
                "promotion_gap_reduction_pct": request.promotion_gap_reduction_pct,
                "attrition_delta_pct": request.attrition_delta_pct,
                "target_hiring_pct": request.target_hiring_pct,
            },
        )
        await db.commit()
    except Exception as e:
        logger.warning("Failed to record simulation audit log: %s", e)

    return response

