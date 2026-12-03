"""Qué exige cada ruta: sesión, rol de administrador y CSRF.

La tabla fija el estado actual; un cambio de protección debe ser deliberado.
"""

from fastapi.routing import APIRoute
from server import app

GUARDS = {
    "get_current_user": "sesion",
    "require_admin": "admin",
    "require_csrf": "csrf",
    "require_admin_for_torrents": "admin_si_torrents",
}


def _routes(routes, prefix=""):
    for route in routes:
        if isinstance(route, APIRoute):
            yield prefix + route.path, route


def _guards(dependant):
    for child in dependant.dependencies:
        name = getattr(child.call, "__name__", "")
        if name in GUARDS:
            yield GUARDS[name]
        yield from _guards(child)


def _actual() -> dict[str, str]:
    return {
        f"{method} {path}": " ".join(sorted(set(_guards(route.dependant))))
        for path, route in _routes(app.routes)
        for method in route.methods
    }


PROTECCION = {
    "GET /": "",
    "GET /api/v1/admin/downloads/health": "admin sesion",
    "GET /api/v1/admin/jobs": "admin sesion",
    "GET /api/v1/admin/propuestas": "admin sesion",
    "DELETE /api/v1/admin/propuestas/{propuesta_id}": "admin csrf sesion",
    "PUT /api/v1/admin/propuestas/{propuesta_id}": "admin csrf sesion",
    "GET /api/v1/admin/services": "admin sesion",
    "GET /api/v1/admin/stats": "admin sesion",
    "POST /api/v1/admin/subtitles/auto-sync": "admin csrf sesion",
    "GET /api/v1/admin/subtitles/synced": "admin sesion",
    "POST /api/v1/admin/sync": "admin csrf sesion",
    "GET /api/v1/cast/chromecast/devices": "csrf sesion",
    "POST /api/v1/cast/chromecast/play": "csrf sesion",
    "POST /api/v1/cast/chromecast/stop": "csrf sesion",
    "GET /api/v1/cast/devices": "csrf sesion",
    "POST /api/v1/cast/play": "csrf sesion",
    "POST /api/v1/cast/stop": "csrf sesion",
    "GET /api/v1/catalog/movies": "sesion",
    "POST /api/v1/catalog/movies": "admin csrf sesion",
    "GET /api/v1/catalog/movies/by-genre": "sesion",
    "GET /api/v1/catalog/movies/filter": "sesion",
    "GET /api/v1/catalog/movies/recent": "sesion",
    "GET /api/v1/catalog/movies/search": "sesion",
    "DELETE /api/v1/catalog/movies/{movie_id}": "admin csrf sesion",
    "GET /api/v1/catalog/movies/{movie_id}": "sesion",
    "PUT /api/v1/catalog/movies/{movie_id}": "admin csrf sesion",
    "GET /api/v1/catalog/movies/{movie_id}/poster": "",
    "GET /api/v1/catalog/series/{serie_id}/poster": "",
    "GET /api/v1/catalog/series": "sesion",
    "POST /api/v1/catalog/series": "admin csrf sesion",
    "GET /api/v1/catalog/series/by-genre": "sesion",
    "GET /api/v1/catalog/series/search": "sesion",
    "DELETE /api/v1/catalog/series/{serie_id}": "admin csrf sesion",
    "GET /api/v1/catalog/series/{serie_id}": "sesion",
    "PUT /api/v1/catalog/series/{serie_id}": "admin csrf sesion",
    "POST /api/v1/comments": "csrf sesion",
    "GET /api/v1/comments/movie/{movie_id}": "sesion",
    "DELETE /api/v1/comments/{comment_id}": "csrf sesion",
    "GET /api/v1/comments/{comment_id}": "sesion",
    "PUT /api/v1/comments/{comment_id}": "csrf sesion",
    "GET /api/v1/downloads/categories": "admin csrf sesion",
    "POST /api/v1/downloads/check-availability": "admin csrf sesion",
    "GET /api/v1/downloads/torrents": "admin csrf sesion",
    "POST /api/v1/downloads/torrents": "admin csrf sesion",
    "DELETE /api/v1/downloads/torrents/{torrent_id}": "admin csrf sesion",
    "POST /api/v1/downloads/torrents/{torrent_id}/start": "admin csrf sesion",
    "POST /api/v1/downloads/torrents/{torrent_id}/stop": "admin csrf sesion",
    "GET /api/v1/optimization-history/": "admin csrf sesion",
    "POST /api/v1/optimization-history/add": "admin csrf sesion",
    "GET /api/v1/optimization-history/latest": "admin csrf sesion",
    "DELETE /api/v1/optimization-history/{entry_id}": "admin csrf sesion",
    "POST /api/v1/optimizer/cancel/{job_id}": "admin csrf sesion",
    "POST /api/v1/optimizer/estimate": "admin csrf sesion",
    "GET /api/v1/optimizer/jobs": "admin csrf sesion",
    "POST /api/v1/optimizer/jobs": "admin csrf sesion",
    "GET /api/v1/optimizer/jobs/{job_id}": "admin csrf sesion",
    "POST /api/v1/optimizer/jobs/{job_id}/close": "admin csrf sesion",
    "PUT /api/v1/optimizer/jobs/{job_id}/status": "admin csrf sesion",
    "POST /api/v1/optimizer/optimize-torrent": "admin csrf sesion",
    "GET /api/v1/optimizer/optimize-torrent/active": "admin csrf sesion",
    "POST /api/v1/optimizer/optimize-torrent/file": "admin csrf sesion",
    "GET /api/v1/optimizer/optimize-torrent/gpu-status": "admin csrf sesion",
    "GET /api/v1/optimizer/optimize-torrent/status/{job_id}": "admin csrf sesion",
    "POST /api/v1/optimizer/process/{job_id}": "admin csrf sesion",
    "GET /api/v1/optimizer/profiles": "admin csrf sesion",
    "POST /api/v1/optimizer/resume/{job_id}": "admin csrf sesion",
    "POST /api/v1/optimizer/retry/{job_id}": "admin csrf sesion",
    "GET /api/v1/optimizer/status": "admin csrf sesion",
    "GET /api/v1/player/continue-watching/me": "sesion",
    "POST /api/v1/player/progress": "csrf sesion",
    "GET /api/v1/player/progress/me": "sesion",
    "GET /api/v1/player/progress/me/{media_type}/{media_id}": "sesion",
    "DELETE /api/v1/player/progress/me/{media_type}/{media_id}": "csrf sesion",
    "POST /api/v1/player/progress/me/{media_type}/{media_id}/complete": "csrf sesion",
    "GET /api/v1/player/stream/{media_type}/{media_id}": "sesion",
    "GET /api/v1/proposals": "sesion",
    "POST /api/v1/proposals": "csrf sesion",
    "DELETE /api/v1/proposals/{proposal_id}": "csrf sesion",
    "GET /api/v1/search": "admin_si_torrents sesion",
    "GET /api/v1/search/health": "admin sesion",
    "POST /api/v1/search/torrents": "admin csrf sesion",
    "GET /api/v1/stream/{media_type}/{media_id}": "",
    "GET /api/v1/stream/{media_type}/{media_id}/subtitles": "",
    "POST /api/v1/stream/{media_type}/{media_id}/subtitles/auto-sync": "csrf sesion",
    "GET /api/v1/users": "admin sesion",
    "POST /api/v1/users": "admin csrf sesion",
    "GET /api/v1/users/auth/callback": "",
    "POST /api/v1/users/auth/login-url": "",
    "POST /api/v1/users/auth/logout": "csrf",
    "GET /api/v1/users/auth/me": "sesion",
    "POST /api/v1/users/auth/refresh": "",
    "GET /api/v1/users/email/{email}": "admin sesion",
    "GET /api/v1/users/{user_id}": "admin sesion",
    "PUT /api/v1/users/{user_id}": "admin csrf sesion",
    "POST /api/v1/watchlist/": "csrf sesion",
    "POST /api/v1/watchlist/favorites": "csrf sesion",
    "GET /api/v1/watchlist/favorites/me": "sesion",
    "DELETE /api/v1/watchlist/favorites/me/{media_type}/{media_id}": "csrf sesion",
    "GET /api/v1/watchlist/favorites/me/{media_type}/{media_id}": "sesion",
    "POST /api/v1/watchlist/history": "csrf sesion",
    "GET /api/v1/watchlist/history/me": "sesion",
    "DELETE /api/v1/watchlist/me/{media_type}/{media_id}": "csrf sesion",
    "GET /api/v1/watchlist/me/{media_type}/{media_id}": "sesion",
    "GET /health": "",
    "GET /metrics": "",
}


def test_cada_ruta_conserva_su_proteccion():
    assert _actual() == PROTECCION
