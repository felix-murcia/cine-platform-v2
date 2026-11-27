"""Tabla de propuestas de películas y series.

Revision ID: 0022_proposals
Revises: 0021_replies_count
Create Date: 2026-11-27
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0022_proposals"
down_revision = "0021_replies_count"
branch_labels = None
depends_on = None


def _timestamp(name: str) -> sa.Column:
    return sa.Column(
        name,
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.text("CURRENT_TIMESTAMP"),
    )


def upgrade() -> None:
    op.create_table(
        "propuestas",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("titulo", sa.Text(), nullable=False),
        sa.Column("estado", sa.String(20), nullable=False, server_default="pendiente"),
        sa.Column(
            "user_id",
            sa.String(36),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("username", sa.String(100), nullable=True),
        sa.Column("notas_admin", sa.Text(), nullable=True),
        _timestamp("created_at"),
        _timestamp("updated_at"),
        sa.CheckConstraint(
            "estado IN ('pendiente', 'revisada', 'añadida', 'rechazada')",
            name="ck_propuestas_estado",
        ),
    )
    op.create_index("ix_propuestas_user_id", "propuestas", ["user_id"])


def downgrade() -> None:
    op.drop_table("propuestas")
