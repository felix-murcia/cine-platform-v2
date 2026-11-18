"""movie: poster_image y poster_mime para almacenar AVIF en base64

Revision ID: 0006_movie_poster_avif
Revises: 0005_movie_size_bigint
Create Date: 2026-11-02 20:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0006_movie_poster_avif"
down_revision = "0005_movie_size_bigint"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("movies", sa.Column("poster_image", sa.Text(), nullable=True))
    op.add_column("movies", sa.Column("poster_mime", sa.String(50), nullable=True))


def downgrade() -> None:
    op.drop_column("movies", "poster_mime")
    op.drop_column("movies", "poster_image")
