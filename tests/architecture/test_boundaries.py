"""Límites de capas y de contextos (ADR-024).

Solo se inspeccionan domain y application.
"""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"
OUTER = ("adapters", "infrastructure", "fastapi", "sqlalchemy", "pydantic")
OUTER += ("httpx", "redis", "starlette")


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
        if parts[0] == "shared" and not {"adapters", "persistence"} & set(parts):
            layer = "domain"
        if layer is None:
            continue
        found |= {
            ("/".join(parts), module)
            for module in _imports(path)
            if _is_forbidden(parts[0], layer, module)
        }
    return found


def test_no_hay_violaciones():
    assert sorted(_violations()) == []


_IO_CALLS = ("os.path.exists", "os.path.isfile", "os.path.isdir", "os.path.getsize")
_IO_CALLS += ("os.walk", "os.listdir", "os.scandir", "os.makedirs", "os.mkdir")
_IO_CALLS += ("os.remove", "os.unlink", "os.rename", "os.replace", "open")


def _io_calls(path: Path):
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name in _IO_CALLS or name.startswith("shutil."):
                yield name


def test_el_interior_no_toca_el_disco():
    found = {
        (str(path.relative_to(SRC)), call)
        for path in SRC.rglob("*.py")
        if {"domain", "application", "kernel"} & set(path.relative_to(SRC).parts)
        for call in _io_calls(path)
    }
    assert sorted(found) == []
