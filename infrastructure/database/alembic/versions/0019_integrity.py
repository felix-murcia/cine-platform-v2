"""Integridad de usuarios y episodios (A-17, A-18).

- El nombre de archivo de un episodio deja de ser único (la ruta ya lo es).
- (oauth_provider, oauth_id) es único. Si hay duplicados se detiene sin tocar
  datos: hay que resolverlos a mano.
- user_id referencia a users. NOT VALID: las filas huérfanas que ya existan se
  conservan y la restricción solo obliga a las nuevas. media_id no admite clave
  foránea porque apunta a varias tablas.

Revision ID: 0019_integrity
Revises: 0018_progress_unique
Create Date: 2026-11-26
"""

import sqlalchemy as sa
from alembic import context, op

# revision identifiers, used by Alembic.
revision = "0019_integrity"
down_revision = "0018_progress_unique"
branch_labels = None
depends_on = None

_TABLAS_DE_USUARIO = (
    "progress",
    "favorites",
    "watchlist_items",
    "watch_history",
    "comments",
    "refresh_tokens",
)


def _exigir_oauth_sin_duplicados() -> None:
    duplicados = (
        op.get_bind()
        .execute(
            sa.text(
                "SELECT oauth_provider, oauth_id FROM users "
                "WHERE oauth_id IS NOT NULL "
                "GROUP BY oauth_provider, oauth_id HAVING COUNT(*) > 1"
            )
        )
        .fetchall()
    )
    if duplicados:
        raise RuntimeError(
            f"Hay usuarios OAuth duplicados, resuélvelos antes: {duplicados}"
        )


def upgrade() -> None:
    # Sin conexión no hay datos que revisar; la restricción única los rechaza.
    if not context.is_offline_mode():
        _exigir_oauth_sin_duplicados()

    op.drop_constraint("unique_episodes_filename", "episodes", type_="unique")
    op.create_unique_constraint(
        "uq_users_oauth", "users", ["oauth_provider", "oauth_id"]
    )
    for tabla in _TABLAS_DE_USUARIO:
        op.execute(
            f"ALTER TABLE {tabla} ADD CONSTRAINT fk_{tabla}_user "
            "FOREIGN KEY (user_id) REFERENCES users (id) "
            "ON DELETE CASCADE NOT VALID"
        )


def downgrade() -> None:
    for tabla in _TABLAS_DE_USUARIO:
        op.drop_constraint(f"fk_{tabla}_user", tabla, type_="foreignkey")
    op.drop_constraint("uq_users_oauth", "users", type_="unique")
    # Falla si ya existen nombres de archivo repetidos.
    op.create_unique_constraint("unique_episodes_filename", "episodes", ["filename"])
