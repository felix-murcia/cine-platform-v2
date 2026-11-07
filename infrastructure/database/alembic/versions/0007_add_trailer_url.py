"""Add trailer_url to movies and series

Revision ID: 0007_add_trailer_url
Revises: 0006_movie_poster_avif
Create Date: 2026-11-07 12:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0007_add_trailer_url"
down_revision = "0006_movie_poster_avif"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("movies", sa.Column("trailer_url", sa.Text(), nullable=True))
    op.add_column("series", sa.Column("trailer_url", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("series", "trailer_url")
    op.drop_column("movies", "trailer_url")
