"""Añade metadata_source a series (C-10).

Las filas existentes quedan como 'local': la siguiente sincronización las
consulta una vez más y guarda el resultado.

Revision ID: 0017_serie_metadata_source
Revises: 0016_optimization_history
Create Date: 2026-11-26
"""

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0017_serie_metadata_source"
down_revision = "0016_optimization_history"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "series",
        sa.Column(
            "metadata_source",
            sa.String(length=50),
            nullable=False,
            server_default="local",
        ),
    )


def downgrade() -> None:
    op.drop_column("series", "metadata_source")
