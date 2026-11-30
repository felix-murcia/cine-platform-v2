"""Extensión unaccent para buscar sin tildes.

Revision ID: 0026_unaccent
Revises: 0025_unique_series_imdb_id
Create Date: 2026-11-30
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0026_unaccent"
down_revision = "0025_unique_series_imdb_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS unaccent")


def downgrade() -> None:
    op.execute("DROP EXTENSION IF EXISTS unaccent")
