"""Los pósters de las series se guardan y se sirven desde la BD (hallazgo 98)."""

from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from src.bootstrap.deps import get_uow
from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.catalog.adapters.incoming import catalog
from src.shared.adapters.incoming.auth_deps import get_current_user
from src.catalog.adapters.persistence.serie_repository import PostgresSerieRepository
from src.catalog.domain.models import PosterImage, Serie

IMAGE = PosterImage(b"imagen", "image/avif")
URL = "https://externo.example/p.jpg"


@pytest.fixture
def client(session):
    app = FastAPI()
    app.include_router(catalog.router)
    app.dependency_overrides[get_uow] = lambda: SqlAlchemyUnitOfWork(session)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id="u1")
    return TestClient(app)


def _save(session, image=IMAGE):
    repo = PostgresSerieRepository(session)
    serie = repo.save(Serie(name="S", path="/s", poster=URL, thumbnail=URL))
    if image:
        repo.save_poster(str(serie.id), image)
    session.expunge_all()
    return repo, str(serie.id)


def test_sirve_la_imagen_guardada_y_revalida_con_etag(client, session):
    _, serie_id = _save(session)
    url = f"/catalog/series/{serie_id}/poster"

    response = client.get(url)
    revalidada = client.get(url, headers={"If-None-Match": response.headers["etag"]})

    assert response.content == IMAGE.content
    assert response.headers["content-type"] == IMAGE.mime
    assert revalidada.status_code == 304


def test_sin_imagen_guardada_responde_404(client, session):
    _, serie_id = _save(session, image=None)

    assert client.get(f"/catalog/series/{serie_id}/poster").status_code == 404
    assert client.get("/catalog/series/no-existe/poster").status_code == 404


@pytest.mark.parametrize("image", [IMAGE, None])
@pytest.mark.parametrize("ruta", ["/catalog/series/{id}", "/catalog/series"])
def test_la_api_nunca_publica_la_url_externa(client, session, image, ruta):
    _, serie_id = _save(session, image=image)

    body = client.get(ruta.format(id=serie_id)).json()
    serie = body.get("items", [body])[0]

    propia = f"/api/v1/catalog/series/{serie_id}/poster" if image else None
    assert (serie["poster"], serie["thumbnail"]) == (propia, None)


@pytest.mark.parametrize(
    ("nueva_url", "conserva"), [(URL, True), ("https://externo.example/b.jpg", False)]
)
def test_cambiar_la_url_del_poster_descarta_la_imagen(session, nueva_url, conserva):
    repo, serie_id = _save(session)
    serie = repo.get_with_episodes(serie_id)
    serie.poster = nueva_url

    repo.update(serie)

    assert (repo.get_poster(serie_id) is not None) is conserva
