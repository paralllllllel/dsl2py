"""PostgreSQL-based workflow repository

Implements WorkflowRepository using PostgreSQL database.
"""

import logging
from typing import List, Optional, Dict, Any

from sqlalchemy import create_engine, select, desc
from sqlalchemy.orm import Session, sessionmaker

from backend.db.config import db_config
from backend.db.models import WorkflowDefinition, WorkflowVersion

from . import WorkflowRepository, WorkflowListItem, WorkflowDetail

logger = logging.getLogger(__name__)


class PostgresRepository(WorkflowRepository):
    """PostgreSQL-based workflow storage"""

    def __init__(self):
        """Initialize database connection"""
        self.engine = create_engine(
            db_config.get_sync_url(),
            pool_size=db_config.POOL_SIZE,
            max_overflow=db_config.MAX_OVERFLOW,
            pool_pre_ping=db_config.POOL_PRE_PING,
        )
        self.SessionLocal = sessionmaker(bind=self.engine)

    def _get_session(self) -> Session:
        """Get a new database session"""
        return self.SessionLocal()

    def list_workflows(self) -> List[WorkflowListItem]:
        """List all workflows from database"""
        with self._get_session() as session:
            stmt = select(WorkflowDefinition).order_by(desc(WorkflowDefinition.updated_at))
            results = session.execute(stmt).scalars().all()

            items = []
            for wf in results:
                items.append(WorkflowListItem(
                    workflow_key=wf.workflow_key,
                    name=wf.name,
                    modified=wf.updated_at.timestamp() if wf.updated_at else None
                ))
            return items

    def get_workflow(self, workflow_key: str) -> Optional[WorkflowDetail]:
        """Get a workflow by key"""
        with self._get_session() as session:
            stmt = select(WorkflowDefinition).where(WorkflowDefinition.workflow_key == workflow_key)
            wf = session.execute(stmt).scalar_one_or_none()

            if not wf:
                return None

            # Get latest version if exists
            dsl: Dict[str, Any] = {}
            layout = None
            version_no = None
            change_summary = None

            if wf.latest_version_id:
                version_stmt = select(WorkflowVersion).where(WorkflowVersion.id == wf.latest_version_id)
                version = session.execute(version_stmt).scalar_one_or_none()
                if version:
                    dsl = version.dsl_json or {}
                    layout = version.layout_json
                    version_no = version.version_no
                    change_summary = version.change_summary

            return WorkflowDetail(
                workflow_key=wf.workflow_key,
                name=wf.name,
                path=None,  # PostgreSQL doesn't expose file path
                dsl=dsl,
                layout=layout,
                version_no=version_no,
                change_summary=change_summary
            )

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
        """Save workflow to database (create or update)"""
        with self._get_session() as session:
            # Check if workflow exists
            stmt = select(WorkflowDefinition).where(WorkflowDefinition.workflow_key == workflow_key)
            wf = session.execute(stmt).scalar_one_or_none()

            if wf:
                # Update existing - create new version
                # Get next version number
                version_stmt = select(WorkflowVersion).where(
                    WorkflowVersion.workflow_id == wf.id
                ).order_by(desc(WorkflowVersion.version_no)).limit(1)
                last_version = session.execute(version_stmt).scalar_one_or_none()
                next_version_no = (last_version.version_no + 1) if last_version else 1

                # Create new version
                new_version = WorkflowVersion(
                    workflow_id=wf.id,
                    version_no=next_version_no,
                    dsl_json=dsl,
                    layout_json=layout,
                    change_summary=change_summary,
                    change_source=change_source,
                    created_by=created_by
                )
                session.add(new_version)
                session.flush()

                # Update definition pointer
                wf.name = name
                wf.latest_version_id = new_version.id
                wf.updated_by = created_by

                session.commit()

                return WorkflowDetail(
                    workflow_key=wf.workflow_key,
                    name=wf.name,
                    path=None,
                    dsl=dsl,
                    layout=layout,
                    version_no=next_version_no,
                    change_summary=change_summary
                )
            else:
                # Create new workflow
                wf = WorkflowDefinition(
                    workflow_key=workflow_key,
                    name=name,
                    dsl_format="canonical",
                    created_by=created_by,
                    updated_by=created_by
                )
                session.add(wf)
                session.flush()

                # Create first version
                version = WorkflowVersion(
                    workflow_id=wf.id,
                    version_no=1,
                    dsl_json=dsl,
                    layout_json=layout,
                    change_summary="Initial version",
                    change_source="import",
                    created_by=created_by
                )
                session.add(version)
                session.flush()

                wf.latest_version_id = version.id
                session.commit()

                return WorkflowDetail(
                    workflow_key=wf.workflow_key,
                    name=wf.name,
                    path=None,
                    dsl=dsl,
                    layout=layout,
                    version_no=1,
                    change_summary="Initial version"
                )

    def get_version_history(self, workflow_key: str) -> List[Dict[str, Any]]:
        """Get version history for a workflow"""
        with self._get_session() as session:
            stmt = select(WorkflowDefinition).where(WorkflowDefinition.workflow_key == workflow_key)
            wf = session.execute(stmt).scalar_one_or_none()

            if not wf:
                return []

            version_stmt = select(WorkflowVersion).where(
                WorkflowVersion.workflow_id == wf.id
            ).order_by(desc(WorkflowVersion.version_no))

            versions = session.execute(version_stmt).scalars().all()

            return [
                {
                    "version_no": v.version_no,
                    "change_summary": v.change_summary,
                    "change_source": v.change_source,
                    "created_at": v.created_at.isoformat() if v.created_at else None,
                    "created_by": v.created_by
                }
                for v in versions
            ]

    def rollback_to_version(self, workflow_key: str, version_no: int) -> WorkflowDetail:
        """Rollback to a specific version"""
        with self._get_session() as session:
            stmt = select(WorkflowDefinition).where(WorkflowDefinition.workflow_key == workflow_key)
            wf = session.execute(stmt).scalar_one_or_none()

            if not wf:
                raise ValueError(f"Workflow not found: {workflow_key}")

            version_stmt = select(WorkflowVersion).where(
                WorkflowVersion.workflow_id == wf.id,
                WorkflowVersion.version_no == version_no
            )
            target_version = session.execute(version_stmt).scalar_one_or_none()

            if not target_version:
                raise ValueError(f"Version {version_no} not found for workflow {workflow_key}")

            # Update latest version pointer
            wf.latest_version_id = target_version.id
            session.commit()

            return WorkflowDetail(
                workflow_key=wf.workflow_key,
                name=wf.name,
                path=None,
                dsl=target_version.dsl_json,
                layout=target_version.layout_json,
                version_no=target_version.version_no,
                change_summary=f"Rolled back to version {version_no}"
            )

    def delete_workflow(self, workflow_key: str) -> bool:
        """Delete a workflow and all its versions"""
        with self._get_session() as session:
            stmt = select(WorkflowDefinition).where(WorkflowDefinition.workflow_key == workflow_key)
            wf = session.execute(stmt).scalar_one_or_none()

            if not wf:
                return False

            # Delete versions first
            version_stmt = select(WorkflowVersion).where(WorkflowVersion.workflow_id == wf.id)
            versions = session.execute(version_stmt).scalars().all()
            for v in versions:
                session.delete(v)

            # Delete workflow definition
            session.delete(wf)
            session.commit()
            return True
