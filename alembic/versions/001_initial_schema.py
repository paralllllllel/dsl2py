"""Initial schema for workflow storage

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-04-09

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers, used by Alembic.
revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create workflow_definitions table
    op.create_table(
        'workflow_definitions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('workflow_key', sa.String(255), nullable=False, unique=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('dsl_format', sa.String(50), nullable=False, server_default='canonical'),
        sa.Column('latest_version_id', UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('created_by', sa.String(255), nullable=True),
        sa.Column('updated_by', sa.String(255), nullable=True),
    )
    op.create_index('ix_workflow_definitions_workflow_key', 'workflow_definitions', ['workflow_key'])
    op.create_index('ix_workflow_definitions_created_at', 'workflow_definitions', ['created_at'])

    # Create workflow_versions table
    op.create_table(
        'workflow_versions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('workflow_id', UUID(as_uuid=True), sa.ForeignKey('workflow_definitions.id'), nullable=False),
        sa.Column('version_no', sa.Integer(), nullable=False),
        sa.Column('dsl_json', JSONB(), nullable=False),
        sa.Column('layout_json', JSONB(), nullable=True),
        sa.Column('change_summary', sa.Text(), nullable=True),
        sa.Column('change_source', sa.String(50), nullable=False, server_default='manual'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('created_by', sa.String(255), nullable=True),
    )
    op.create_index('ix_workflow_versions_workflow_id', 'workflow_versions', ['workflow_id'])
    op.create_index('ix_workflow_versions_created_at', 'workflow_versions', ['created_at'])
    op.create_index('ix_workflow_versions_workflow_id_version_no', 'workflow_versions', ['workflow_id', 'version_no'], unique=True, postgresql_where=None)

    # Create agent_conversations table
    op.create_table(
        'agent_conversations',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('workflow_id', UUID(as_uuid=True), sa.ForeignKey('workflow_definitions.id'), nullable=True),
        sa.Column('title', sa.String(255), nullable=False),
        sa.Column('status', sa.String(50), nullable=False, server_default='active'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
    )
    op.create_index('ix_agent_conversations_workflow_id', 'agent_conversations', ['workflow_id'])
    op.create_index('ix_agent_conversations_created_at', 'agent_conversations', ['created_at'])

    # Create agent_messages table
    op.create_table(
        'agent_messages',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('conversation_id', UUID(as_uuid=True), sa.ForeignKey('agent_conversations.id'), nullable=False),
        sa.Column('role', sa.String(50), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('plan_json', JSONB(), nullable=True),
        sa.Column('patch_json', JSONB(), nullable=True),
        sa.Column('apply_result_json', JSONB(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.text('now()')),
    )
    op.create_index('ix_agent_messages_conversation_id', 'agent_messages', ['conversation_id'])
    op.create_index('ix_agent_messages_created_at', 'agent_messages', ['created_at'])


def downgrade() -> None:
    op.drop_table('agent_messages')
    op.drop_table('agent_conversations')
    op.drop_table('workflow_versions')
    op.drop_table('workflow_definitions')