"""Recalcula comments.replies_count, que nunca se actualizaba (M-05).

Revision ID: 0021_replies_count
Revises: 0020_timestamptz
Create Date: 2026-11-26
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0021_replies_count"
down_revision = "0020_timestamptz"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE comments SET replies_count = "
        "(SELECT COUNT(*) FROM comments r WHERE r.parent_comment_id = comments.id)"
    )


def downgrade() -> None:
    """Sin vuelta atrás: el valor anterior era siempre erróneo."""
