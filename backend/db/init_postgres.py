"""Initialize PostgreSQL database and tables with Python.

Usage:
    venv/bin/python db/init_postgres.py
"""

from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import quote_plus

import psycopg
from sqlalchemy import create_engine, inspect, text

# Ensure project root is importable when running as a script.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from backend.db.config import DatabaseConfig
from backend.db.models import Base


def _quote_ident(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def _admin_conn_url(cfg: DatabaseConfig) -> str:
    user = quote_plus(cfg.USER)
    password = quote_plus(cfg.PASSWORD) if cfg.PASSWORD else ""
    auth = f"{user}:{password}" if password else user
    sslmode_query = f"?sslmode={cfg.SSLMODE}" if cfg.SSLMODE else ""
    return f"postgresql://{auth}@{cfg.HOST}:{cfg.PORT}/postgres{sslmode_query}"


def ensure_database_exists(cfg: DatabaseConfig) -> None:
    """Create target database when it does not exist."""
    admin_url = _admin_conn_url(cfg)
    with psycopg.connect(admin_url, autocommit=True) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (cfg.NAME,))
            exists = cur.fetchone() is not None
            if exists:
                print(f"[OK] Database exists: {cfg.NAME}")
                return

            cur.execute(f"CREATE DATABASE {_quote_ident(cfg.NAME)}")
            print(f"[OK] Database created: {cfg.NAME}")


def create_tables(cfg: DatabaseConfig) -> None:
    """Create all SQLAlchemy tables in target database."""
    engine = create_engine(cfg.get_sync_url(), future=True)
    with engine.begin() as conn:
        try:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS pgcrypto"))
            print("[OK] Extension ensured: pgcrypto")
        except Exception as exc:
            print(f"[WARN] Could not create extension pgcrypto: {exc}")

    Base.metadata.create_all(engine)

    inspector = inspect(engine)
    table_names = sorted(inspector.get_table_names())
    print(f"[OK] Tables ready ({len(table_names)}): {', '.join(table_names)}")


def main() -> int:
    cfg = DatabaseConfig()
    print(f"[INFO] Target PostgreSQL: {cfg.HOST}:{cfg.PORT}/{cfg.NAME}")
    print(f"[INFO] Workflow store mode: {cfg.WORKFLOW_STORE}")

    try:
        ensure_database_exists(cfg)
        create_tables(cfg)
    except Exception as exc:
        print(f"[ERROR] Initialization failed: {exc}")
        return 1

    print("[DONE] PostgreSQL initialization complete.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
