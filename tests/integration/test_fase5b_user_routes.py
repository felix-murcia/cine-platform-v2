"""Tests de integración para Fase 5b de Sprint A: proteccion de rutas de usuario.

Contrato (ADR-016):
- user_id se toma de la sesión, nunca del body/query.
- Rutas con {user_id} en path pasaron a /me.
- user_id en body/query -> 400.
- Comentarios: solo autor o admin (403 si no).
- Sin sesión -> 401. Bearer sin cookie -> funciona (auth sí, CSRF exento).

No toca /auth/refresh, ni logout (Fase 8), ni rutas admin (ya en 5a).
"""
import contextlib
import importlib
import os
import tempfile
from uuid import UUID, uuid4

import src.bootstrap.container as container_module
import pytest
from src.shared.adapters.incoming import auth_deps
from src.bootstrap.deps import get_uow
from fastapi import HTTPException, status
from fastapi.testclient import TestClient
from server import app
from src.comments.domain.models import Comment
from src.player.domain.models import Progress
from src.shared.kernel import MediaType
from src.user.domain.models import User, UserRole
from src.watchlist.domain.models import Favorite, WatchHistory

# ==================== Fake repositories ====================

class FakeProgressRepo:
    def __init__(self):
        self.items = {}
        self._next = 1

    def find_by_user(self, user_id, limit=None, offset=None):
        return [p for p in self.items.values() if str(p.user_id) == user_id]

    def get_by_user_and_media(self, user_id, media_type, media_id):
        for p in self.items.values():
            if str(p.user_id) == user_id and str(p.media_id) == media_id:
                return p
        return None

    def save(self, progress):
        progress.id = uuid4()
        self.items[str(progress.id)] = progress
        return progress

    def mark_completed(self, progress):
        progress.is_completed = True
        progress.position = progress.duration
        self.items[str(progress.id)] = progress
        return progress

    def find_in_progress(self, user_id):
        return [p for p in self.items.values()
                if str(p.user_id) == user_id and not p.is_completed]


class FakeWatchHistoryRepo:
    def __init__(self):
        self.items = {}

    def find_by_user(self, user_id, limit=None, offset=None):
        return [h for h in self.items.values() if str(h.user_id) == user_id]

    def save(self, history):
        self.items[str(history.id)] = history
        return history


class FakeFavoriteRepo:
    def __init__(self):
        self.items = {}

    def find_by_user(self, user_id, limit=None, offset=None):
        return [f for f in self.items.values() if str(f.user_id) == user_id]

    def is_favorite(self, user_id, media_type, media_id):
        for f in self.items.values():
            if (str(f.user_id) == user_id and
                    f.media_type == media_type and str(f.media_id) == media_id):
                return True
        return False

    def save(self, favorite):
        self.items[str(favorite.id)] = favorite
        return favorite

    def delete(self, user_id, media_type, media_id):
        for key, f in list(self.items.items()):
            if (str(f.user_id) == user_id and
                    f.media_type == media_type and str(f.media_id) == media_id):
                del self.items[key]
                return True
        return False


class FakeCommentRepo:
    def __init__(self):
        self.items = {}

    def find_by_id(self, comment_id):
        return self.items.get(comment_id)

    def save(self, comment):
        comment.id = uuid4()
        self.items[str(comment.id)] = comment
        return comment

    def update(self, comment):
        self.items[str(comment.id)] = comment
        return comment

    def delete(self, comment_id):
        return self.items.pop(comment_id, None) is not None

    def find_by_movie(self, movie_id, limit=20, offset=0):
        return [c for c in self.items.values()
                if str(c.movie_id) == movie_id][offset:offset + limit]

    def count_by_movie(self, movie_id):
        return sum(1 for c in self.items.values() if str(c.movie_id) == movie_id)


# ==================== TestClient builder ====================

@contextlib.contextmanager
def _build_client(usuario=None, fake_repos=None):
    """TestClient con get_current_user sobreescrito y repos fijos.

    usuario=None -> sin sesión (get_current_user lanza 401).
    usuario=User(...) -> sesión activa.
    fake_repos: dict {modulo_ruta: {nombre_funcion: fake_instancia}}
    """
    importlib.reload(__import__("src.shared.config", fromlist=["*"]))

    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)

    def get_current_user_fake():
        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="No autenticado",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return usuario

    app.dependency_overrides[auth_deps.get_current_user] = get_current_user_fake

    # Inyectar repos fijos en los módulos de rutas (nombre resuelto en runtime)
    if fake_repos:
        for mod_name, funcs in fake_repos.items():
            mod = importlib.import_module(mod_name)
            for func_name, fake_inst in funcs.items():
                setattr(mod, func_name, lambda _inst=fake_inst: _inst)

    client = TestClient(app)
    try:
        yield client
    finally:
        app.dependency_overrides.clear()
        import os as _os
        _os.unlink(db_path)


# ==================== FakeUoW para rutas ya migradas a UoW (watchlist, player) ====================

class FakeUoW:
    """Unit of Work en memoria con repositorios falsos.

    Sirve para rutas que ya leen de uow.favorites / uow.watch_history /
    uow.progress / uow.movies / uow.comments (watchlist, player y comments
    tras R-002a/b/c). Los tests crean datos directamente en los repos del
    FakeUoW antes de hacer el request, y la ruta los lee del mismo FakeUoW.
    """

    def __init__(self, favorites=None, watch_history=None,
                 progress=None, movies=None, comments=None):
        self.favorites = favorites or FakeFavoriteRepo()
        self.watch_history = watch_history or FakeWatchHistoryRepo()
        self.progress = progress or FakeProgressRepo()
        self.movies = movies or FakeMovieRepo()
        self.comments = comments or FakeCommentRepo()


class FakeMovieRepo:
    """Repositorio de peliculas en memoria para uow.movies."""

    def __init__(self):
        self.items = {}

    def get_by_id(self, media_id):
        return self.items.get(media_id)

    def save(self, movie):
        self.items[str(movie.id)] = movie
        return movie


@contextlib.contextmanager
def _build_client_uow(usuario=None, fake_uow=None):
    """TestClient con get_current_user y get_uow sobreescritos.

    get_uow retorna fake_uow (o uno nuevo con repos en memoria) para que
    las rutas migradas a UoW (watchlist, player) lean/escriban en memoria.
    """
    importlib.reload(__import__("src.shared.config", fromlist=["*"]))

    def get_current_user_fake():
        if usuario is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="No autenticado",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return usuario

    def get_uow_fake():
        return fake_uow or FakeUoW()

    app.dependency_overrides[auth_deps.get_current_user] = get_current_user_fake
    app.dependency_overrides[get_uow] = get_uow_fake

    client = TestClient(app)
    try:
        yield client, fake_uow or FakeUoW()
    finally:
        app.dependency_overrides.clear()


# ==================== Usuarios de prueba ====================

USER_A = User(
    id=uuid4(), email="a@b.c", username="usuario_a",
    role=UserRole.USER, roles=["ROLE_USER"], is_active=True,
)
USER_B = User(
    id=uuid4(), email="b@b.c", username="usuario_b",
    role=UserRole.USER, roles=["ROLE_USER"], is_active=True,
)
ADMIN = User(
    id=uuid4(), email="admin@b.c", username="admin",
    role=UserRole.ADMIN, roles=["ROLE_ADMIN"], is_active=True,
)


# ==================== Watchlist ====================

class TestWatchlistFavorites:
    """POST /watchlist/favorites, GET /watchlist/favorites/me."""

    def test_post_favorito_sin_user_id_usa_sesion(self):
        fake_uow = FakeUoW()
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.post("/api/v1/watchlist/favorites",
                               json={"media_type": "movie", "media_id": "33333333-3333-3333-3333-333333333333"})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text
            data = resp.json()
            assert data["user_id"] == str(USER_A.id)
            assert data["media_id"] == "33333333-3333-3333-3333-333333333333"

    def test_post_favorito_con_user_id_query_es_400(self):
        fake_uow = FakeUoW()
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.post("/api/v1/watchlist/favorites",
                               params={"user_id": "otro"},
                               json={"media_type": "movie", "media_id": "33333333-3333-3333-3333-333333333333"})
            assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.text

    def test_get_favoritos_me_solo_del_usuario_sesion(self):
        fake_uow = FakeUoW()
        # Favorito de A y uno de B (ids distintos para no colisionar)
        fav_a = Favorite(user_id=USER_A.id, media_type=MediaType.MOVIE,
                         media_id=uuid4())
        fav_a.id = uuid4()
        fav_b = Favorite(user_id=USER_B.id, media_type=MediaType.MOVIE,
                         media_id=uuid4())
        fav_b.id = uuid4()
        fake_uow.favorites.save(fav_a)
        fake_uow.favorites.save(fav_b)
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.get("/api/v1/watchlist/favorites/me")
            assert resp.status_code == status.HTTP_200_OK, resp.text
            data = resp.json()
            assert all(d["user_id"] == str(USER_A.id) for d in data)
            assert len(data) == 1

    def test_sin_sesion_es_401(self):
        fake_uow = FakeUoW()
        with _build_client_uow(usuario=None, fake_uow=fake_uow) as (client, _):
            resp = client.get("/api/v1/watchlist/favorites/me")
            assert resp.status_code == status.HTTP_401_UNAUTHORIZED, resp.text


class TestWatchlistHistory:
    """GET /watchlist/history/me, POST /watchlist/history."""

    def test_get_history_me(self):
        fake_uow = FakeUoW()
        h = WatchHistory(user_id=USER_A.id, media_type=MediaType.MOVIE,
                         media_id=uuid4(), duration_watched=100)
        fake_uow.watch_history.save(h)
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.get("/api/v1/watchlist/history/me")
            assert resp.status_code == status.HTTP_200_OK, resp.text

    def test_post_history_sin_user_id_usa_sesion(self):
        fake_uow = FakeUoW()
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.post("/api/v1/watchlist/history",
                               params={"media_type": "movie",
                                       "media_id": "33333333-3333-3333-3333-333333333333",
                                       "duration_watched": 50})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text
            data = resp.json()
            assert data["user_id"] == str(USER_A.id)

    def test_post_history_con_user_id_query_es_400(self):
        repo = FakeWatchHistoryRepo()
        with _build_client(usuario=USER_A,
                           fake_repos={
                               "src.watchlist.adapters.incoming.watchlist":
                                   {"watch_history_repository": repo},
                           }) as client:
            resp = client.post("/api/v1/watchlist/history",
                               params={"user_id": "otro",
                                       "media_type": "movie",
                                       "media_id": "33333333-3333-3333-3333-333333333333"})
            assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.text


# ==================== Player / Progreso ====================

class TestPlayerProgress:
    """Rutas de progreso del reproductor."""

    def test_post_progreso_sin_user_id_usa_sesion(self):
        fake_uow = FakeUoW()
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.post("/api/v1/player/progress",
                               json={"media_type": "movie", "media_id": "ca996425-384f-58b0-8c25-be950041619d",
                                     "position": 120})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text
            data = resp.json()
            assert data["user_id"] == str(USER_A.id)
            assert data["media_id"] == "ca996425-384f-58b0-8c25-be950041619d"

    def test_post_progreso_con_user_id_body_es_400(self):
        repo = FakeProgressRepo()
        with _build_client(usuario=USER_A,
                           fake_repos={
                               "src.player.adapters.incoming.player":
                                   {"progress_repository": repo},
                           }) as client:
            resp = client.post("/api/v1/player/progress",
                               json={"media_type": "movie", "media_id": "ca996425-384f-58b0-8c25-be950041619d",
                                     "user_id": str(uuid4())})
            assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.text

    def test_get_progreso_me(self):
        fake_uow = FakeUoW()
        p = Progress(user_id=USER_A.id, media_type=MediaType.MOVIE,
                     media_id=uuid4(), position=50)
        fake_uow.progress.save(p)
        p_b = Progress(user_id=USER_B.id, media_type=MediaType.MOVIE,
                       media_id=uuid4(), position=10)
        fake_uow.progress.save(p_b)
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.get("/api/v1/player/progress/me")
            assert resp.status_code == status.HTTP_200_OK, resp.text
            data = resp.json()
            assert all(d["user_id"] == str(USER_A.id) for d in data)

    def test_continue_watching_me(self):
        fake_uow = FakeUoW()
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.get("/api/v1/player/continue-watching/me")
            assert resp.status_code == status.HTTP_200_OK, resp.text


# ==================== Comments ====================

class TestComments:
    """Rutas de comentarios con autoría."""

    def _crear_comentario(self, repo, user_id, comment_id=None, movie_id="ca996425-384f-58b0-8c25-be950041619d",
                          texto="hola"):
        c = Comment(
            id=comment_id or uuid4(),
            user_id=user_id,
            username="u",
            movie_id=uuid4(),
            movie_title="Película",
            comment_text=texto,
        )
        repo.items[str(c.id)] = c
        return c

    def test_post_comentario_autor_es_sesion(self):
        fake_uow = FakeUoW()
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.post("/api/v1/comments",
                               json={"movie_id": "ca996425-384f-58b0-8c25-be950041619d",
                                     "movie_title": "Peli",
                                     "comment_text": "buena"})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text
            data = resp.json()
            assert data["user_id"] == str(USER_A.id)
            assert data["username"] == USER_A.username

    def test_post_comentario_con_user_id_body_es_400(self):
        repo = FakeCommentRepo()
        with _build_client(usuario=USER_A,
                           fake_repos={
                               "src.comments.adapters.incoming.comments":
                                   {"comment_repository": repo},
                           }) as client:
            resp = client.post("/api/v1/comments",
                               json={"user_id": str(USER_B.id),
                                     "movie_id": "ca996425-384f-58b0-8c25-be950041619d",
                                     "comment_text": "buena"})
            assert resp.status_code == status.HTTP_400_BAD_REQUEST, resp.text

    def test_put_comentario_ajeno_no_admin_es_403(self):
        fake_uow = FakeUoW()
        c = Comment(
            id=uuid4(), user_id=USER_A.id, username="u",
            movie_id=uuid4(), movie_title="Película", comment_text="original",
        )
        fake_uow.comments.items[str(c.id)] = c
        with _build_client_uow(usuario=USER_B, fake_uow=fake_uow) as (client, _):
            resp = client.put(f"/api/v1/comments/{c.id}",
                              json={"comment_text": "modificado",
                                    "movie_id": "ca996425-384f-58b0-8c25-be950041619d", "movie_title": "Peli"})
            assert resp.status_code == status.HTTP_403_FORBIDDEN, resp.text

    def test_delete_comentario_ajeno_no_admin_es_403(self):
        fake_uow = FakeUoW()
        c = Comment(
            id=uuid4(), user_id=USER_A.id, username="u",
            movie_id=uuid4(), movie_title="Película", comment_text="original",
        )
        fake_uow.comments.items[str(c.id)] = c
        with _build_client_uow(usuario=USER_B, fake_uow=fake_uow) as (client, _):
            resp = client.delete(f"/api/v1/comments/{c.id}")
            assert resp.status_code == status.HTTP_403_FORBIDDEN, resp.text

    def test_delete_comentario_ajeno_por_admin_es_204(self):
        fake_uow = FakeUoW()
        c = Comment(
            id=uuid4(), user_id=USER_A.id, username="u",
            movie_id=uuid4(), movie_title="Película", comment_text="original",
        )
        fake_uow.comments.items[str(c.id)] = c
        with _build_client_uow(usuario=ADMIN, fake_uow=fake_uow) as (client, _):
            resp = client.delete(f"/api/v1/comments/{c.id}")
            assert resp.status_code == status.HTTP_204_NO_CONTENT, resp.text

    def test_put_comentario_propio_es_200(self):
        fake_uow = FakeUoW()
        c = Comment(
            id=uuid4(), user_id=USER_A.id, username="u",
            movie_id=uuid4(), movie_title="Película", comment_text="original",
        )
        fake_uow.comments.items[str(c.id)] = c
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.put(f"/api/v1/comments/{c.id}",
                              json={"comment_text": "modificado",
                                    "movie_id": "ca996425-384f-58b0-8c25-be950041619d", "movie_title": "Peli"})
            assert resp.status_code == status.HTTP_200_OK, resp.text
            assert resp.json()["comment_text"] == "modificado"

    def test_put_comentario_propio_con_user_id_string_de_bd_es_200(self):
        """Regresion B6: el repositorio Postgres devuelve `user_id` como str,
        mientras `current_user.id` es UUID. La autoria debe compararlos aunque
        los tipos difieran (antes comparaba str == UUID y siempre daba False).
        """
        fake_uow = FakeUoW()
        c = Comment(
            id=uuid4(), user_id=str(USER_A.id), username="u",
            movie_id=uuid4(), movie_title="Película", comment_text="original",
        )
        fake_uow.comments.items[str(c.id)] = c
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.put(f"/api/v1/comments/{c.id}",
                              json={"comment_text": "modificado",
                                    "movie_id": "ca996425-384f-58b0-8c25-be950041619d", "movie_title": "Peli"})
            assert resp.status_code == status.HTTP_200_OK, resp.text

    def test_delete_comentario_propio_con_user_id_string_de_bd_es_204(self):
        """Misma regresion que el PUT, en la ruta de borrado."""
        fake_uow = FakeUoW()
        c = Comment(
            id=uuid4(), user_id=str(USER_A.id), username="u",
            movie_id=uuid4(), movie_title="Película", comment_text="original",
        )
        fake_uow.comments.items[str(c.id)] = c
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            resp = client.delete(f"/api/v1/comments/{c.id}")
            assert resp.status_code == status.HTTP_204_NO_CONTENT, resp.text

    def test_sin_sesion_es_401_en_todas_las_rutas_de_usuario(self):
        repo = FakeCommentRepo()
        rutas = [
            ("POST", "/api/v1/comments", {"movie_id": "ca996425-384f-58b0-8c25-be950041619d", "comment_text": "x"}),
            ("PUT", "/api/v1/comments/x", {"movie_id": "ca996425-384f-58b0-8c25-be950041619d", "comment_text": "x"}),
            ("DELETE", "/api/v1/comments/x", None),
        ]
        for metodo, path, body in rutas:
            with _build_client(usuario=None,
                               fake_repos={
                                   "src.comments.adapters.incoming.comments":
                                       {"comment_repository": repo},
                               }) as client:
                kwargs = {"json": body} if body is not None else {}
                resp = client.request(metodo, path, **kwargs)
                assert resp.status_code == status.HTTP_401_UNAUTHORIZED, (
                    f"{metodo} {path} esperaba 401, obtuvo {resp.status_code}"
                )


# ==================== Bearer sin cookie ====================

class TestBearerSinCookie:
    """Bearer sin cookie de sesión: auth sí, CSRF exento."""

    def test_bearer_puedes_crear_favorito_sin_csrf(self):
        fake_uow = FakeUoW()
        # get_current_user devuelve USER_A aunque no haya cookie (simula Bearer).
        with _build_client_uow(usuario=USER_A, fake_uow=fake_uow) as (client, _):
            # Sin cookies, sin cabecera X-CSRF-Token.
            resp = client.post("/api/v1/watchlist/favorites",
                               json={"media_type": "movie", "media_id": "33333333-3333-3333-3333-333333333333"})
            assert resp.status_code == status.HTTP_201_CREATED, resp.text
