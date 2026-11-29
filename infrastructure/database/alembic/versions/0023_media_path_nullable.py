"""Películas y series sin archivo: ruta y nombre de archivo nulos, no vacíos.

Revision ID: 0023_media_path_nullable
Revises: 0022_proposals
Create Date: 2026-11-29
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0023_media_path_nullable"
down_revision = "0022_proposals"
branch_labels = None
depends_on = None

_COLUMNS = (
    ("movies", "path", sa.Text()),
    ("movies", "filename", sa.String(255)),
    ("series", "path", sa.Text()),
)


def upgrade() -> None:
    for table, column, kind in _COLUMNS:
        op.alter_column(table, column, existing_type=kind, nullable=True)
        op.execute(f"UPDATE {table} SET {column} = NULL WHERE {column} = ''")


def downgrade() -> None:
    # Falla si hay varias filas sin archivo: las restricciones únicas no las admiten.
    for table, column, kind in _COLUMNS:
        op.execute(f"UPDATE {table} SET {column} = '' WHERE {column} IS NULL")
        op.alter_column(table, column, existing_type=kind, nullable=False)
