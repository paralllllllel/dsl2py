"""Database configuration

Loads database settings from config.ini with environment-variable overrides.
"""

import os
import configparser
from pathlib import Path
from urllib.parse import quote_plus


class DatabaseConfig:
    """Database configuration class"""

    def __init__(self):
        """Initialize database configuration from config.ini + environment variables"""
        self._load_config()

    def _load_config(self):
        """Load database configuration from config.ini, then override with env vars."""
        project_root = Path(__file__).resolve().parents[2]
        config_path = project_root / "config.ini"

        # Safe defaults (no secret values in code)
        # Connection settings
        self.HOST = "localhost"
        self.PORT = 5432
        self.NAME = "dsl2py"
        self.USER = "postgres"
        self.PASSWORD = ""
        self.SSLMODE = "disable"

        # Connection pool settings
        self.POOL_SIZE = 5
        self.MAX_OVERFLOW = 10
        self.POOL_PRE_PING = True

        # Workflow store mode: file | postgres | hybrid
        self.WORKFLOW_STORE = "file"

        if config_path.exists():
            config = configparser.ConfigParser()
            config.read(config_path, encoding="utf-8")

            if "database" in config:
                db_section = config["database"]
                self.HOST = db_section.get("host", self.HOST)
                self.PORT = int(db_section.get("port", str(self.PORT)))
                self.NAME = db_section.get("name", self.NAME)
                self.USER = db_section.get("user", self.USER)
                self.PASSWORD = db_section.get("password", self.PASSWORD)
                self.SSLMODE = db_section.get("sslmode", self.SSLMODE)
                self.POOL_SIZE = int(db_section.get("pool_size", str(self.POOL_SIZE)))
                self.MAX_OVERFLOW = int(db_section.get("max_overflow", str(self.MAX_OVERFLOW)))
                self.POOL_PRE_PING = db_section.get("pool_pre_ping", str(self.POOL_PRE_PING)).lower() == "true"
                self.WORKFLOW_STORE = db_section.get("workflow_store", self.WORKFLOW_STORE)

        # Environment variables take precedence
        self.HOST = os.getenv("DB_HOST", self.HOST)
        self.PORT = int(os.getenv("DB_PORT", str(self.PORT)))
        self.NAME = os.getenv("DB_NAME", self.NAME)
        self.USER = os.getenv("DB_USER", self.USER)
        self.PASSWORD = os.getenv("DB_PASSWORD", self.PASSWORD)
        self.SSLMODE = os.getenv("DB_SSLMODE", self.SSLMODE)
        self.POOL_SIZE = int(os.getenv("DB_POOL_SIZE", str(self.POOL_SIZE)))
        self.MAX_OVERFLOW = int(os.getenv("DB_MAX_OVERFLOW", str(self.MAX_OVERFLOW)))
        self.POOL_PRE_PING = os.getenv("DB_POOL_PRE_PING", str(self.POOL_PRE_PING)).lower() == "true"
        self.WORKFLOW_STORE = os.getenv("WORKFLOW_STORE", self.WORKFLOW_STORE)

    @property
    def DATABASE_URL(self) -> str:
        """Get the database connection URL"""
        return self.get_sync_url()

    def get_sync_url(self) -> str:
        """Get synchronous database URL"""
        user = quote_plus(self.USER)
        password = quote_plus(self.PASSWORD) if self.PASSWORD else ""
        auth = f"{user}:{password}" if password else user
        sslmode_query = f"?sslmode={self.SSLMODE}" if self.SSLMODE else ""
        return f"postgresql+psycopg://{auth}@{self.HOST}:{self.PORT}/{self.NAME}{sslmode_query}"

    def is_postgres_enabled(self) -> bool:
        """Check if PostgreSQL store is enabled"""
        return self.WORKFLOW_STORE in ("postgres", "hybrid")

    def is_hybrid_mode(self) -> bool:
        """Check if hybrid mode is enabled"""
        return self.WORKFLOW_STORE == "hybrid"


# Singleton instance
db_config = DatabaseConfig()
