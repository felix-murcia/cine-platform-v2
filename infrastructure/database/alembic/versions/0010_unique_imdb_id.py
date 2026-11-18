"""Restringe imdb_id a ser unico (admite NULL para peliculas locales).

Origen funcional: dos archivos distintos pueden tener el mismo imdb_id
(p. ej. "La Herencia De Valdemar 2" y "La Herencia Valdemar", ambos tt1242744),
lo que rompía paginación y sincronización al insertar duplicados.

Esta revision:
  * elimina posibles duplicados residuales conservando la fila mas reciente;
  * crea UNIQUE (imdb_id) en movies. PostgreSQL permite NULLs multiples en
    un UNIQUE, así que las peliculas locales sin imdb_id no colisionan.

No elimina columnas, no modifica datos salvo la deduplicación de imdb_id.

Revision ID: 0010_unique_imdb_id
Revises: 0009_legacy_metadata_alignment
Create Date: 2026-11-11
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = "0010_unique_imdb_id"
down_revision = "0009_legacy_metadata_alignment"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Eliminar duplicados residuales de imdb_id, conservando la fila mas
    #    reciente de cada grupo (por created_at, id).
    op.execute(
        """
        DELETE FROM movies
        WHERE id IN (
            SELECT id FROM (
                SELECT
                    id,
                    ROW_NUMBER() OVER (
                        PARTITION BY imdb_id
                        ORDER BY created_at DESC, id DESC
                    ) AS row_number
                FROM movies
                WHERE imdb_id IS NOT NULL
            ) duplicates
            WHERE duplicates.row_number > 1
        )
        """
    )
    # 2. Constraint UNIQUE que admite NULLs (peliculas locales sin imdb_id).
    op.create_unique_constraint("unique_imdb_id", "movies", ["imdb_id"])


def downgrade() -> None:
    op.drop_constraint("unique_imdb_id", "movies", type_="unique")
