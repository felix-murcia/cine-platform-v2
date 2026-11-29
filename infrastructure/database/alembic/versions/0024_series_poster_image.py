"""Imagen del póster de las series guardada en la BD (hallazgo 98).

Revision ID: 0024_series_poster_image
Revises: 0023_media_path_nullable
Create Date: 2026-11-29
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0024_series_poster_image"
down_revision = "0023_media_path_nullable"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("series", sa.Column("poster_image", sa.LargeBinary(), nullable=True))
    op.add_column("series", sa.Column("poster_mime", sa.String(50), nullable=True))


def downgrade() -> None:
    op.drop_column("series", "poster_mime")
    op.drop_column("series", "poster_image")
