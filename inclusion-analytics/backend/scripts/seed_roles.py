"""
Seed script: creates default admin and viewer roles and a first admin user.
Run after `alembic upgrade head`:

    docker-compose exec backend python scripts/seed_roles.py
"""
from __future__ import annotations

import asyncio
import os
import sys
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.future import select
from passlib.context import CryptContext

from app.models.role import Role
from app.models.tenant import Tenant
from app.models.user import User

DATABASE_URL = os.environ["DATABASE_URL"]
ADMIN_EMAIL = os.environ.get("FIRST_ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.environ.get("FIRST_ADMIN_PASSWORD", "changeme")

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def seed() -> None:
    engine = create_async_engine(DATABASE_URL, echo=True)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with factory() as session:
        # Upsert roles
        roles_data = [
            {
                "name": "admin",
                "permissions": {
                    "can_upload": True,
                    "can_view_analytics": True,
                    "can_manage_users": True,
                    "can_view_shap": True,
                },
            },
            {
                "name": "viewer",
                "permissions": {
                    "can_upload": False,
                    "can_view_analytics": True,
                    "can_manage_users": False,
                    "can_view_shap": False,
                },
            },
        ]
        role_map: dict[str, Role] = {}
        for rd in roles_data:
            result = await session.execute(select(Role).where(Role.name == rd["name"]))
            role = result.scalar_one_or_none()
            if role is None:
                role = Role(id=uuid.uuid4(), name=rd["name"], permissions=rd["permissions"])
                session.add(role)
                print(f"Created role: {role.name}")
            role_map[rd["name"]] = role

        await session.flush()

        # Create system tenant
        result = await session.execute(select(Tenant).where(Tenant.domain == "system.internal"))
        tenant = result.scalar_one_or_none()
        if tenant is None:
            tenant = Tenant(id=uuid.uuid4(), name="System", domain="system.internal")
            session.add(tenant)
            await session.flush()
            print(f"Created system tenant: {tenant.id}")

        # Create first admin user
        result = await session.execute(select(User).where(User.email == ADMIN_EMAIL))
        admin = result.scalar_one_or_none()
        if admin is None:
            admin = User(
                id=uuid.uuid4(),
                email=ADMIN_EMAIL,
                password_hash=pwd_ctx.hash(ADMIN_PASSWORD),
                role_id=role_map["admin"].id,
                tenant_id=tenant.id,
                is_active=True,
            )
            session.add(admin)
            print(f"Created admin user: {admin.email}")

        await session.commit()
        print("Seed complete.")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())

