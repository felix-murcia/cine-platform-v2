"""Una fila de progreso por usuario y medio (C-12).

Borra los duplicados existentes conservando el actualizado más recientemente.
El borrado no se puede revertir: hacer copia de la base de datos antes.

Revision ID: 0018_progress_unique
Revises: 0017_serie_metadata_source
Create Date: 2026-11-26
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0018_progress_unique"
down_revision = "0017_serie_metadata_source"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DELETE FROM progress WHERE id IN (
            SELECT id FROM (
                SELECT id, ROW_NUMBER() OVER (
                    PARTITION BY user_id, media_type, media_id
                    ORDER BY updated_at DESC, created_at DESC, id DESC
                ) AS posicion
                FROM progress
            ) ordenadas
            WHERE posicion > 1
        )
        """
    )
    op.create_unique_constraint(
        "uq_progress_user_media",
        "progress",
        ["user_id", "media_type", "media_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_progress_user_media", "progress", type_="unique")
