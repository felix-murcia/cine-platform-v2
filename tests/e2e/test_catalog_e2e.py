"""Tests E2E - rutas de películas (catálogo)"""
import pytest


@pytest.fixture
def movie_payload():
    return {
        "title": "Dune",
        "year": 2021,
        "genre": "Sci-Fi",
        "path": "/media/dune.mkv",
    }


def test_create_and_list_movies(admin_client, movie_payload):
    resp = admin_client.post("/api/v1/catalog/movies", json=movie_payload)
    assert resp.status_code == 201, resp.text
    movie = resp.json()
    assert movie["id"] is not None
    assert movie["title"] == "Dune"

    resp = admin_client.get("/api/v1/catalog/movies")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert len(data["items"]) == 1
    assert data["items"][0]["title"] == "Dune"


def test_get_movie_by_id(admin_client, movie_payload):
    created = admin_client.post("/api/v1/catalog/movies", json=movie_payload).json()
    movie_id = created["id"]

    resp = admin_client.get(f"/api/v1/catalog/movies/{movie_id}")
    assert resp.status_code == 200
    assert resp.json()["title"] == "Dune"

    resp = admin_client.get("/api/v1/catalog/movies/00000000-0000-0000-0000-000000000000")
    assert resp.status_code == 404


def test_update_movie(admin_client, movie_payload):
    created = admin_client.post("/api/v1/catalog/movies", json=movie_payload).json()
    movie_id = created["id"]

    resp = admin_client.put(
        f"/api/v1/catalog/movies/{movie_id}",
        json={"title": "Dune: Part Two", "year": 2024},
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["title"] == "Dune: Part Two"
    assert resp.json()["year"] == 2024


def test_delete_movie(admin_client, movie_payload):
    created = admin_client.post("/api/v1/catalog/movies", json=movie_payload).json()
    movie_id = created["id"]

    resp = admin_client.delete(f"/api/v1/catalog/movies/{movie_id}")
    assert resp.status_code == 204

    resp = admin_client.get(f"/api/v1/catalog/movies/{movie_id}")
    assert resp.status_code == 404

    resp = admin_client.delete(f"/api/v1/catalog/movies/{movie_id}")
    assert resp.status_code == 404
