"""unique_favorites_user_media

Revision ID: 0003_favorites_unique
Revises: 0002_refresh_tokens
Create Date: 2026-10-30 00:00:00.000000

Cierra R-001: la tabla ``favorites`` no tenia restriccion unica y
``AddFavoriteUseCase`` hace check-then-insert, asi que dos peticiones
simultaneas del mismo usuario podian insertar filas duplicadas.

Antes de crear el constraint se eliminan los duplicados existentes,
conservando la fila mas antigua de cada grupo.
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = "0003_favorites_unique"
down_revision = "0002_refresh_tokens"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        DELETE FROM favorites
        WHERE id IN (
            SELECT id FROM (
                SELECT
                    id,
                    ROW_NUMBER() OVER (
                        PARTITION BY user_id, media_type, media_id
                        ORDER BY created_at, id
                    ) AS row_number
                FROM favorites
            ) duplicates
            WHERE duplicates.row_number > 1
        )
        """
    )
    op.create_unique_constraint(
        "uq_favorites_user_media",
        "favorites",
        ["user_id", "media_type", "media_id"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_favorites_user_media", "favorites", type_="unique")
