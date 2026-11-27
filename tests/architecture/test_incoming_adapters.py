"""H-02: los adaptadores de entrada no conocen persistencia ni salida."""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parents[2] / "src"
INCOMING = sorted(SRC.glob("*/adapters/incoming/**/*.py"))
FORBIDDEN = ("adapters.outgoing", "adapters.persistence")


def _imports(path: Path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
        elif isinstance(node, ast.Import):
            yield from (alias.name for alias in node.names)


def test_hay_adaptadores_de_entrada():
    assert INCOMING


@pytest.mark.parametrize("path", INCOMING, ids=lambda p: str(p.relative_to(SRC)))
def test_sin_adaptadores_de_salida(path):
    assert [m for m in _imports(path) if any(f in m for f in FORBIDDEN)] == []
