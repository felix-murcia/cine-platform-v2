"""Límites de capas y de contextos (ADR-024).

Solo se inspeccionan domain y application. KNOWN es la deuda existente: no
admite altas, y al resolver una entrada hay que borrarla.
"""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"
OUTER = ("adapters", "infrastructure", "fastapi", "sqlalchemy", "pydantic")
OUTER += ("httpx", "redis", "starlette")

_CATALOG_MODELS = "src.catalog.domain.models"
KNOWN: set[tuple[str, str]] = {
    # Código sin consumidor en producción (Fase 6).
    ("player/application/dtos/__init__.py", _CATALOG_MODELS),
    ("player/application/use_cases/stream_movie.py", _CATALOG_MODELS),
    (
        "player/application/use_cases/get_home_continue_watching.py",
        "src.catalog.domain.ports.out.repositories",
    ),
    ("recommendations/domain/models/__init__.py", _CATALOG_MODELS),
    # Tarea 5.5.
    ("user/application/use_cases/create_user.py", "pydantic"),
    ("user/application/use_cases/update_user.py", "pydantic"),
}


def _imports(path: Path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            yield node.module


def _is_forbidden(context: str, layer: str, module: str) -> bool:
    parts = module.split(".")
    if parts[0] in OUTER:
        return True
    if parts[0] != "src" or len(parts) < 2:
        return False
    other = parts[1]
    if other not in (context, "shared"):
        return True
    if "adapters" in parts or "bootstrap" in parts:
        return True
    return layer == "domain" and "application" in parts


def _violations() -> set[tuple[str, str]]:
    found = set()
    for path in SRC.rglob("*.py"):
        parts = path.relative_to(SRC).parts
        layer = next((p for p in ("domain", "application") if p in parts), None)
        if parts[0] == "shared" and "kernel" in parts:
            layer = "domain"
        if layer is None:
            continue
        found |= {
            ("/".join(parts), module)
            for module in _imports(path)
            if _is_forbidden(parts[0], layer, module)
        }
    return found


def test_no_hay_violaciones_nuevas():
    assert sorted(_violations() - KNOWN) == []


def test_la_deuda_resuelta_se_borra_de_la_lista():
    assert sorted(KNOWN - _violations()) == []
