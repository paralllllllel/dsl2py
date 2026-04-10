"""Add workflow_key column to agent_conversations for chat routing.

Revision ID: 003_add_workflow_key_to_agent_conversations
Revises: 002_add_app_logs
Create Date: 2026-04-10
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "003_add_workflow_key_to_agent_conversations"
down_revision: Union[str, None] = "002_add_app_logs"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "agent_conversations",
        sa.Column("workflow_key", sa.String(length=255), nullable=True),
    )
    op.create_index(
        "ix_agent_conversations_workflow_key",
        "agent_conversations",
        ["workflow_key"],
    )


def downgrade() -> None:
    op.drop_index("ix_agent_conversations_workflow_key", table_name="agent_conversations")
    op.drop_column("agent_conversations", "workflow_key")
