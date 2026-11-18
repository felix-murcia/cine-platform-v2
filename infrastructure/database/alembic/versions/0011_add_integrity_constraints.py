"""Añade constraints de integridad NOT NULL + UNIQUE en catálogo.

Origen funcional: garantizar unicidad y obligatoriedad de campos clave
tras el TRUNCATE de la base de datos. Evita duplicados en path/filename
y asegura que title/name nunca sean NULL.

Constraints añadidos:
  movies:
    * path: NOT NULL + UNIQUE
    * filename: NOT NULL + UNIQUE
    * title: NOT NULL (ya en modelo, se asegura a nivel BD)
    * imdb_id: UNIQUE (ya en 0010, se reafirma)
  series:
    * path: NOT NULL + UNIQUE
    * name: NOT NULL (ya en modelo, se asegura a nivel BD)
  episodes:
    * path: NOT NULL + UNIQUE
    * filename: NOT NULL + UNIQUE

No modifica datos (tablas vacías tras TRUNCATE manual).

Revision ID: 0011_add_integrity_constraints
Revises: 0010_unique_imdb_id
Create Date: 2026-11-12
"""
from alembic import op

# revision identifiers, used by Alembic.
revision = "0011_add_integrity_constraints"
down_revision = "0010_unique_imdb_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # movies: path NOT NULL + UNIQUE
    op.alter_column("movies", "path", nullable=False)
    op.create_unique_constraint("unique_movies_path", "movies", ["path"])

    # movies: filename NOT NULL + UNIQUE
    op.alter_column("movies", "filename", nullable=False)
    op.create_unique_constraint("unique_movies_filename", "movies", ["filename"])

    # movies: title NOT NULL (ya en modelo, pero aseguramos a nivel BD)
    op.alter_column("movies", "title", nullable=False)

    # movies: imdb_id UNIQUE (ya en 0010_unique_imdb_id, idempotente)
    # op.create_unique_constraint("unique_imdb_id", "movies", ["imdb_id"])  # ya existe

    # series: path NOT NULL + UNIQUE
    op.alter_column("series", "path", nullable=False)
    op.create_unique_constraint("unique_series_path", "series", ["path"])

    # series: name NOT NULL (ya en modelo, pero aseguramos a nivel BD)
    op.alter_column("series", "name", nullable=False)

    # episodes: path NOT NULL + UNIQUE
    op.alter_column("episodes", "path", nullable=False)
    op.create_unique_constraint("unique_episodes_path", "episodes", ["path"])

    # episodes: filename NOT NULL + UNIQUE
    op.alter_column("episodes", "filename", nullable=False)
    op.create_unique_constraint("unique_episodes_filename", "episodes", ["filename"])


def downgrade() -> None:
    # episodes
    op.drop_constraint("unique_episodes_filename", "episodes", type_="unique")
    op.alter_column("episodes", "filename", nullable=True)
    op.drop_constraint("unique_episodes_path", "episodes", type_="unique")
    op.alter_column("episodes", "path", nullable=True)

    # series
    op.alter_column("series", "name", nullable=True)
    op.drop_constraint("unique_series_path", "series", type_="unique")
    op.alter_column("series", "path", nullable=True)

    # movies
    op.alter_column("movies", "title", nullable=True)
    op.drop_constraint("unique_movies_filename", "movies", type_="unique")
    op.alter_column("movies", "filename", nullable=True)
    op.drop_constraint("unique_movies_path", "movies", type_="unique")
    op.alter_column("movies", "path", nullable=True)