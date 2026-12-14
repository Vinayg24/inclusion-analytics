"""
Integration tests for authentication, RBAC, tenant onboarding, and tenant isolation.
"""
from __future__ import annotations

import uuid
from httpx import AsyncClient
import pytest


def _make_domain() -> str:
    """Generate a unique domain for isolated test runs."""
    return f"org-{uuid.uuid4().hex[:8]}.edu"


def _make_email(prefix: str = "user") -> str:
    """Generate a unique email address."""
    return f"{prefix}-{uuid.uuid4().hex[:8]}@example.com"


@pytest.mark.asyncio
async def test_onboard_tenant_success(async_client: AsyncClient) -> None:
    """POST /tenants successfully creates a tenant and initial admin user."""
    domain = _make_domain()
    email = _make_email("admin")
    payload = {
        "name": "State University",
        "domain": domain,
        "admin_email": email,
        "admin_password": "StrongPassword123!",
    }

    response = await async_client.post("/tenants", json=payload)
    assert response.status_code == 201, response.text
    data = response.json()

    assert "tenant" in data
    assert "admin_user" in data
    assert data["tenant"]["name"] == "State University"
    assert data["tenant"]["domain"] == domain
    assert data["admin_user"]["email"] == email
    assert data["admin_user"]["role"] == "admin"
    assert data["admin_user"]["is_active"] is True
    assert "password" not in response.text.lower() or "password_hash" not in data["admin_user"]


@pytest.mark.asyncio
async def test_onboard_duplicate_domain_rejected(async_client: AsyncClient) -> None:
    """POST /tenants with an already registered domain returns 409 Conflict."""
    domain = _make_domain()
    payload = {
        "name": "First Institution",
        "domain": domain,
        "admin_email": _make_email("first"),
        "admin_password": "StrongPassword123!",
    }
    res1 = await async_client.post("/tenants", json=payload)
    assert res1.status_code == 201

    payload2 = {
        "name": "Second Institution",
        "domain": domain,  # duplicate domain
        "admin_email": _make_email("second"),
        "admin_password": "StrongPassword123!",
    }
    res2 = await async_client.post("/tenants", json=payload2)
    assert res2.status_code == 409
    assert "already exists" in res2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_duplicate_email_rejected(async_client: AsyncClient) -> None:
    """Registering or onboarding with an already registered email returns 409 Conflict."""
    shared_email = _make_email("dupe")
    payload1 = {
        "name": "University A",
        "domain": _make_domain(),
        "admin_email": shared_email,
        "admin_password": "StrongPassword123!",
    }
    res1 = await async_client.post("/tenants", json=payload1)
    assert res1.status_code == 201

    payload2 = {
        "name": "University B",
        "domain": _make_domain(),
        "admin_email": shared_email,  # duplicate email
        "admin_password": "StrongPassword123!",
    }
    res2 = await async_client.post("/tenants", json=payload2)
    assert res2.status_code == 409
    assert "already exists" in res2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_login_success(async_client: AsyncClient) -> None:
    """POST /auth/login returns valid access and refresh tokens for correct credentials."""
    email = _make_email("prof")
    password = "CorrectPassword123!"

    # Onboard
    await async_client.post(
        "/tenants",
        json={
            "name": "Tech Institute",
            "domain": _make_domain(),
            "admin_email": email,
            "admin_password": password,
        },
    )

    # Login
    login_res = await async_client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200, login_res.text
    body = login_res.json()

    assert "access_token" in body
    assert "refresh_token" in body
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 900


@pytest.mark.asyncio
async def test_login_failure_generic_error(async_client: AsyncClient) -> None:
    """POST /auth/login returns generic 401 on bad password and non-existent user."""
    email = _make_email("user")
    password = "CorrectPassword123!"

    # Onboard
    await async_client.post(
        "/tenants",
        json={
            "name": "College of Science",
            "domain": _make_domain(),
            "admin_email": email,
            "admin_password": password,
        },
    )

    # 1. Bad password
    bad_pw_res = await async_client.post(
        "/auth/login",
        json={"email": email, "password": "WrongPassword999!"},
    )
    assert bad_pw_res.status_code == 401
    assert bad_pw_res.json()["detail"] == "Invalid credentials"

    # 2. Non-existent email
    bad_email_res = await async_client.post(
        "/auth/login",
        json={"email": "nobody@nowhere.com", "password": password},
    )
    assert bad_email_res.status_code == 401
    assert bad_email_res.json()["detail"] == "Invalid credentials"


@pytest.mark.asyncio
async def test_protected_endpoint_without_token(async_client: AsyncClient) -> None:
    """Protected endpoints reject unauthenticated requests with 401 or 403."""
    res = await async_client.get("/auth/me")
    assert res.status_code in (401, 403)


@pytest.mark.asyncio
async def test_me_returns_authenticated_user(async_client: AsyncClient) -> None:
    """GET /auth/me returns the profile of the token owner."""
    email = _make_email("dean")
    password = "DeanPassword123!"

    await async_client.post(
        "/tenants",
        json={
            "name": "Faculty Board",
            "domain": _make_domain(),
            "admin_email": email,
            "admin_password": password,
        },
    )

    login_res = await async_client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    token = login_res.json()["access_token"]

    me_res = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me_res.status_code == 200
    user_data = me_res.json()
    assert user_data["email"] == email
    assert user_data["role"] == "admin"


@pytest.mark.asyncio
async def test_viewer_gets_403_on_admin_endpoint(async_client: AsyncClient) -> None:
    """Users with 'viewer' role receive 403 Forbidden when accessing admin endpoints."""
    admin_email = _make_email("admin")
    admin_pw = "AdminPass123!"

    # 1. Onboard as Admin
    await async_client.post(
        "/tenants",
        json={
            "name": "Research Org",
            "domain": _make_domain(),
            "admin_email": admin_email,
            "admin_password": admin_pw,
        },
    )

    admin_login = await async_client.post(
        "/auth/login",
        json={"email": admin_email, "password": admin_pw},
    )
    admin_token = admin_login.json()["access_token"]

    # 2. Admin invites a viewer
    viewer_email = _make_email("viewer")
    viewer_pw = "ViewerPass123!"
    invite_res = await async_client.post(
        "/auth/invite",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={
            "email": viewer_email,
            "role": "viewer",
            "password": viewer_pw,
        },
    )
    assert invite_res.status_code == 201
    assert invite_res.json()["role"] == "viewer"

    # 3. Viewer logs in
    viewer_login = await async_client.post(
        "/auth/login",
        json={"email": viewer_email, "password": viewer_pw},
    )
    viewer_token = viewer_login.json()["access_token"]

    # 4. Viewer attempts to invite another user -> must be rejected with 403
    unauthorized_res = await async_client.post(
        "/auth/invite",
        headers={"Authorization": f"Bearer {viewer_token}"},
        json={
            "email": _make_email("subviewer"),
            "role": "viewer",
            "password": "SomePassword123!",
        },
    )
    assert unauthorized_res.status_code == 403
    assert "permission" in unauthorized_res.json()["detail"].lower() or "role" in unauthorized_res.json()["detail"].lower() or "forbidden" in unauthorized_res.text.lower()


@pytest.mark.asyncio
async def test_refresh_and_logout_flow(async_client: AsyncClient) -> None:
    """Test full refresh token rotation and revocation via logout."""
    email = _make_email("rotate")
    password = "RotatePassword123!"

    await async_client.post(
        "/tenants",
        json={
            "name": "Rotation Lab",
            "domain": _make_domain(),
            "admin_email": email,
            "admin_password": password,
        },
    )

    login_res = await async_client.post(
        "/auth/login",
        json={"email": email, "password": password},
    )
    tokens1 = login_res.json()
    refresh_1 = tokens1["refresh_token"]

    # 1. Rotate refresh token
    refresh_res1 = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_1},
    )
    assert refresh_res1.status_code == 200
    tokens2 = refresh_res1.json()
    refresh_2 = tokens2["refresh_token"]
    assert refresh_2 != refresh_1

    # 2. Re-using old refresh token must be rejected (single-use rotation)
    reused_res = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_1},
    )
    assert reused_res.status_code == 401

    # 3. Logout with active refresh token
    logout_res = await async_client.post(
        "/auth/logout",
        headers={"Authorization": f"Bearer {tokens2['access_token']}"},
        json={"refresh_token": refresh_2},
    )
    assert logout_res.status_code == 200

    # 4. Using revoked refresh token must be rejected
    revoked_res = await async_client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_2},
    )
    assert revoked_res.status_code == 401


@pytest.mark.asyncio
async def test_tenant_isolation(async_client: AsyncClient) -> None:
    """Users belonging to Tenant A and Tenant B are strictly partitioned by tenant_id."""
    # Tenant A
    res_a = await async_client.post(
        "/tenants",
        json={
            "name": "Institution Alpha",
            "domain": _make_domain(),
            "admin_email": _make_email("admin-a"),
            "admin_password": "AlphaPassword123!",
        },
    )
    tenant_a_id = res_a.json()["tenant"]["id"]
    admin_a_email = res_a.json()["admin_user"]["email"]

    # Tenant B
    res_b = await async_client.post(
        "/tenants",
        json={
            "name": "Institution Beta",
            "domain": _make_domain(),
            "admin_email": _make_email("admin-b"),
            "admin_password": "BetaPassword123!",
        },
    )
    tenant_b_id = res_b.json()["tenant"]["id"]
    admin_b_email = res_b.json()["admin_user"]["email"]

    # IDs must be different
    assert tenant_a_id != tenant_b_id

    # Login as Admin A
    login_a = await async_client.post(
        "/auth/login",
        json={"email": admin_a_email, "password": "AlphaPassword123!"},
    )
    token_a = login_a.json()["access_token"]

    # Login as Admin B
    login_b = await async_client.post(
        "/auth/login",
        json={"email": admin_b_email, "password": "BetaPassword123!"},
    )
    token_b = login_b.json()["access_token"]

    # Verify Admin A's session is bound to Tenant A
    me_a = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token_a}"},
    )
    assert me_a.json()["tenant_id"] == tenant_a_id

    # Verify Admin B's session is bound to Tenant B
    me_b = await async_client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token_b}"},
    )
    assert me_b.json()["tenant_id"] == tenant_b_id

    # Admin A invites a colleague -> user is created automatically under Tenant A
    colleague_email = _make_email("colleague-a")
    invite_res = await async_client.post(
        "/auth/invite",
        headers={"Authorization": f"Bearer {token_a}"},
        json={
            "email": colleague_email,
            "role": "viewer",
            "password": "ColleaguePass123!",
        },
    )
    assert invite_res.status_code == 201
    assert invite_res.json()["tenant_id"] == tenant_a_id



@pytest.mark.asyncio
async def test_get_and_put_tenant_me(async_client: AsyncClient) -> None:
    """GET and PUT /tenants/me retrieve and update institution profile with RBAC."""
    admin_email = _make_email("admin-tenant-me")
    domain = _make_domain()
    password = "AdminTenantPass123!"

    # 1. Onboard tenant
    onboard_res = await async_client.post(
        "/tenants",
        json={
            "name": "Original University",
            "domain": domain,
            "admin_email": admin_email,
            "admin_password": password,
        },
    )
    assert onboard_res.status_code == 201
    tenant_id = onboard_res.json()["tenant"]["id"]

    # 2. Login as admin
    login_res = await async_client.post(
        "/auth/login",
        json={"email": admin_email, "password": password},
    )
    assert login_res.status_code == 200
    admin_token = login_res.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 3. GET /tenants/me
    get_res = await async_client.get("/tenants/me", headers=admin_headers)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == tenant_id
    assert get_res.json()["name"] == "Original University"
    assert get_res.json()["domain"] == domain

    # 4. PUT /tenants/me (update name and domain)
    new_domain = _make_domain()
    put_res = await async_client.put(
        "/tenants/me",
        headers=admin_headers,
        json={"name": "Renamed State University", "domain": new_domain},
    )
    assert put_res.status_code == 200
    assert put_res.json()["name"] == "Renamed State University"
    assert put_res.json()["domain"] == new_domain

    # 5. Invite a viewer to test viewer cannot PUT /tenants/me
    viewer_email = _make_email("viewer-tenant-me")
    invite_res = await async_client.post(
        "/auth/invite",
        headers=admin_headers,
        json={"email": viewer_email, "role": "viewer", "password": "ViewerPass123!"},
    )
    assert invite_res.status_code == 201

    viewer_login = await async_client.post(
        "/auth/login",
        json={"email": viewer_email, "password": "ViewerPass123!"},
    )
    viewer_token = viewer_login.json()["access_token"]
    viewer_headers = {"Authorization": f"Bearer {viewer_token}"}

    # Viewer can GET /tenants/me
    v_get_res = await async_client.get("/tenants/me", headers=viewer_headers)
    assert v_get_res.status_code == 200
    assert v_get_res.json()["name"] == "Renamed State University"

    # Viewer CANNOT PUT /tenants/me (403 Forbidden)
    v_put_res = await async_client.put(
        "/tenants/me",
        headers=viewer_headers,
        json={"name": "Hacked Name"},
    )
    assert v_put_res.status_code == 403
