"""movie.size a BigInteger

La columna ``size`` de ``movies`` era ``Integer`` (máx 2.147.483.647 bytes)
y los archivos de video de más de ~2 GB provocaban
``NumericValueOutOfRange: integer out of range`` al insertar.

Se cambia a ``BigInteger`` para admitir archivos de cualquier tamano.
"""
import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision = "0005_movie_size_bigint"
down_revision = "0004_watch_history_timezone"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "movies",
        "size",
        type_=sa.BigInteger(),
        existing_type=sa.Integer(),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "movies",
        "size",
        type_=sa.Integer(),
        existing_type=sa.BigInteger(),
        existing_nullable=True,
    )
