#!/usr/bin/env python
"""Load the candidate order of battle into the configured database.

Usage:
  DATABASE_URL=sqlite:///./samar_dev.db python scripts/seed_order_of_battle.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from samar.db.connection import SessionLocal
from samar.db.seed import load_order_of_battle

if __name__ == "__main__":
    db = SessionLocal()
    try:
        print(load_order_of_battle(db))
    finally:
        db.close()
