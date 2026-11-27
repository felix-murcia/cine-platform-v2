"""Los fallos tolerados dejan rastro en el log (M-11, §17 de AGENTS.md)."""

import logging
from datetime import UTC, datetime
from unittest.mock import Mock, patch

import pytest
from adapters.config import container
from adapters.outgoing.cache.redis_catalog_cache_adapter import (
    RedisCatalogCacheAdapter,
)
from adapters.outgoing.repositories.postgresql.movie_repository import (
    _data_url_to_bytes,
)
from adapters.outgoing.services.jwt_service import JWTService
from adapters.outgoing.services.omdb_client import OMDBMetadataAdapter
from src.optimizer.application.use_cases.close_optimization_job import (
    CloseOptimizationJobUseCase,
)
from src.optimizer.application.use_cases.estimate_optimization import (
    EstimateOptimizationUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.user.application.use_cases.complete_oauth_login import _decode_jwt_payload
from src.shared.adapters.local_file_system import LocalFileSystem

SECRET = "clave-que-no-debe-aparecer"


@pytest.fixture
def log(caplog):
    caplog.set_level(logging.DEBUG)
    return caplog


def _registrado(log, nivel=logging.WARNING):
    return [r for r in log.records if r.levelno >= nivel]


def test_estimacion_fallida(log):
    encoder = Mock()
    encoder.estimate_size.side_effect = RuntimeError("sin encoder")

    assert EstimateOptimizationUseCase(encoder).execute("/x") == 0
    assert _registrado(log)


def test_duracion_de_trabajo_incalculable(log):
    use_case = CloseOptimizationJobUseCase(Mock(), Mock(), Mock(), files=LocalFileSystem())
    job = OptimizationJob(
        movie_id="1",
        input_path="",
        started_at=datetime.now(),
        completed_at=datetime.now(UTC),
    )

    assert use_case._build_entry(job).optimization_duration_seconds is None
    assert _registrado(log)


def test_token_rechazado(log):
    assert JWTService(secret_key="k" * 32).decode_token("a.b.c") is None
    assert _registrado(log, logging.DEBUG)
    assert "a.b.c" not in log.text


def test_omdb_no_registra_la_clave(log):
    adapter = OMDBMetadataAdapter(api_key=SECRET)
    with patch.object(
        adapter._session, "get", side_effect=RuntimeError(f"?apikey={SECRET}")
    ):
        assert adapter.fetch_metadata("Alien") is None

    assert _registrado(log)
    assert SECRET not in log.text


def test_valor_de_cache_corrupto(log):
    adapter = RedisCatalogCacheAdapter.__new__(RedisCatalogCacheAdapter)

    assert adapter._deserialize("{") is None
    assert _registrado(log)


def test_data_url_de_poster_invalida(log):
    assert _data_url_to_bytes("data:image/avif;base64") == (None, None)
    assert _registrado(log)


def test_payload_de_access_token_ilegible(log):
    assert _decode_jwt_payload("a.%%%%.c") == {}
    assert _registrado(log)




def test_transmission_sin_configurar(log, monkeypatch):
    monkeypatch.setattr(container, "TRANSMISSION_URL", None)
    monkeypatch.setattr(container, "optimization_queue", Mock())
    monkeypatch.setattr(container, "ffmpeg_api_client", Mock())
    service = Mock()
    monkeypatch.setattr(container, "TorrentOptimizerService", service)
    container.torrent_optimizer_service.cache_clear()

    container.torrent_optimizer_service()
    container.torrent_optimizer_service.cache_clear()

    assert service.call_args.kwargs["transmission_client"] is None
    assert _registrado(log)
