"""Hallazgos de la revisión de la Fase 3."""

import asyncio
from datetime import timedelta
from unittest.mock import AsyncMock, MagicMock

import pytest
from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.player.adapters.persistence.progress_repository import (
    PostgresProgressRepository,
)
from src.user.adapters.persistence.refresh_token_repository import (
    PostgresRefreshTokenRepository,
)
from src.catalog.application.services.movie_sync_processor import MovieSyncProcessor
from src.catalog.domain.models import Movie
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.player.domain.models import MediaType, Progress
from src.shared.kernel.clock import utcnow
from src.shared.adapters.local_file_system import LocalFileSystem


@pytest.mark.parametrize("nuevo", ["otra/Alien-(1979).mkv", "x/Alien-(1979).mp4"])
def test_pelicula_movida_o_renombrada_conserva_su_id(session, tmp_path, nuevo):
    repo = PostgresMovieRepository(session, auto_commit=False)
    anterior = repo.save(
        Movie(
            title=MediaFilenameParser().parse_movie("Alien-(1979).mkv").title,
            year=1979,
            path=str(tmp_path / "x/Alien-(1979).mkv"),
            filename="Alien-(1979).mkv",
        )
    )
    destino = tmp_path / nuevo
    destino.parent.mkdir(parents=True)
    destino.touch()
    metadatos = MagicMock(fetch_metadata=AsyncMock(return_value=None))
    processor = MovieSyncProcessor(
        repo,
        repo,
        metadatos,
        MagicMock(),
        MediaFilenameParser(),
        lambda path: None,
        lambda error: False,
        lambda writer: None,
        poster_delay_seconds=0, files=LocalFileSystem())

    asyncio.run(processor.sync_single_movie(str(destino), MagicMock()))

    movida = repo.get_by_id(str(anterior.id))
    assert (movida.path, movida.filename) == (str(destino), destino.name)
    assert len(repo.list_all()) == 1


def test_una_escritura_atrasada_no_deshace_el_completado(session):
    repo = PostgresProgressRepository(session, auto_commit=False)
    datos = {
        "user_id": "84ab23fe-91d5-5e09-a52c-8ee943b692c8",
        "media_type": MediaType.MOVIE,
        "media_id": "ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c",
        "duration": 100,
    }
    repo.save(Progress(**datos, position=95, is_completed=True, watch_count=2))

    guardado = repo.save(Progress(**datos, position=10))

    assert (guardado.position, guardado.is_completed, guardado.watch_count) == (
        10,
        True,
        2,
    )


def test_rotar_un_token_sin_usuario_no_emite_otro(session):
    repo = PostgresRefreshTokenRepository(session, auto_commit=False)
    token = repo.save("no-existe", "jti", "familia", utcnow() + timedelta(days=1))

    assert repo.rotate(token, 1) is None
