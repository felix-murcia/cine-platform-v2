# infrastructure/database/alembic/env.py
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context
import os
import sys

# Make the project root importable so `infrastructure.database.models` resolves.
sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)

# this is the Alembic Config object
config = context.config

# Interpret the config file for Python logging.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Add your model's MetaData object here for 'autogenerate' support.
# Import the SQLAlchemy declarative Base and every model module so their
# tables are registered on `Base.metadata` before autogenerate runs.
from infrastructure.database.models.base import Base  # noqa: E402
import infrastructure.database.models  # noqa: F401  (registers all models)

target_metadata = Base.metadata


def get_url():
    """Get database URL from environment (defaults to local SQLite for dev)."""
    return os.getenv(
        "DATABASE_URL",
        "sqlite:///./cine_platform_dev.db",
    )


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            # 0021 actualiza filas que 0020 reescribe: en la misma transacción
            # PostgreSQL volvería a comprobar las FK NOT VALID de las huérfanas.
            transaction_per_migration=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
