"""SQLAlchemy models for workflow storage

Tables:
- workflow_definitions: Current workflow metadata and latest version pointer
- workflow_versions: Versioned snapshots of workflow DSL and layout
"""

import uuid
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy import (
    Column, String, Text, Integer, DateTime, ForeignKey, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, relationship


class Base(DeclarativeBase):
    """Base class for all models"""
    pass


class WorkflowDefinition(Base):
    """Workflow definition table - stores current workflow metadata"""

    __tablename__ = "workflow_definitions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_key = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    dsl_format = Column(String(50), nullable=False, default="canonical")
    latest_version_id = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(255), nullable=True)
    updated_by = Column(String(255), nullable=True)

    # Relationships
    versions = relationship("WorkflowVersion", back_populates="workflow", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<WorkflowDefinition(workflow_key={self.workflow_key}, name={self.name})>"


class WorkflowVersion(Base):
    """Workflow version table - stores versioned snapshots"""

    __tablename__ = "workflow_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflow_definitions.id"), nullable=False)
    version_no = Column(Integer, nullable=False)
    dsl_json = Column(JSONB, nullable=False)
    layout_json = Column(JSONB, nullable=True)
    change_summary = Column(Text, nullable=True)
    change_source = Column(String(50), nullable=False, default="manual")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String(255), nullable=True)

    # Relationships
    workflow = relationship("WorkflowDefinition", back_populates="versions")

    # Constraints and indexes
    __table_args__ = (
        UniqueConstraint("workflow_id", "version_no", name="uq_workflow_version"),
        Index("ix_workflow_versions_workflow_id", "workflow_id"),
        Index("ix_workflow_versions_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<WorkflowVersion(workflow_id={self.workflow_id}, version_no={self.version_no})>"


class AgentConversation(Base):
    """Agent conversation session table"""

    __tablename__ = "agent_conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_id = Column(UUID(as_uuid=True), ForeignKey("workflow_definitions.id"), nullable=True)
    workflow_key = Column(String(255), nullable=True)  # 存储 workflow_key 用于 chat 对话
    title = Column(String(255), nullable=False)
    status = Column(String(50), nullable=False, default="active")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    messages = relationship("AgentMessage", back_populates="conversation", lazy="dynamic")

    def __repr__(self) -> str:
        return f"<AgentConversation(title={self.title}, status={self.status})>"


class AgentMessage(Base):
    """Agent message table - stores user/agent/system messages"""

    __tablename__ = "agent_messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(UUID(as_uuid=True), ForeignKey("agent_conversations.id"), nullable=False)
    role = Column(String(50), nullable=False)
    content = Column(Text, nullable=False)
    plan_json = Column(JSONB, nullable=True)
    patch_json = Column(JSONB, nullable=True)
    apply_result_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    conversation = relationship("AgentConversation", back_populates="messages")

    __table_args__ = (
        Index("ix_agent_messages_conversation_id", "conversation_id"),
        Index("ix_agent_messages_created_at", "created_at"),
    )

    def __repr__(self) -> str:
        return f"<AgentMessage(role={self.role}, conversation_id={self.conversation_id})>"


class AppLog(Base):
    """Application log table - stores runtime logs in PostgreSQL."""

    __tablename__ = "app_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    level = Column(String(20), nullable=False)
    logger = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    module = Column(String(255), nullable=True)
    func_name = Column(String(255), nullable=True)
    line_no = Column(Integer, nullable=True)
    pathname = Column(Text, nullable=True)
    extra_json = Column(JSONB, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        Index("ix_app_logs_created_at", "created_at"),
        Index("ix_app_logs_level", "level"),
        Index("ix_app_logs_logger", "logger"),
    )

    def __repr__(self) -> str:
        return f"<AppLog(level={self.level}, logger={self.logger})>"
