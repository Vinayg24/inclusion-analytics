"""
Test script to verify demo logins across two tenants and /health endpoint status.
"""
import asyncio
import os
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent / "inclusion-analytics" / "backend"
sys.path.insert(0, str(backend_dir))

# Ensure proactor loop on windows
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from httpx import AsyncClient, ASGITransport
from app.main import app

async def main():
    print("=" * 70)
    print("TESTING /health ENDPOINT & DEMO LOGINS")
    print("=" * 70)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        # 1. Test /health
        print("\n[1] Testing GET /health...")
        r_health = await client.get("/health")
        print(f"Status: {r_health.status_code}")
        health_data = r_health.json()
        print(f"Health Response: {health_data}")
        assert r_health.status_code == 200, "Health check failed"
        assert "services" in health_data or "ml_model" in health_data, "Missing services or ml_model in health data"

        # 2. Test Demo University Admin login
        print("\n[2] Testing Demo University Admin login (admin@demo.com)...")
        r_admin = await client.post(
            "/auth/login",
            json={"email": "admin@demo.com", "password": "DemoAdmin123!"}
        )
        print(f"Status: {r_admin.status_code}")
        assert r_admin.status_code == 200, f"Admin login failed: {r_admin.text}"
        admin_data = r_admin.json()
        assert "access_token" in admin_data, "access_token missing"
        admin_token = admin_data["access_token"]
        
        # Verify /auth/me
        r_me_admin = await client.get("/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
        assert r_me_admin.status_code == 200
        admin_user = r_me_admin.json()
        print(f"Admin User: {admin_user.get('email')}, Role: {admin_user.get('role')}, Tenant: {admin_user.get('tenant_id')}")
        assert admin_user.get("role") == "admin"
        assert admin_user.get("email") == "admin@demo.com"

        # 3. Test Demo University Viewer login
        print("\n[3] Testing Demo University Viewer login (viewer@demo.com)...")
        r_viewer = await client.post(
            "/auth/login",
            json={"email": "viewer@demo.com", "password": "DemoViewer123!"}
        )
        print(f"Status: {r_viewer.status_code}")
        assert r_viewer.status_code == 200, f"Viewer login failed: {r_viewer.text}"
        viewer_token = r_viewer.json()["access_token"]
        
        r_me_viewer = await client.get("/auth/me", headers={"Authorization": f"Bearer {viewer_token}"})
        assert r_me_viewer.status_code == 200
        viewer_user = r_me_viewer.json()
        print(f"Viewer User: {viewer_user.get('email')}, Role: {viewer_user.get('role')}, Tenant: {viewer_user.get('tenant_id')}")
        assert viewer_user.get("role") == "viewer"
        assert viewer_user.get("tenant_id") == admin_user.get("tenant_id")

        # 4. Test Other Institute Admin login (Tenant 2)
        print("\n[4] Testing Other Institute Admin login (admin@other.edu)...")
        r_other = await client.post(
            "/auth/login",
            json={"email": "admin@other.edu", "password": "OtherAdmin123!"}
        )
        print(f"Status: {r_other.status_code}")
        assert r_other.status_code == 200, f"Other Admin login failed: {r_other.text}"
        other_token = r_other.json()["access_token"]

        r_me_other = await client.get("/auth/me", headers={"Authorization": f"Bearer {other_token}"})
        assert r_me_other.status_code == 200
        other_user = r_me_other.json()
        print(f"Other Admin User: {other_user.get('email')}, Role: {other_user.get('role')}, Tenant: {other_user.get('tenant_id')}")
        assert other_user.get("role") == "admin"
        assert other_user.get("tenant_id") != admin_user.get("tenant_id"), "Tenant isolation violation!"

    print("\n" + "=" * 70)
    print("ALL STEP 1 HEALTH & LOGIN CHECKS PASSED EMPIRICALLY!")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(main())
