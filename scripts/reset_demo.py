"""
One-command demo environment reset and seed script.
Completely offline-friendly with zero external network or API dependency.

Usage:
    python scripts/reset_demo.py
"""
from __future__ import annotations

import asyncio
import os
import sys
import time

# Ensure backend directory is in sys.path
WORKSPACE_ROOT = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
BACKEND_DIR = os.path.join(WORKSPACE_ROOT, "inclusion-analytics", "backend")

# Change CWD to backend directory so relative paths (like ./inclusion.db) resolve correctly
os.chdir(BACKEND_DIR)

if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)
if WORKSPACE_ROOT not in sys.path:
    sys.path.insert(0, WORKSPACE_ROOT)

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from sqlalchemy import delete, text, update
from app.config import get_settings
from app.database import Base, create_async_engine, async_sessionmaker, AsyncSession
from app.models.user import User
from app.models.tenant import Tenant
from app.models.session import Session
from app.models.consent import Consent
from scripts.seed import seed

settings = get_settings()


async def reset_demo_state() -> None:
    start_time = time.perf_counter()
    print("=" * 70)
    print("INCLUSION ANALYTICS PLATFORM — DEMO ENVIRONMENT RESET")
    print("=" * 70)
    print(f"[*] Environment : {settings.environment}")
    print(f"[*] Database URL: {settings.database_url.split('@')[-1]}")
    print("[*] Clearing stale sessions, lockouts, and re-initializing demo data...")

    # Guard: Strictly prevent demo reset from wiping production databases
    if settings.is_production:
        print("[!] FATAL: Demo reset script is strictly forbidden in PRODUCTION mode!")
        sys.exit(1)

    engine = create_async_engine(settings.async_database_url, echo=False)
    # Ensure schema exists when initializing a fresh SQLite DB (e.g., CI or fresh demo)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        if "sqlite" in settings.database_url:
            await conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS trg_audit_log_no_update
                BEFORE UPDATE ON audit_log
                BEGIN
                    SELECT RAISE(ABORT, 'audit_log is append-only: updates are prohibited');
                END;
            """))
            await conn.execute(text("""
                CREATE TRIGGER IF NOT EXISTS trg_audit_log_no_delete
                BEFORE DELETE ON audit_log
                BEGIN
                    SELECT RAISE(ABORT, 'audit_log is append-only: deletes are prohibited');
                END;
            """))

    session_factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with session_factory() as db:
        # 1. Reset user lockouts and failed login attempts for demo accounts
        try:
            await db.execute(
                update(User)
                .values(failed_login_attempts=0, locked_until=None)
            )
        except Exception:
            pass
        # 2. Revoke active demo sessions to force clean login state
        try:
            await db.execute(delete(Session))
        except Exception:
            pass

        await db.commit()

    await engine.dispose()
    print("[+] Cleared active sessions and reset account lockout counters.")

    # 3. Run seed pipeline
    print("[*] Running idempotent demo dataset seed...")
    await seed()

    elapsed = time.perf_counter() - start_time
    print(f"\n[+] Demo environment successfully reset and seeded in {elapsed:.2f}s!")
    print("=" * 70)
    print("DEMO READY: You can now log into http://localhost:3000 with:")
    print("  • Primary Tenant Admin : admin@demo.com  | Password: DemoAdmin123!")
    print("  • Primary Tenant Viewer: viewer@demo.com | Password: DemoViewer123!")
    print("  • Secondary Tenant     : admin@other.edu | Password: OtherAdmin123!")
    print("=" * 70)


if __name__ == "__main__":
    asyncio.run(reset_demo_state())
