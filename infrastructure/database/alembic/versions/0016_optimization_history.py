"""Crea la tabla optimization_history (historial de optimizaciones).

Replica el concepto de legacy: al cerrar una optimización completada se mueve
su registro a historial y se purgan los rastros de la descarga, sin tocar la
película optimizada en la biblioteca.

Revision ID: 0016_optimization_history
Revises: 0015_opt_job_category
Create Date: 2026-11-18
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0016_optimization_history"
down_revision = "0015_opt_job_category"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "optimization_history",
        sa.Column("id", sa.String(length=36), primary_key=True),
        sa.Column("job_id", sa.String(length=36), nullable=False),
        sa.Column("torrent_id", sa.String(length=100), nullable=True),
        sa.Column("torrent_name", sa.String(length=500), nullable=True),
        sa.Column("movie_name", sa.String(length=500), nullable=True),
        sa.Column("category", sa.String(length=100), nullable=True),
        sa.Column("input_file", sa.Text(), nullable=True),
        sa.Column("output_file", sa.Text(), nullable=True),
        sa.Column("output_filename", sa.String(length=500), nullable=True),
        sa.Column("profile", sa.String(length=100), nullable=True),
        sa.Column("optimization_start", sa.DateTime(), nullable=True),
        sa.Column("optimization_end", sa.DateTime(), nullable=True),
        sa.Column("optimization_duration_seconds", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(length=50), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("original_size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("compression_ratio", sa.Float(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
    )
    op.create_index(
        "ix_optimization_history_created_at",
        "optimization_history",
        ["created_at"],
    )
    op.create_index(
        "ix_optimization_history_status",
        "optimization_history",
        ["status"],
    )


def downgrade() -> None:
    op.drop_index("ix_optimization_history_status", table_name="optimization_history")
    op.drop_index("ix_optimization_history_created_at", table_name="optimization_history")
    op.drop_table("optimization_history")
