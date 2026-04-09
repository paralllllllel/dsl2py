"""Hybrid workflow repository

Combines PostgreSQL (primary) with File (backup) storage.
Reads from PostgreSQL, writes to both.
"""

import logging
from typing import List, Optional, Dict, Any

from .postgres import PostgresRepository
from .base import FileRepository
from . import WorkflowRepository, WorkflowListItem, WorkflowDetail

logger = logging.getLogger(__name__)


class HybridRepository(WorkflowRepository):
    """Hybrid storage: PostgreSQL primary, File backup"""

    def __init__(self):
        self.pg_repo = PostgresRepository()
        self.file_repo = FileRepository()

    def list_workflows(self) -> List[WorkflowListItem]:
        """List workflows from PostgreSQL"""
        return self.pg_repo.list_workflows()

    def get_workflow(self, workflow_key: str) -> Optional[WorkflowDetail]:
        """Get workflow from PostgreSQL, fallback to file"""
        result = self.pg_repo.get_workflow(workflow_key)
        if result is None:
            logger.info(f"Workflow {workflow_key} not in PostgreSQL, checking file...")
            return self.file_repo.get_workflow(workflow_key)
        return result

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
        """Save to PostgreSQL and file"""
        # Save to PostgreSQL (primary)
        result = self.pg_repo.save_workflow(
            workflow_key, name, dsl, layout,
            change_summary, change_source, created_by
        )

        # Also save to file (backup)
        try:
            self.file_repo.save_workflow(
                workflow_key, name, dsl, layout,
                change_summary, change_source, created_by
            )
        except Exception as e:
            logger.warning(f"Failed to backup workflow to file: {e}")

        return result

    def get_version_history(self, workflow_key: str) -> List[Dict[str, Any]]:
        """Get version history from PostgreSQL"""
        return self.pg_repo.get_version_history(workflow_key)

    def rollback_to_version(self, workflow_key: str, version_no: int) -> WorkflowDetail:
        """Rollback in PostgreSQL and update file"""
        result = self.pg_repo.rollback_to_version(workflow_key, version_no)

        # Update file backup
        try:
            self.file_repo.save_workflow(
                workflow_key, result.name, result.dsl, result.layout,
                f"Rolled back to version {version_no}", "rollback"
            )
        except Exception as e:
            logger.warning(f"Failed to update file backup after rollback: {e}")

        return result

    def delete_workflow(self, workflow_key: str) -> bool:
        """Delete from PostgreSQL and file"""
        pg_deleted = self.pg_repo.delete_workflow(workflow_key)
        file_deleted = self.file_repo.delete_workflow(workflow_key)
        return pg_deleted or file_deleted
