"""File-based workflow repository

Implements WorkflowRepository using local YAML files (existing behavior).
"""

import os
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any

import yaml

from . import WorkflowRepository, WorkflowListItem, WorkflowDetail

logger = logging.getLogger(__name__)

# Project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Editor accessible directories
ALLOWED_DIRECTORIES = ["examples", "llm_dsl"]


class FileRepository(WorkflowRepository):
    """File-based workflow storage"""

    def _normalize_workflow_key(self, workflow_key: str) -> str:
        """Normalize and validate workflow key to prevent path traversal."""
        key = (workflow_key or "").strip()
        if not key:
            raise ValueError("workflow_key cannot be empty")
        if "/" in key or "\\" in key or ".." in key:
            raise ValueError(f"Invalid workflow_key: {workflow_key}")
        return key

    def _resolve_path(self, workflow_key: str) -> Optional[Path]:
        """Find the file path for a workflow key"""
        workflow_key = self._normalize_workflow_key(workflow_key)
        for directory in ALLOWED_DIRECTORIES:
            dir_path = PROJECT_ROOT / directory
            if not dir_path.exists():
                continue
            for file_path in list(dir_path.glob("*.yml")) + list(dir_path.glob("*.yaml")):
                if file_path.stem == workflow_key:
                    return file_path
        return None

    def _validate_path(self, file_path: Path) -> Path:
        """Validate that path is within allowed directories"""
        resolved = file_path.resolve()
        allowed_roots = [(PROJECT_ROOT / d).resolve() for d in ALLOWED_DIRECTORIES]
        for allowed_root in allowed_roots:
            try:
                resolved.relative_to(allowed_root)
                return resolved
            except ValueError:
                continue
        raise ValueError(f"Path {file_path} is not in allowed directories")

    def list_workflows(self) -> List[WorkflowListItem]:
        """List all available workflow files"""
        workflows = []
        for directory in ALLOWED_DIRECTORIES:
            dir_path = PROJECT_ROOT / directory
            if not dir_path.exists():
                continue
            for file_path in list(dir_path.glob("*.yml")) + list(dir_path.glob("*.yaml")):
                workflows.append(WorkflowListItem(
                    workflow_key=file_path.stem,
                    name=file_path.stem,
                    path=str(file_path.relative_to(PROJECT_ROOT)),
                    directory=directory,
                    modified=os.path.getmtime(file_path)
                ))
        workflows.sort(key=lambda x: x.modified or 0, reverse=True)
        return workflows

    def get_workflow(self, workflow_key: str) -> Optional[WorkflowDetail]:
        """Get a workflow by key"""
        workflow_key = self._normalize_workflow_key(workflow_key)
        file_path = self._resolve_path(workflow_key)
        if not file_path or not file_path.exists():
            return None

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                dsl = yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Failed to read workflow {workflow_key}: {e}")
            return None

        layout = None
        if "workflow" in dsl and "ui" in dsl["workflow"]:
            layout = dsl["workflow"]["ui"]

        return WorkflowDetail(
            workflow_key=workflow_key,
            name=file_path.stem,
            path=str(file_path.relative_to(PROJECT_ROOT)),
            dsl=dsl,
            layout=layout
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
        """Save workflow to file"""
        workflow_key = self._normalize_workflow_key(workflow_key)
        file_path = self._resolve_path(workflow_key)
        if file_path is None:
            # Determine directory from workflow_key or use default
            file_path = PROJECT_ROOT / "examples" / f"{workflow_key}.yml"

        file_path = self._validate_path(file_path)

        # Merge layout back to DSL
        if layout and "workflow" in dsl:
            dsl["workflow"]["ui"] = layout

        # Ensure directory exists
        file_path.parent.mkdir(parents=True, exist_ok=True)

        with open(file_path, 'w', encoding='utf-8') as f:
            yaml.safe_dump(dsl, f, allow_unicode=True, sort_keys=False)

        return WorkflowDetail(
            workflow_key=workflow_key,
            name=file_path.stem,
            path=str(file_path.relative_to(PROJECT_ROOT)),
            dsl=dsl,
            layout=layout
        )

    def get_version_history(self, workflow_key: str) -> List[Dict[str, Any]]:
        """File-based storage doesn't support versioning - return empty"""
        return []

    def rollback_to_version(self, workflow_key: str, version_no: int) -> WorkflowDetail:
        """File-based storage doesn't support rollback"""
        raise NotImplementedError("File-based storage does not support version rollback")

    def delete_workflow(self, workflow_key: str) -> bool:
        """Delete a workflow file"""
        workflow_key = self._normalize_workflow_key(workflow_key)
        file_path = self._resolve_path(workflow_key)
        if file_path and file_path.exists():
            file_path.unlink()
            return True
        return False
