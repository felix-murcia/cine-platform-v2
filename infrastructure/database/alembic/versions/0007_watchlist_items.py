"""watchlist_items table

Revision ID: 0007_watchlist_items
Revises: 0006_movie_poster_avif
Create Date: 2026-11-06 00:00:00.000000

Crea la tabla ``watchlist_items`` (contenido para ver despues), separada de
``favorites`` (me gusta). Cada usuario puede tener un solo item por
(user_id, media_type, media_id) gracias al constraint unico.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0007_watchlist_items"
down_revision = "0006_movie_poster_avif"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "watchlist_items",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("media_type", sa.String(length=50), nullable=False, server_default="movie"),
        sa.Column("media_id", sa.String(length=36), nullable=False, index=True),
        sa.Column("created_at", sa.DateTime(), nullable=False, server_default=sa.text("CURRENT_TIMESTAMP")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_unique_constraint(
        "uq_watchlist_items_user_media",
        "watchlist_items",
        ["user_id", "media_type", "media_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_watchlist_items_user_media", "watchlist_items", type_="unique")
    op.drop_table("watchlist_items")
