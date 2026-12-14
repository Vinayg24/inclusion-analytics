#!/usr/bin/env python3
"""Mirror of inclusion-analytics/scripts/load_uk_gpg.py"""
from pathlib import Path
import sys

target = Path(__file__).resolve().parent.parent / "inclusion-analytics" / "scripts" / "load_uk_gpg.py"
if not target.exists():
    target = Path(__file__).resolve().parent / "load_uk_gpg.py"

if target.exists():
    import runpy
    runpy.run_path(str(target), run_name="__main__")
else:
    raise FileNotFoundError(f"Cannot find load_uk_gpg.py at {target}")


