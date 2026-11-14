"""Añade columna progress a la tabla optimization_jobs.

Esta revision solo añade una columna nueva con valor por defecto 0, por lo que
es segura para bases de datos existentes (no elimina ni modifica columnas).

Revision ID: 0012_optimization_job_progress
Revises: 0011_add_integrity_constraints
Create Date: 2026-11-14
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0012_optimization_job_progress"
down_revision = "0011_add_integrity_constraints"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "optimization_jobs",
        sa.Column("progress", sa.Float(), nullable=False, server_default="0.0"),
    )


def downgrade() -> None:
    op.drop_column("optimization_jobs", "progress")
