"""Añade columnas filename, input_path, output_path, torrent_id y api_process_id a optimization_jobs.

Revision ID: 0013_opt_job_paths
Revises: 0012_optimization_job_progress
Create Date: 2026-11-16
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0013_opt_job_paths"
down_revision = "0012_optimization_job_progress"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "optimization_jobs",
        sa.Column("filename", sa.String(length=500), nullable=True),
    )
    op.add_column(
        "optimization_jobs",
        sa.Column("input_path", sa.Text(), nullable=True),
    )
    op.add_column(
        "optimization_jobs",
        sa.Column("output_path", sa.Text(), nullable=True),
    )
    op.add_column(
        "optimization_jobs",
        sa.Column("torrent_id", sa.String(length=100), nullable=True),
    )
    op.add_column(
        "optimization_jobs",
        sa.Column("api_process_id", sa.String(length=100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("optimization_jobs", "filename")
    op.drop_column("optimization_jobs", "input_path")
    op.drop_column("optimization_jobs", "output_path")
    op.drop_column("optimization_jobs", "torrent_id")
    op.drop_column("optimization_jobs", "api_process_id")
