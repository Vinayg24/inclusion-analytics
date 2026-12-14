"""
Seed script runner for `python -m app.seeds.seed_data`.
Delegates to scripts/seed.py to guarantee idempotent demo data seeding.
"""
import asyncio
import sys
from scripts.seed import seed

if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.run(seed())

