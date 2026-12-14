"""Initial schema: roles, users, documents, chunks, conversations, messages,
citations, ingestion_jobs, feedback, evaluation_runs.

Revision ID: 001_initial
"""
from alembic import op
import sqlalchemy as sa

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "roles",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("name", sa.String(50), unique=True, nullable=False),
        sa.Column("description", sa.Text(), server_default=""),
    )
    op.create_table(
        "users",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("full_name", sa.String(255), server_default=""),
        sa.Column("hashed_password", sa.String(512), nullable=False),
        sa.Column("role_id", sa.String(), sa.ForeignKey("roles.id"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_users_email", "users", ["email"])
    op.create_table(
        "documents",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("filename", sa.String(512), nullable=False),
        sa.Column("original_filename", sa.String(512), server_default=""),
        sa.Column("file_path", sa.String(1024), server_default=""),
        sa.Column("file_type", sa.String(20), server_default=""),
        sa.Column("file_size", sa.Integer(), server_default="0"),
        sa.Column("sha256", sa.String(64), server_default=""),
        sa.Column("department", sa.String(64), server_default="administration"),
        sa.Column("confidentiality_level", sa.String(32), server_default="INTERNAL"),
        sa.Column("document_version", sa.String(32), server_default="1.0"),
        sa.Column("status", sa.String(32), server_default="pending"),
        sa.Column("error_message", sa.Text(), server_default=""),
        sa.Column("chunk_count", sa.Integer(), server_default="0"),
        sa.Column("page_count", sa.Integer(), server_default="0"),
        sa.Column("language", sa.String(10), server_default="fr"),
        sa.Column("uploaded_by_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("sha256", "uploaded_by_id", name="uq_doc_hash_per_user"),
    )
    op.create_table(
        "document_chunks",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("chunk_id", sa.String(128), unique=True, nullable=False),
        sa.Column("document_id", sa.String(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("document_name", sa.String(512), server_default=""),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("section_title", sa.String(512), server_default=""),
        sa.Column("paragraph_index", sa.Integer(), server_default="0"),
        sa.Column("department", sa.String(64), server_default=""),
        sa.Column("confidentiality_level", sa.String(32), server_default="INTERNAL"),
        sa.Column("document_version", sa.String(32), server_default="1.0"),
        sa.Column("chunk_index", sa.Integer(), server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_document_chunks_chunk_id", "document_chunks", ["chunk_id"])
    op.create_index("ix_chunks_doc_dept", "document_chunks", ["document_id", "department"])
    op.create_table(
        "conversations",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(512), server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "messages",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("conversation_id", sa.String(), sa.ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("retrieval_method", sa.String(64), server_default=""),
        sa.Column("response_time_ms", sa.Float(), server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "citations",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("message_id", sa.String(), sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_id", sa.String(128), server_default=""),
        sa.Column("document_id", sa.String(), server_default=""),
        sa.Column("document_name", sa.String(512), server_default=""),
        sa.Column("page_number", sa.Integer(), nullable=True),
        sa.Column("section_title", sa.String(512), server_default=""),
        sa.Column("excerpt", sa.Text(), server_default=""),
    )
    op.create_table(
        "ingestion_jobs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("document_id", sa.String(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sa.String(32), server_default="pending"),
        sa.Column("step", sa.String(128), server_default=""),
        sa.Column("error_message", sa.Text(), server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "feedback",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("message_id", sa.String(), sa.ForeignKey("messages.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.String(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), server_default=""),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_table(
        "evaluation_runs",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("dataset_path", sa.String(1024), server_default=""),
        sa.Column("strategies", sa.JSON(), server_default="{}"),
        sa.Column("metrics", sa.JSON(), server_default="{}"),
        sa.Column("created_by_id", sa.String(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    for t in ["evaluation_runs", "feedback", "ingestion_jobs", "citations", "messages",
              "conversations", "document_chunks", "documents", "users", "roles"]:
        op.drop_table(t)
