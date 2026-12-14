"""
Privacy, Consent, and Data Control Router.

Exposes endpoints for:
- Pre-upload consent tracking
- Institutional privacy and retention settings
- Safe institutional data exports (ZIP)
- Dataset deletion and employee erasure
- Cooling-off institutional account deletion
- Retention purge execution
"""
from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import Response as RawResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.limiter import limiter
from app.dependencies import get_db
from app.middleware.jwt_auth import get_current_user
from app.middleware.rbac import require_admin
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.privacy import (
    ConsentAcceptRequest,
    ConsentHistoryItem,
    ConsentHistoryResponse,
    ConsentStatusResponse,
    InstitutionDeletionRequest,
    InstitutionDeletionResponse,
    PrivacySettingsResponse,
    PrivacySettingsUpdateRequest,
    RetentionPurgeResponse,
)
from app.services.privacy_service import (
    ACTIVE_CONSENT_VERSION,
    cancel_institution_deletion,
    check_user_consent,
    erase_employee_record,
    execute_retention_purge,
    generate_privacy_export_bundle,
    get_consent_history,
    get_tenant_privacy_settings,
    purge_dataset_record,
    record_user_consent,
    schedule_institution_deletion,
    update_tenant_privacy_settings,
)

router = APIRouter(prefix="/privacy", tags=["privacy"])


def _get_client_ip(request: Request) -> Optional[str]:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


@router.get(
    "/consent",
    response_model=ConsentStatusResponse,
    summary="Check compliance consent status",
)
async def get_consent_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ConsentStatusResponse:
    """Return whether the caller's tenant has accepted the current consent notice version."""
    status_dict = await check_user_consent(
        tenant_id=current_user.tenant_id,
        user_id=current_user.id,
        db=db,
    )
    return ConsentStatusResponse(**status_dict)


@router.post(
    "/consent",
    response_model=dict,
    summary="Accept pre-upload compliance consent (Admin only)",
)
async def accept_consent(
    payload: ConsentAcceptRequest,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Record acceptance of the pre-upload data authority and de-identification consent."""
    client_ip = _get_client_ip(request)
    consent = await record_user_consent(
        tenant_id=admin_user.tenant_id,
        user=admin_user,
        version=payload.version,
        authority_confirmed=payload.authority_confirmed,
        deidentification_confirmed=payload.deidentification_confirmed,
        ip_address=client_ip,
        db=db,
    )
    return {
        "status": "recorded",
        "version": consent.version,
        "accepted_at": consent.accepted_at.isoformat(),
    }


@router.get(
    "/settings",
    response_model=PrivacySettingsResponse,
    summary="Get tenant privacy & retention settings (Admin only)",
)
async def get_privacy_settings(
    admin_user: User = Depends(require_admin),
) -> PrivacySettingsResponse:
    """Return privacy controls, retention limits, and deletion status for current tenant."""
    settings_dict = get_tenant_privacy_settings(admin_user.tenant)
    return PrivacySettingsResponse(**settings_dict)


@router.put(
    "/settings",
    response_model=dict,
    summary="Update tenant privacy & retention settings (Admin only)",
)
async def update_privacy_settings(
    payload: PrivacySettingsUpdateRequest,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Update retention window and explanation toggles. Suppression threshold is immutable."""
    client_ip = _get_client_ip(request)
    updated = await update_tenant_privacy_settings(
        tenant=admin_user.tenant,
        user=admin_user,
        updates=payload.model_dump(exclude_unset=True),
        ip_address=client_ip,
        db=db,
    )
    return {"status": "updated", "settings": updated}


@router.get(
    "/consents/history",
    response_model=ConsentHistoryResponse,
    summary="Get historical consent records (Admin only)",
)
async def list_consent_history(
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> ConsentHistoryResponse:
    """Return immutable history of all accepted consents for the tenant."""
    consents = await get_consent_history(tenant_id=admin_user.tenant_id, db=db)
    items = [
        ConsentHistoryItem(
            id=c.id,
            user_email=c.user.email if c.user else None,
            version=c.version,
            text_hash=c.text_hash,
            accepted_at=c.accepted_at,
            ip_address=c.ip_address,
        )
        for c in consents
    ]
    return ConsentHistoryResponse(items=items)


@router.post(
    "/export",
    summary="Export institutional data bundle (ZIP) (Admin only)",
)
@limiter.limit("5/hour")
async def export_privacy_bundle(
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """
    Generate an institutional data export bundle as a downloadable ZIP archive.
    Strictly excludes individual-level predictions and explanations.
    """
    client_ip = _get_client_ip(request)
    zip_bytes = await generate_privacy_export_bundle(
        tenant=admin_user.tenant,
        user=admin_user,
        ip_address=client_ip,
        db=db,
    )
    filename = f"institution_data_bundle_{admin_user.tenant.id}.zip"
    return RawResponse(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.delete(
    "/datasets/{dataset_id}",
    response_model=dict,
    summary="Permanently delete a dataset and derived records (Admin only)",
)
async def delete_dataset(
    dataset_id: uuid.UUID,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Permanently delete a dataset and associated employees, predictions, and alerts."""
    client_ip = _get_client_ip(request)
    removed_count = await purge_dataset_record(
        tenant_id=admin_user.tenant_id,
        dataset_id=dataset_id,
        user=admin_user,
        ip_address=client_ip,
        db=db,
    )
    return {
        "status": "deleted",
        "dataset_id": str(dataset_id),
        "records_removed": removed_count,
        "message": "Dataset and derived records successfully removed",
    }


@router.delete(
    "/employees/{employee_ref}",
    response_model=dict,
    summary="Erase an individual employee record (Admin only)",
)
async def erase_employee(
    employee_ref: str,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Erase employee demographic record, predictions, and explanations."""
    client_ip = _get_client_ip(request)
    await erase_employee_record(
        tenant_id=admin_user.tenant_id,
        employee_ref=employee_ref,
        user=admin_user,
        ip_address=client_ip,
        db=db,
    )
    return {
        "status": "erased",
        "employee_ref": employee_ref,
        "message": "Employee record, predictions, and explanations permanently erased",
    }


@router.post(
    "/institution/request-deletion",
    response_model=InstitutionDeletionResponse,
    summary="Request institutional deletion with 7-day cooling off (Admin only)",
)
async def request_institution_deletion(
    payload: InstitutionDeletionRequest,
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> InstitutionDeletionResponse:
    """Initiate a 7-day cooling-off period before full institutional purge."""
    client_ip = _get_client_ip(request)
    res_dict = await schedule_institution_deletion(
        tenant=admin_user.tenant,
        confirmation_name=payload.confirm_institution_name,
        user=admin_user,
        ip_address=client_ip,
        db=db,
    )
    return InstitutionDeletionResponse(**res_dict)


@router.post(
    "/institution/cancel-deletion",
    response_model=dict,
    summary="Cancel pending institutional deletion (Admin only)",
)
async def cancel_institution_deletion_endpoint(
    request: Request,
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> dict:
    """Cancel pending institutional deletion during the 7-day cooling-off window."""
    client_ip = _get_client_ip(request)
    return await cancel_institution_deletion(
        tenant=admin_user.tenant,
        user=admin_user,
        ip_address=client_ip,
        db=db,
    )


@router.post(
    "/retention/purge",
    response_model=RetentionPurgeResponse,
    summary="Execute automated data retention purge (Admin only)",
)
async def trigger_retention_purge(
    dry_run: bool = Query(False, description="Simulate purge without deleting rows"),
    admin_user: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
) -> RetentionPurgeResponse:
    """Purge datasets and raw rows older than configured data retention months."""
    result_dict = await execute_retention_purge(
        tenant_id=admin_user.tenant_id,
        dry_run=dry_run,
        db=db,
    )
    return RetentionPurgeResponse(**result_dict)

