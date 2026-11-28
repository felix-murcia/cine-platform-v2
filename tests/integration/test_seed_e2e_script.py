"""Hallazgo 25: el seed E2E encaja con las migraciones, en un esquema desechable."""

import subprocess
import sys
from pathlib import Path

import pytest
from scripts import seed_e2e
from sqlalchemy import text

SCHEMA = "seed_e2e_test"
RAIZ = Path(__file__).resolve().parents[2]


@pytest.fixture
def esquema(engine, monkeypatch):
    """Migra un esquema propio, como hace `start_e2e.sh` con su base."""
    url = engine.url.set(drivername="postgresql").render_as_string(hide_password=False)
    with engine.begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {SCHEMA}"))
    try:
        monkeypatch.setenv("DATABASE_URL", url)
        # libpq aplica PGOPTIONS a Alembic y al script por igual.
        monkeypatch.setenv("PGOPTIONS", f"-c search_path={SCHEMA}")
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"], cwd=RAIZ, check=True
        )
        yield SCHEMA
    finally:
        with engine.begin() as connection:
            connection.execute(text(f"DROP SCHEMA {SCHEMA} CASCADE"))


def test_sembrar_dos_veces_deja_los_mismos_datos(engine, esquema):
    seed_e2e.main()
    seed_e2e.main()

    with engine.connect() as connection:
        total = {
            tabla: connection.scalar(text(f"SELECT COUNT(*) FROM {esquema}.{tabla}"))
            for tabla in ("users", "movies", "comments")
        }

    assert total == {"users": 3, "movies": 1, "comments": 2}
