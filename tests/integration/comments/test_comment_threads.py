"""M-05: hilos de comentarios coherentes."""

import pytest
from src.comments.adapters.persistence.comment_repository import (
    PostgresCommentRepository,
)
from src.comments.application.use_cases.create_comment import (
    CreateCommentPayload,
    CreateCommentUseCase,
)
from src.shared.exceptions import ValidationException


@pytest.fixture
def repo(session):
    return PostgresCommentRepository(session, auto_commit=False)


def _crear(repo, parent=None, movie_id="ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c"):
    return CreateCommentUseCase(repo).execute(
        CreateCommentPayload(
            user_id="84ab23fe-91d5-5e09-a52c-8ee943b692c8",
            movie_id=movie_id,
            comment_text="texto",
            parent_comment_id=parent,
        )
    )


def test_replies_count_sigue_a_las_respuestas(repo):
    padre = _crear(repo)
    hija = _crear(repo, parent=padre.id)
    _crear(repo, parent=padre.id)
    assert repo.find_by_id(str(padre.id)).replies_count == 2

    repo.delete(str(hija.id))

    assert repo.find_by_id(str(padre.id)).replies_count == 1


def test_borrar_un_comentario_borra_todo_su_hilo(repo):
    padre = _crear(repo)
    hija = _crear(repo, parent=padre.id)
    nieta = _crear(repo, parent=hija.id)

    repo.delete(str(padre.id))

    assert [repo.find_by_id(str(c.id)) for c in (padre, hija, nieta)] == [None] * 3


@pytest.mark.parametrize("movie_id", ["ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c", "b9c97679-694c-5a4a-93ef-f03a1d04d42d"])
def test_padre_inexistente_o_de_otra_pelicula_se_rechaza(repo, movie_id):
    padre = "no-existe" if movie_id == "ecb62ab8-f5aa-5a0e-bd79-ea2d50600a9c" else _crear(repo).id

    with pytest.raises(ValidationException):
        _crear(repo, parent=padre, movie_id=movie_id)


def test_update_persiste_spoiler_y_marca_de_edicion(repo):
    comentario = _crear(repo)
    comentario.update_is_spoiler(True)

    repo.update(comentario)
    leido = repo.find_by_id(str(comentario.id))

    assert (leido.is_spoiler, leido.is_edited) == (True, True)
    assert leido.created_at.utcoffset() is not None
    assert leido.created_at < _crear(repo).created_at
