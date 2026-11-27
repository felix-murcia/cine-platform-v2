"""Las migraciones se pueden volcar a SQL sin base de datos."""

import os
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def test_alembic_genera_el_sql_en_modo_offline():
    entorno = os.environ | {"DATABASE_URL": "postgresql://x:x@localhost/x"}

    proceso = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head", "--sql"],
        cwd=RAIZ,
        env=entorno,
        capture_output=True,
        text=True,
        timeout=60,
    )

    assert proceso.returncode == 0, proceso.stderr[-600:]
    assert "uq_users_oauth" in proceso.stdout
    assert "propuestas" in proceso.stdout
