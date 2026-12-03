"""C-12 y M-06: upsert atómico y mark_completed sin efectos sobre la entrada."""

from dataclasses import replace

import pytest
from src.player.adapters.persistence.progress_repository import (
    PostgresProgressRepository,
)
from src.player.application.use_cases.unwatch import UnwatchUseCase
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


def test_porcentaje_solo_de_las_peliculas_a_medias(session):
    repo = PostgresProgressRepository(session, auto_commit=False)
    user = "84ab23fe-91d5-5e09-a52c-8ee943b692c8"
    casos = [
        ("11111111-1111-1111-1111-111111111111", MediaType.MOVIE, 250, False),
        ("22222222-2222-2222-2222-222222222222", MediaType.MOVIE, 10, False),
        ("33333333-3333-3333-3333-333333333333", MediaType.MOVIE, 950, True),
        ("44444444-4444-4444-4444-444444444444", MediaType.SERIE, 250, False),
    ]
    for media_id, media_type, position, completed in casos:
        repo.save(
            Progress(
                user_id=user,
                media_type=media_type,
                media_id=media_id,
                position=position,
                duration=1000,
                is_completed=completed,
            )
        )

    assert repo.get_movie_progress_percents(user) == {
        "11111111-1111-1111-1111-111111111111": 25
    }


def test_desmarcar_borra_solo_el_progreso_de_ese_usuario_y_contenido(session):
    """Tarea 16: queda como nunca vista, sin punto de reanudación."""
    repo = PostgresProgressRepository(session, auto_commit=False)
    propio = repo.save(_progreso(95))
    ajeno = repo.save(
        replace(_progreso(40), user_id="11111111-1111-1111-1111-111111111111")
    )
    args = (str(propio.user_id), MediaType.MOVIE, str(propio.media_id))

    UnwatchUseCase(repo).execute(*args)
    UnwatchUseCase(repo).execute(*args)  # repetir no falla

    assert repo.get_by_user_and_media(*args) is None
    assert repo.find_by_user(str(ajeno.user_id)) != []
