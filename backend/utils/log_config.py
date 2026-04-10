"""Logging configuration: console + PostgreSQL (no local files)."""

import logging
import sys
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.db.config import db_config
from backend.db.models import AppLog, Base

_logging_configured = False


class DatabaseLogHandler(logging.Handler):
    """Write application logs into PostgreSQL."""

    def __init__(self, level: int = logging.INFO):
        super().__init__(level=level)
        self._engine = create_engine(
            db_config.get_sync_url(),
            pool_size=db_config.POOL_SIZE,
            max_overflow=db_config.MAX_OVERFLOW,
            pool_pre_ping=db_config.POOL_PRE_PING,
        )
        self._SessionLocal = sessionmaker(bind=self._engine)
        self._ready = False

    def _ensure_table(self) -> None:
        if self._ready:
            return
        # Ensure log table exists even if migrations were not applied.
        Base.metadata.create_all(self._engine, tables=[AppLog.__table__])
        self._ready = True

    def emit(self, record: logging.LogRecord) -> None:
        try:
            self._ensure_table()
            message = self.format(record)
            extra: Dict[str, Any] = {}
            for key in ("task_id", "workflow_path", "workflow_key"):
                if hasattr(record, key):
                    extra[key] = getattr(record, key)

            with self._SessionLocal() as session:
                session.add(AppLog(
                    level=record.levelname,
                    logger=record.name,
                    message=message,
                    module=record.module,
                    func_name=record.funcName,
                    line_no=record.lineno,
                    pathname=record.pathname,
                    extra_json=extra or None,
                    created_at=datetime.utcnow(),
                ))
                session.commit()
        except Exception:
            # Never break app flow due to logging failures.
            self.handleError(record)


def _configure_root_logger(
    level: int,
    format_string: str,
    force: bool,
) -> logging.Logger:
    global _logging_configured
    if _logging_configured and not force:
        return logging.getLogger()

    formatter = logging.Formatter(format_string)
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.handlers.clear()

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)

    db_handler = DatabaseLogHandler(level=level)
    db_handler.setLevel(level)
    db_handler.setFormatter(formatter)
    root_logger.addHandler(db_handler)

    _logging_configured = True
    root_logger.info("Logging configured: console + PostgreSQL")
    return root_logger


def setup_logging(
    log_file: str = "api.log",
    max_bytes: int = 200 * 1024 * 1024,
    backup_count: int = 5,
    level: int = logging.INFO,
    format_string: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    force: bool = False
) -> logging.Logger:
    """Configure logging (kept for API compatibility; ignores file options)."""
    _ = (log_file, max_bytes, backup_count)
    return _configure_root_logger(level=level, format_string=format_string, force=force)


def setup_multi_log_files(
    log_configs: list[dict],
    level: int = logging.INFO,
    format_string: str = "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    force: bool = False
) -> logging.Logger:
    """Configure logging (kept for API compatibility; ignores file options)."""
    _ = log_configs
    return _configure_root_logger(level=level, format_string=format_string, force=force)


def setup_api_logging(max_mb: int = 200, backup_count: int = 5) -> logging.Logger:
    """Configure API logging to console + PostgreSQL."""
    _ = (max_mb, backup_count)
    return _configure_root_logger(
        level=logging.INFO,
        format_string="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        force=False,
    )


def setup_all_logs(max_mb: int = 200, backup_count: int = 5) -> logging.Logger:
    """Configure all logs to console + PostgreSQL."""
    _ = (max_mb, backup_count)
    return _configure_root_logger(
        level=logging.INFO,
        format_string="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        force=False,
    )
