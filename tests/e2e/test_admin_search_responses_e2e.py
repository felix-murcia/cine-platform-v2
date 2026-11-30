"""Respuestas de /admin/jobs, auto-sync de subtítulos y búsqueda de catálogo."""

from datetime import datetime
from unittest.mock import patch

from src.bootstrap import session as session_module
from src.catalog.adapters.persistence.movie_model import MovieModel
from src.catalog.adapters.persistence.serie_model import SerieModel
from src.optimizer.adapters.persistence.optimization_history_model import (
    OptimizationHistoryModel,
)
from src.optimizer.adapters.persistence.optimization_job_model import (
    OptimizationJobModel,
)
from src.player.application.use_cases.auto_sync_subtitles import (
    AutoSyncSubtitlesUseCase,
)

_CUANDO = datetime(2026, 1, 2, 3, 4, 5)
_SIN_TAMANOS = dict.fromkeys(
    (
        "original_size_bytes",
        "optimized_size_bytes",
        "compression_ratio",
        "duration_seconds",
    )
)


def _guardar(*filas):
    with session_module._Session() as session:
        session.add_all(filas)
        session.commit()


def _pelicula():
    return MovieModel(id="ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c", title="Alfa", year=2001, path="/a.mp4", filename="a")


def test_jobs_activos(admin_client):
    _guardar(
        OptimizationJobModel(
            id="c4c4c555-55f1-5c55-8bb8-b8ddc75c5580",
            movie_id="ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c",
            status="running",
            profile="balanced",
            created_at=_CUANDO,
        )
    )

    respuesta = admin_client.get("/api/v1/admin/jobs?active=true")

    assert respuesta.json() == {
        "success": True,
        "jobs": [
            {
                "id": "c4c4c555-55f1-5c55-8bb8-b8ddc75c5580",
                "name": "c4c4c555-55f1-5c55-8bb8-b8ddc75c5580",
                "category": "movie",
                "status": "running",
                "progress": 0.0,
                "created_at": "2026-01-02T03:04:05",
                **_SIN_TAMANOS,
            }
        ],
    }


def test_historial_de_optimizaciones(admin_client):
    _guardar(
        OptimizationHistoryModel(
            id="b9a084d6-3263-5cd5-86e2-c8c483a363cb",
            job_id="c4c4c555-55f1-5c55-8bb8-b8ddc75c5580",
            torrent_name="Torrent",
            status="completed",
            created_at=_CUANDO,
            original_size_bytes=100,
            file_size_bytes=40,
            compression_ratio=60.0,
            optimization_duration_seconds=7,
        )
    )

    respuesta = admin_client.get("/api/v1/admin/jobs?history=true")

    assert respuesta.json()["jobs"] == [
        {
            "id": "b9a084d6-3263-5cd5-86e2-c8c483a363cb",
            "name": "Torrent",
            "category": "movie",
            "status": "completed",
            "progress": 0.0,
            "created_at": "2026-01-02T03:04:05",
            "original_size_bytes": 100,
            "optimized_size_bytes": 40,
            "compression_ratio": 60.0,
            "duration_seconds": 7,
        }
    ]


def _auto_sync(admin_client, **ejecucion):
    with patch.object(AutoSyncSubtitlesUseCase, "execute", **ejecucion):
        return admin_client.post(
            "/api/v1/admin/subtitles/auto-sync", json={"movie_id": "ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c"}
        )


def test_auto_sync_de_subtitulos(admin_client):
    assert _auto_sync(admin_client, return_value="x").status_code == 404

    _guardar(_pelicula())

    assert _auto_sync(admin_client, return_value="x").json() == {
        "success": True,
        "movie_id": "ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c",
        "media_type": "movie",
        "language": "es",
    }
    assert _auto_sync(admin_client, return_value=None).status_code == 404
    assert _auto_sync(admin_client, side_effect=RuntimeError).status_code == 500


def test_busqueda_de_catalogo(admin_client):
    _guardar(_pelicula(), SerieModel(id="cb32974c-66d7-5c16-8c97-b096a3d2a8f9", name="Alfa serie", path="/s"))

    pelicula, serie = admin_client.get("/api/v1/search?q=alfa").json()

    assert pelicula == {
        "type": "movie",
        "id": "ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c",
        "title": "Alfa",
        "year": 2001,
        "source": "catalog",
        **dict.fromkeys(
            ("thumbnail", "duration", "size", "genre", "director", "imdb_rating")
        ),
    }
    assert serie.keys() == {
        "type",
        "id",
        "title",
        "year_start",
        "year_end",
        "thumbnail",
        "total_seasons",
        "genre",
        "imdb_rating",
        "source",
    }
    assert (serie["type"], serie["id"], serie["title"]) == (
        "serie",
        "cb32974c-66d7-5c16-8c97-b096a3d2a8f9",
        "Alfa serie",
    )
