"""Añade columna category a la tabla optimization_jobs.

Revision ID: 0015_opt_job_category
Revises: 0014_opt_job_eta
Create Date: 2026-11-17
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0015_opt_job_category"
down_revision = "0014_opt_job_eta"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "optimization_jobs",
        sa.Column("category", sa.String(length=100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("optimization_jobs", "category")
