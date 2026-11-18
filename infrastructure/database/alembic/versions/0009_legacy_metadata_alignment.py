"""Alinea movies/series con los metadatos del legacy (solo añade columnas y cambia tipos)

Origen funcional: tabla `catalog` del legacy (cine-platform), que unificaba
películas y series con 45 columnas de metadatos.

Esta revision:
  * añade columnas de metadatos que faltaban en V2;
  * cambia `movies.poster_image` de TEXT (base64) a BYTEA (binario);
  * cambia `episodes.size` de INTEGER a BIGINT (archivos > 2 GB).

NO elimina tablas, NO elimina columnas, NO modifica datos existentes salvo
la conversion de formato de `poster_image` (base64 texto -> bytea).

Revision ID: 0009_legacy_metadata_alignment
Revises: 0008_merge_heads
Create Date: 2026-11-10
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0009_legacy_metadata_alignment"
down_revision = "0008_merge_heads"
branch_labels = None
depends_on = None


# Metadatos del legacy comunes a peliculas y series.
_LEGACY_METADATA_COLUMNS = (
    ("rated", sa.String(10)),
    ("released", sa.String(50)),
    ("writer", sa.String(1000)),
    ("plot_es", sa.Text()),
    ("metascore", sa.Integer()),
    ("imdb_votes", sa.String(20)),
    ("original_title", sa.String(500)),
    ("budget", sa.String(100)),
    ("tagline", sa.Text()),
    ("popularity_rank", sa.Integer()),
    ("opening_weekend", sa.String(100)),
    ("quality", sa.String(50)),
    ("notes", sa.Text()),
    ("ratings", postgresql.JSONB()),
    ("keywords", postgresql.JSONB()),
    ("filming_locations", postgresql.JSONB()),
    ("full_response", postgresql.JSONB()),
    ("hero_image", sa.LargeBinary()),
)


def upgrade() -> None:
    # --- movies: metadatos comunes del legacy ---
    for name, column_type in _LEGACY_METADATA_COLUMNS:
        op.add_column("movies", sa.Column(name, column_type, nullable=True))

    op.add_column(
        "movies",
        sa.Column(
            "omdb_enriched",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )

    # --- series: mismos metadatos + los que el legacy compartia y V2 no tenia ---
    for name, column_type in _LEGACY_METADATA_COLUMNS:
        op.add_column("series", sa.Column(name, column_type, nullable=True))

    op.add_column(
        "series",
        sa.Column(
            "omdb_enriched",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.add_column("series", sa.Column("director", sa.String(255), nullable=True))
    op.add_column("series", sa.Column("runtime", sa.Integer(), nullable=True))
    op.add_column("series", sa.Column("country", sa.String(100), nullable=True))
    op.add_column("series", sa.Column("language", sa.String(50), nullable=True))
    op.add_column("series", sa.Column("awards", sa.Text(), nullable=True))
    op.add_column("series", sa.Column("box_office", sa.String(100), nullable=True))

    # --- tipos: poster binario y tamanos de archivo grandes ---
    # Los valores actuales son base64 en texto; se decodifican a binario.
    op.execute(
        """
        ALTER TABLE movies
        ALTER COLUMN poster_image TYPE BYTEA
        USING decode(poster_image, 'base64')
        """
    )

    op.alter_column(
        "episodes",
        "size",
        type_=sa.BigInteger(),
        existing_type=sa.Integer(),
        existing_nullable=True,
    )


def downgrade() -> None:
    # Reversion de tipos primero, para poder volver al esquema anterior.
    op.alter_column(
        "episodes",
        "size",
        type_=sa.Integer(),
        existing_type=sa.BigInteger(),
        existing_nullable=True,
    )

    op.execute(
        """
        ALTER TABLE movies
        ALTER COLUMN poster_image TYPE TEXT
        USING encode(poster_image, 'base64')
        """
    )

    for name, _ in reversed(_LEGACY_METADATA_COLUMNS):
        op.drop_column("series", name)
    op.drop_column("series", "omdb_enriched")
    op.drop_column("series", "director")
    op.drop_column("series", "runtime")
    op.drop_column("series", "country")
    op.drop_column("series", "language")
    op.drop_column("series", "awards")
    op.drop_column("series", "box_office")

    for name, _ in reversed(_LEGACY_METADATA_COLUMNS):
        op.drop_column("movies", name)
    op.drop_column("movies", "omdb_enriched")
