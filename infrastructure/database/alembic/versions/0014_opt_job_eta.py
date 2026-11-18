"""Añade columna eta a la tabla optimization_jobs.

Revision ID: 0014_optimization_job_eta
Revises: 0013_opt_job_paths
Create Date: 2026-11-17
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0014_opt_job_eta"
down_revision = "0013_opt_job_paths"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "optimization_jobs",
        sa.Column("eta", sa.Integer(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("optimization_jobs", "eta")
