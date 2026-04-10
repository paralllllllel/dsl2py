"""Repository layer for workflow storage

Provides a unified interface for workflow storage with pluggable backends:
- FileRepository: File-based storage (existing behavior)
- PostgresRepository: PostgreSQL storage (new)
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

__all__ = [
    "WorkflowRepository",
    "WorkflowListItem",
    "WorkflowDetail",
    "FileRepository",
    "PostgresRepository",
    "get_repository",
]


@dataclass
class WorkflowListItem:
    """Workflow list item (summary info)"""
    workflow_key: str
    name: str
    path: Optional[str] = None  # Only for file-based
    directory: Optional[str] = None
    modified: Optional[float] = None


@dataclass
class WorkflowDetail:
    """Workflow detail (full info)"""
    workflow_key: str
    name: str
    path: Optional[str]
    dsl: Dict[str, Any]
    layout: Optional[Dict[str, Any]] = None
    version_no: Optional[int] = None
    change_summary: Optional[str] = None


class WorkflowRepository(ABC):
    """Abstract base class for workflow storage"""

    @abstractmethod
    def list_workflows(self) -> List[WorkflowListItem]:
        """List all available workflows"""
        pass

    @abstractmethod
    def get_workflow(self, workflow_key: str) -> Optional[WorkflowDetail]:
        """Get a workflow by its key"""
        pass

    @abstractmethod
    def save_workflow(
        self,
        workflow_key: str,
        name: str,
        dsl: Dict[str, Any],
        layout: Optional[Dict[str, Any]] = None,
        change_summary: str = "Manual save",
        change_source: str = "manual",
        created_by: Optional[str] = None,
    ) -> WorkflowDetail:
        """Save a workflow (create or update)"""
        pass

    @abstractmethod
    def get_version_history(self, workflow_key: str) -> List[Dict[str, Any]]:
        """Get version history for a workflow"""
        pass

    @abstractmethod
    def rollback_to_version(self, workflow_key: str, version_no: int) -> WorkflowDetail:
        """Rollback to a specific version"""
        pass

    @abstractmethod
    def delete_workflow(self, workflow_key: str) -> bool:
        """Delete a workflow"""
        pass


def get_repository() -> WorkflowRepository:
    """Get the appropriate repository based on configuration"""
    from backend.db.config import db_config

    if db_config.WORKFLOW_STORE == "postgres":
        from .postgres import PostgresRepository
        return PostgresRepository()
    elif db_config.WORKFLOW_STORE == "hybrid":
        from .hybrid import HybridRepository
        return HybridRepository()
    else:
        from .base import FileRepository
        return FileRepository()
