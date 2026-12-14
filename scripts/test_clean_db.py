import os
import sys
from pathlib import Path

backend_dir = Path(__file__).resolve().parent.parent / "inclusion-analytics" / "backend"
sys.path.insert(0, str(backend_dir))

db_file = backend_dir / "fresh_clean.db"
if db_file.exists():
    db_file.unlink()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{db_file.as_posix()}"

from alembic import command
from alembic.config import Config

cfg = Config(str(backend_dir / "alembic.ini"))
cfg.set_main_option("script_location", str(backend_dir / "alembic"))

print("[1] Running alembic upgrade head on fresh DB...")
command.upgrade(cfg, "head")
print("[1] SUCCESS: Fresh DB upgraded to head.")

print("[2] Running alembic downgrade base...")
command.downgrade(cfg, "base")
print("[2] SUCCESS: Downgraded to base.")

print("[3] Running alembic upgrade head again (roundtrip)...")
command.upgrade(cfg, "head")
print("[3] SUCCESS: Roundtrip upgrade completed.")

# Clean up
if db_file.exists():
    db_file.unlink()
print("[4] CLEANUP: Temporary database removed.")

