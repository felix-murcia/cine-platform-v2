"""H-02: los adaptadores de entrada no conocen persistencia ni salida."""

import ast
from pathlib import Path

import pytest

INCOMING = Path("adapters/incoming")
FORBIDDEN = ("adapters.outgoing", "infrastructure")
# deps.py es parte de la composición: construye la unidad de trabajo por petición.
COMPOSITION = {INCOMING / "api/v1/deps.py"}


def _imports(path: Path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
        elif isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)


@pytest.mark.parametrize(
    "path", sorted(set(INCOMING.rglob("*.py")) - COMPOSITION), ids=str
)
def test_sin_adaptadores_de_salida(path):
    assert [m for m in _imports(path) if m.startswith(FORBIDDEN)] == []
