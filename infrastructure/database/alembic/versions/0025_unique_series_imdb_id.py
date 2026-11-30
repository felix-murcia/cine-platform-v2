"""imdb_id único en series, como en movies (hallazgo 102).

Revision ID: 0025_unique_series_imdb_id
Revises: 0024_series_poster_image
Create Date: 2026-11-30
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0025_unique_series_imdb_id"
down_revision = "0024_series_poster_image"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Admite varios NULL. Si hubiera duplicados, falla sin borrar datos.
    op.create_unique_constraint("unique_series_imdb_id", "series", ["imdb_id"])


def downgrade() -> None:
    op.drop_constraint("unique_series_imdb_id", "series", type_="unique")
