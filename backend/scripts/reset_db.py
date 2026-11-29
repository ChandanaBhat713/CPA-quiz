#!/usr/bin/env python3
"""Reset the SQLite quiz database.

Backs up the existing `quiz.db` into `backups/` with a timestamp,
removes the original file, then imports `app.main` which triggers
SQLAlchemy `Base.metadata.create_all` to recreate tables.

Usage:
    python scripts/reset_db.py
"""
import os
import shutil
import sys
from datetime import datetime, timezone

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, "quiz.db")
BACKUP_DIR = os.path.join(BASE_DIR, "backups")

# Running `python scripts/reset_db.py` puts `scripts/` on sys.path, not the
# backend directory. Add the project root so `app` can be imported reliably.
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)


def ensure_backup_dir():
    os.makedirs(BACKUP_DIR, exist_ok=True)


def backup_db():
    if not os.path.exists(DB_PATH):
        print("No existing quiz.db found — nothing to back up.")
        return None
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dest = os.path.join(BACKUP_DIR, f"quiz.{ts}.db")
    shutil.move(DB_PATH, dest)
    print(f"Backed up {DB_PATH} -> {dest}")
    return dest


def recreate_schema():
    print("Recreating DB schema ...")
    from app.database import Base, engine
    from app.models import models as _models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    print("Schema recreated (tables created if not present).")


def stamp_migrations():
    """Mark the freshly-created schema at the current Alembic head."""
    from alembic import command
    from alembic.config import Config

    config = Config(os.path.join(BASE_DIR, "alembic.ini"))
    config.set_main_option("script_location", os.path.join(BASE_DIR, "alembic"))
    command.stamp(config, "head")
    print("Migration version stamped at head.")


def main():
    ensure_backup_dir()
    backup_db()
    recreate_schema()
    stamp_migrations()
    print("Reset complete. Start the backend with: python -m uvicorn app.main:app --reload --port 8000")


if __name__ == "__main__":
    main()
