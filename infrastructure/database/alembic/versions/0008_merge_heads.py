"""Merge heads 0007_add_trailer_url y 0007_watchlist_items

Revision ID: 0008_merge_heads
Revises: 0007_add_trailer_url, 0007_watchlist_items
Create Date: 2026-11-07 00:00:00.000000
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = "0008_merge_heads"
down_revision = ("0007_add_trailer_url", "0007_watchlist_items")
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Unión de cabezas: no hay cambios de esquema en este paso."""
    pass


def downgrade() -> None:
    """No hay cambios de esquema que revertir en este paso."""
    pass
