"""Estructura de destino de ADR-024: todo el código vive en src/."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_no_hay_codigo_fuera_de_src_salvo_alembic():
    outside = [
        str(path.relative_to(ROOT))
        for top in ("adapters", "infrastructure")
        for path in (ROOT / top).rglob("*.py")
        if path.relative_to(ROOT).parts[:3] != ("infrastructure", "database", "alembic")
    ]
    assert sorted(outside) == []
