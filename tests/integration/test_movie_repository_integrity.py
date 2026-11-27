"""M-02 y A-16: borrado sin huérfanos y póster original conservado."""

import pytest
from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.comments.adapters.persistence.comment_model import CommentModel
from src.catalog.adapters.persistence.movie_model import MovieModel
from src.player.adapters.persistence.progress_model import ProgressModel
from src.watchlist.adapters.persistence.watchlist_models import (
    FavoriteModel,
    WatchHistoryModel,
    WatchlistItemModel,
)
from src.catalog.application.use_cases.delete_movie import DeleteMovieUseCase
from src.catalog.domain.models import Movie
from src.shared.exceptions import NotFoundException

_REFERENCIAS = (ProgressModel, FavoriteModel, WatchlistItemModel, WatchHistoryModel)


def _pelicula(repo, **campos):
    return repo.save(Movie(title="M", year=2000, path="/m.mkv", **campos))


def test_borrar_pelicula_elimina_sus_referencias_y_respeta_las_demas(session):
    repo = PostgresMovieRepository(session, auto_commit=False)
    borrada = _pelicula(repo)
    for media_id in (str(borrada.id), "otra"):
        for modelo in _REFERENCIAS:
            session.add(modelo(user_id="u", media_type="movie", media_id=media_id))
        session.add(CommentModel(user_id="u", movie_id=media_id, comment_text="c"))
    session.flush()

    DeleteMovieUseCase(repo).execute(str(borrada.id))

    for modelo in _REFERENCIAS:
        assert [r.media_id for r in session.query(modelo)] == ["otra"]
    assert [c.movie_id for c in session.query(CommentModel)] == ["otra"]


def test_borrar_pelicula_inexistente_falla(session):
    repo = PostgresMovieRepository(session, auto_commit=False)

    with pytest.raises(NotFoundException):
        DeleteMovieUseCase(repo).execute("no-existe")


def test_actualizar_no_sustituye_la_url_del_poster_por_la_data_url(session):
    repo = PostgresMovieRepository(session, auto_commit=False)
    movie = _pelicula(repo, poster="https://img/p.jpg")
    modelo = session.get(MovieModel, str(movie.id))
    modelo.poster_image, modelo.poster_mime = b"abc", "image/avif"
    session.flush()

    leida = repo.get_by_id(str(movie.id))
    leida.title = "Nuevo"
    repo.update(leida)

    assert modelo.poster == "https://img/p.jpg"
    assert modelo.poster_image == b"abc"
