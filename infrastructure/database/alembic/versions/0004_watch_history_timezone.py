"""watch_date con zona horaria

Revision ID: 0004_watch_history_timezone
Revises: 0003_favorites_unique
Create Date: 2026-10-30 00:00:00.000000

La columna ``watch_date`` de ``watch_history`` era ``DateTime`` naive
(``datetime.utcnow``) y el repositorio no la mapeaba ni la persistia, con lo
que ``GET /watchlist/history/me`` devolvia una fecha sin zona (o el instante
actual) en lugar del momento real de visualizacion.

Se cambia a ``DateTime(timezone=True)`` (``timestamptz`` en Postgres) para
que el API devuelva ISO 8601 con zona (p. ej. ``...+00:00``) y el frontend
pueda formatearla en hora local sin desplazamientos.
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0004_watch_history_timezone"
down_revision = "0003_favorites_unique"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "watch_history",
        "watch_date",
        type_=sa.DateTime(timezone=True),
        existing_type=sa.DateTime(),
        existing_nullable=False,
        postgresql_using="watch_date AT TIME ZONE 'UTC'",
    )


def downgrade() -> None:
    op.alter_column(
        "watch_history",
        "watch_date",
        type_=sa.DateTime(),
        existing_type=sa.DateTime(timezone=True),
        existing_nullable=False,
    )
