"""Límites entre contextos en los adaptadores (ADR-028)."""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"

# Excepción: las estadísticas solo leen los modelos de otros contextos.
ESTADISTICAS = {
    (
        "administration/adapters/persistence/admin_repository.py",
        "src.catalog.adapters.persistence.movie_model",
    ),
    (
        "administration/adapters/persistence/admin_repository.py",
        "src.catalog.adapters.persistence.serie_model",
    ),
    (
        "administration/adapters/persistence/admin_repository.py",
        "src.optimizer.adapters.persistence.optimization_history_model",
    ),
    (
        "administration/adapters/persistence/admin_repository.py",
        "src.user.adapters.persistence.user_model",
    ),
}

# Deuda pendiente: solo puede disminuir.
DEUDA = {
    (
        "administration/adapters/incoming/admin.py",
        "src.catalog.application.use_cases.sync_catalog",
    ),
    (
        "administration/adapters/incoming/admin.py",
        "src.catalog.domain.services.media_filename_parser",
    ),
    (
        "administration/adapters/incoming/admin.py",
        "src.optimizer.application.use_cases.list_optimization_history",
    ),
    (
        "administration/adapters/incoming/admin.py",
        "src.optimizer.domain.models",
    ),
    (
        "administration/adapters/incoming/admin.py",
        "src.player.application.use_cases.auto_sync_subtitles",
    ),
    (
        "administration/adapters/incoming/admin.py",
        "src.player.domain.models",
    ),
    (
        "administration/adapters/incoming/admin.py",
        "src.player.domain.ports.out.services",
    ),
    (
        "administration/adapters/incoming/admin.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "catalog/adapters/incoming/catalog.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "catalog/adapters/incoming/catalog.py",
        "src.user.domain.models",
    ),
    (
        "catalog/adapters/persistence/movie_repository.py",
        "src.comments.adapters.persistence.comment_model",
    ),
    (
        "catalog/adapters/persistence/movie_repository.py",
        "src.player.adapters.persistence.progress_model",
    ),
    (
        "catalog/adapters/persistence/movie_repository.py",
        "src.watchlist.adapters.persistence.watchlist_models",
    ),
    (
        "comments/adapters/incoming/comments.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "comments/adapters/incoming/comments.py",
        "src.user.domain.models",
    ),
    (
        "download/adapters/incoming/download.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "download/adapters/persistence/download_trace_repository.py",
        "src.optimizer.adapters.persistence.optimization_job_model",
    ),
    (
        "download/adapters/persistence/download_trace_repository.py",
        "src.optimizer.domain.ports.out",
    ),
    (
        "optimizer/adapters/incoming/optimizer.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "optimizer/adapters/incoming/optimizer_history.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "player/adapters/incoming/cast.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "player/adapters/incoming/player.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "player/adapters/incoming/player.py",
        "src.user.domain.models",
    ),
    (
        "player/adapters/incoming/stream.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "proposals/adapters/incoming/proposals.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "search/adapters/incoming/search.py",
        "src.catalog.application.use_cases.search",
    ),
    (
        "search/adapters/incoming/search.py",
        "src.catalog.domain.models",
    ),
    (
        "search/adapters/incoming/search.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "search/adapters/incoming/search.py",
        "src.user.domain.ports.out.services",
    ),
    (
        "watchlist/adapters/incoming/watchlist.py",
        "src.user.adapters.incoming.auth_deps",
    ),
    (
        "watchlist/adapters/incoming/watchlist.py",
        "src.user.domain.models",
    ),
}


def _imports_ajenos() -> set[tuple[str, str]]:
    found = set()
    for path in SRC.glob("*/adapters/**/*.py"):
        relative = path.relative_to(SRC)
        context = relative.parts[0]
        if context == "shared":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            elif isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            else:
                continue
            found |= {
                (relative.as_posix(), module)
                for module in modules
                if module.startswith("src.")
                and module.split(".")[1] not in (context, "shared", "bootstrap")
            }
    return found


def test_no_aparecen_imports_nuevos_entre_contextos():
    assert sorted(_imports_ajenos() - ESTADISTICAS - DEUDA) == []


def test_las_listas_no_conservan_imports_ya_eliminados():
    assert sorted((ESTADISTICAS | DEUDA) - _imports_ajenos()) == []


def test_cada_contexto_declara_sus_esquemas_http():
    assert not (SRC / "shared" / "adapters" / "schemas.py").exists()
