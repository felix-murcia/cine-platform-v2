"""C-12 y M-06: upsert atómico y mark_completed sin efectos sobre la entrada."""

import pytest
from src.player.adapters.persistence.progress_repository import (
    PostgresProgressRepository,
)
from src.player.domain.models import MediaType, Progress
from src.shared.exceptions import NotFoundException


def _progreso(position):
    return Progress(
        user_id="84ab23fe-91d5-5e09-a52c-8ee943b692c8",
        media_type=MediaType.MOVIE,
        media_id="ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c",
        position=position,
        duration=100,
    )


def test_save_sin_id_sobre_la_misma_clave_no_duplica(session):
    """Dos peticiones concurrentes que no vieron la fila de la otra."""
    repo = PostgresProgressRepository(session, auto_commit=False)

    primero = repo.save(_progreso(10))
    segundo = repo.save(_progreso(20))

    assert segundo.id == primero.id
    assert [p.position for p in repo.find_by_user("84ab23fe-91d5-5e09-a52c-8ee943b692c8")] == [20]


def test_mark_completed_no_muta_la_entrada(session):
    repo = PostgresProgressRepository(session, auto_commit=False)
    guardado = repo.save(_progreso(10))

    completado = repo.mark_completed(guardado)

    assert (completado.is_completed, completado.position) == (True, 100)
    assert (guardado.is_completed, guardado.position) == (False, 10)


def test_mark_completed_de_una_fila_inexistente_falla(session):
    repo = PostgresProgressRepository(session, auto_commit=False)

    with pytest.raises(NotFoundException):
        repo.mark_completed(_progreso(10))
