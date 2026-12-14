import asyncio
from app.database import async_session
from app.models.user import User
from app.models.tenant import Tenant
from sqlalchemy import select

async def main():
    async with async_session() as s:
        users = (await s.execute(select(User))).scalars().all()
        for u in users:
            print(f"USER: {u.id} | {u.email} | tenant={u.tenant_id} | role={u.role_id}")
        tenants = (await s.execute(select(Tenant))).scalars().all()
        for t in tenants:
            print(f"TENANT: {t.id} | {t.name} | {t.domain}")

if __name__ == "__main__":
    asyncio.run(main())

