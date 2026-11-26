"""Todas las fechas pasan a timestamp con zona (M-18).

Los valores existentes se interpretan como UTC.

Revision ID: 0020_timestamptz
Revises: 0019_integrity
Create Date: 2026-11-26
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0020_timestamptz"
down_revision = "0019_integrity"
branch_labels = None
depends_on = None

_COLUMNAS = {
    "comments": ("created_at", "updated_at"),
    "episodes": ("created_at", "updated_at"),
    "favorites": ("created_at",),
    "movies": ("created_at", "updated_at"),
    "optimization_history": ("created_at", "optimization_end", "optimization_start"),
    "optimization_jobs": ("completed_at", "created_at", "started_at"),
    "progress": ("created_at", "last_watched", "updated_at"),
    "refresh_tokens": ("created_at", "expires_at", "revoked_at"),
    "series": ("created_at", "updated_at"),
    "users": ("created_at", "last_login"),
    "watchlist_items": ("created_at",),
}


def _convertir(tipo: str) -> None:
    for tabla, columnas in _COLUMNAS.items():
        cambios = ", ".join(
            f"ALTER COLUMN {c} TYPE {tipo} USING {c} AT TIME ZONE 'UTC'"
            for c in columnas
        )
        op.execute(f"ALTER TABLE {tabla} {cambios}")


def upgrade() -> None:
    _convertir("timestamptz")


def downgrade() -> None:
    _convertir("timestamp")
