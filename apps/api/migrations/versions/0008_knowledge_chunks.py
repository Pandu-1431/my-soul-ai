"""knowledge chunks (UPSC mentor knowledge base, pgvector)

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-21 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '0008'
down_revision: Union[str, Sequence[str], None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

KINDS = ("syllabus", "pyq", "ca_note", "answer", "study_note", "mistake", "memory")


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.create_table('knowledge_chunks',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('user_id', sa.BigInteger(), nullable=False),
    sa.Column('department_id', sa.String(length=40), nullable=False),
    sa.Column('source_kind', sa.String(length=20), nullable=False),
    sa.Column('source_ref', sa.String(length=100), nullable=False),
    sa.Column('title', sa.String(length=300), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('content_hash', sa.String(length=64), nullable=False),
    sa.Column('embedding_model', sa.String(length=60), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint(
        "source_kind IN (" + ", ".join(repr(k) for k in KINDS) + ")",
        name=op.f('ck_knowledge_chunks_source_kind_valid'),
    ),
    sa.ForeignKeyConstraint(['department_id'], ['departments.id'], name=op.f('fk_knowledge_chunks_department_id_departments')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_knowledge_chunks_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_knowledge_chunks')),
    sa.UniqueConstraint('user_id', 'content_hash', name=op.f('uq_knowledge_chunks_user_id_content_hash')),
    )
    op.execute("ALTER TABLE knowledge_chunks ADD COLUMN embedding vector(768)")
    op.create_index(op.f('ix_knowledge_chunks_user_id'), 'knowledge_chunks', ['user_id'], unique=False)
    op.create_index('ix_knowledge_chunks_user_dept_kind', 'knowledge_chunks', ['user_id', 'department_id', 'source_kind'], unique=False)
    # Cosine similarity search (pgvector HNSW); rows without a vector are simply not indexed.
    op.execute(
        "CREATE INDEX ix_knowledge_chunks_embedding ON knowledge_chunks "
        "USING hnsw (embedding vector_cosine_ops)"
    )
    # Keyword fallback when no embedding is available.
    op.execute(
        "CREATE INDEX ix_knowledge_chunks_fts ON knowledge_chunks "
        "USING gin (to_tsvector('english', title || ' ' || text))"
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index('ix_knowledge_chunks_fts', table_name='knowledge_chunks')
    op.drop_index('ix_knowledge_chunks_embedding', table_name='knowledge_chunks')
    op.drop_index('ix_knowledge_chunks_user_dept_kind', table_name='knowledge_chunks')
    op.drop_index(op.f('ix_knowledge_chunks_user_id'), table_name='knowledge_chunks')
    op.drop_table('knowledge_chunks')
