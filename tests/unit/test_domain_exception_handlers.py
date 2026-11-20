from adapters.incoming.api.exception_handlers import register_domain_exception_handlers
from fastapi import FastAPI
from fastapi.testclient import TestClient
from src.search.domain.errors import IndexerUnavailableError
from src.shared.exceptions import (
    ContentNotPlayableException,
    DomainException,
    NotFoundException,
    StreamTokenError,
    UnauthorizedException,
    ValidationException,
)
from src.shared.kernel import MediaType
from src.watchlist.domain.exceptions import (
    FavoriteAlreadyExistsException,
    WatchlistItemAlreadyExistsException,
)


def _client() -> TestClient:
    app = FastAPI()
    register_domain_exception_handlers(app)

    @app.get("/domain")
    def raise_domain():
        raise DomainException("domain error")

    @app.get("/not-found")
    def raise_not_found():
        raise NotFoundException("Movie", "123")

    @app.get("/validation")
    def raise_validation():
        raise ValidationException("bad input")

    @app.get("/unauthorized")
    def raise_unauthorized():
        raise UnauthorizedException("nope")

    @app.get("/stream-token")
    def raise_stream_token():
        raise StreamTokenError("bad token")

    @app.get("/not-playable")
    def raise_not_playable():
        raise ContentNotPlayableException("Movie", "123")

    @app.get("/indexer")
    def raise_indexer():
        raise IndexerUnavailableError("prowlarr down", indexer="prowlarr")

    @app.get("/favorite-conflict")
    def raise_favorite():
        raise FavoriteAlreadyExistsException("u1", MediaType.MOVIE, "m1")

    @app.get("/watchlist-conflict")
    def raise_watchlist():
        raise WatchlistItemAlreadyExistsException("u1", MediaType.MOVIE, "m1")

    return TestClient(app, raise_server_exceptions=False)


def test_domain_exception_returns_400():
    response = _client().get("/domain")
    assert response.status_code == 400
    assert response.json()["detail"] == "domain error"
    assert response.json()["type"] == "DomainException"


def test_not_found_exception_returns_404():
    response = _client().get("/not-found")
    assert response.status_code == 404
    assert "Movie" in response.json()["detail"]


def test_validation_exception_returns_422():
    response = _client().get("/validation")
    assert response.status_code == 422
    assert response.json()["detail"] == "bad input"


def test_unauthorized_exception_returns_401():
    response = _client().get("/unauthorized")
    assert response.status_code == 401
    assert response.json()["detail"] == "nope"


def test_stream_token_error_returns_401():
    response = _client().get("/stream-token")
    assert response.status_code == 401
    assert response.json()["type"] == "StreamTokenError"


def test_content_not_playable_returns_422():
    response = _client().get("/not-playable")
    assert response.status_code == 422


def test_indexer_unavailable_returns_503():
    response = _client().get("/indexer")
    assert response.status_code == 503
    assert response.json()["detail"] == "prowlarr down"


def test_duplicate_favorite_returns_409():
    response = _client().get("/favorite-conflict")
    assert response.status_code == 409
    assert response.json()["type"] == "FavoriteAlreadyExistsException"


def test_duplicate_watchlist_returns_409():
    response = _client().get("/watchlist-conflict")
    assert response.status_code == 409
