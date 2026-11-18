"""Tests de cobertura para domain models (Dominio ≥ 95%)."""

import pytest
from datetime import datetime, timezone
from uuid import UUID

from src.catalog.domain.models import Movie, Episode, Serie
from src.user.domain.models import (
    UserRole,
    determine_user_role,
    extract_roles_from_userinfo,
    UserPreferences,
    User,
)
from src.optimizer.domain.models import OptimizationJob
from src.player.domain.models import Progress, WatchHistory, Favorite
from src.player.domain.ports.out.services.subtitle_service import (
    SubtitleTrack,
    ISubtitleService,
)
from src.search.domain.models import SearchResult
from src.watchlist.domain.exceptions import (
    FavoriteAlreadyExistsException,
    WatchlistItemAlreadyExistsException,
)
from src.shared.kernel import MediaType


# ----------------------------- Movie -----------------------------


def test_movie_defaults():
    m = Movie()
    assert m.title == ""
    assert m.year is None
    assert m.path == ""
    assert m.filename == ""
    assert m.metadata_source == "local"
    assert m.is_optimized is False
    assert m.created_at is None


def test_movie_title_clean_con_ano():
    m = Movie(title="Matrix (1999)")
    assert m.title_clean() == "Matrix"


def test_movie_title_clean_con_optimized():
    m = Movie(title="Matrix-optimized")
    assert m.title_clean() == "Matrix"


def test_movie_title_clean_sin_cambios():
    m = Movie(title="Matrix")
    assert m.title_clean() == "Matrix"


def test_movie_display_title_con_ano():
    m = Movie(title="Matrix", year=1999)
    assert m.display_title() == "Matrix (1999)"


def test_movie_display_title_sin_ano():
    m = Movie(title="Matrix")
    assert m.display_title() == "Matrix"


def test_movie_is_playable_true():
    m = Movie(path="/tmp/m.mp4")
    assert m.is_playable() is True


def test_movie_is_playable_false():
    m = Movie(path="")
    assert m.is_playable() is False


def test_movie_update_campos():
    m = Movie()
    m.update_title(" Nuevo ")
    assert m.title == "Nuevo"
    m.update_year(2020)
    assert m.year == 2020
    m.update_path("/p/m.mp4")
    assert m.path == "/p/m.mp4"
    m.update_imdb_rating("8.5")
    assert m.imdb_rating == 8.5
    m.update_runtime("120")
    assert m.runtime == 120
    m.update_is_optimized(True)
    assert m.is_optimized is True
    m.update_metadata_source(None)
    assert m.metadata_source == "local"


# ----------------------------- Episode -----------------------------


def test_episode_display_title():
    e = Episode(season=1, episode_number=2, title="Piloto")
    assert e.display_title() == "S01E02 - Piloto"


def test_episode_defaults():
    e = Episode()
    assert e.season == 1
    assert e.episode_number == 1
    assert e.title == ""


# ----------------------------- Serie -----------------------------


def test_serie_display_title_con_ano_inicio():
    s = Serie(name="Los Soprano", year_start=1999)
    assert s.display_title() == "Los Soprano (1999)"


def test_serie_display_title_con_rango():
    s = Serie(name="Los Soprano", year_start=1999, year_end=2007)
    assert s.display_title() == "Los Soprano (1999-2007)"


def test_serie_display_title_sin_ano():
    s = Serie(name="Los Soprano")
    assert s.display_title() == "Los Soprano"


def test_serie_get_episodes_by_season():
    s = Serie(
        episodes=[
            Episode(season=1, episode_number=2, title="B"),
            Episode(season=1, episode_number=1, title="A"),
            Episode(season=2, episode_number=1, title="C"),
        ]
    )
    eps = s.get_episodes_by_season(1)
    assert [e.title for e in eps] == ["A", "B"]


# ----------------------------- UserRole / determine_user_role -----------------------------


def test_user_role_enum():
    assert UserRole.ADMIN == "admin"
    assert UserRole.USER == "user"


def test_determine_user_role_admin():
    assert determine_user_role(["ROLE_ADMIN"]) == "admin"


def test_determine_user_role_user():
    assert determine_user_role(["ROLE_USER"]) == "user"
    assert determine_user_role([]) == "user"
    assert determine_user_role(["admin"]) == "user"


# ----------------------------- extract_roles_from_userinfo -----------------------------


def test_extract_roles_realm_access():
    assert extract_roles_from_userinfo({"realm_access": {"roles": ["ROLE_ADMIN", "ROLE_USER"]}}) == [
        "ROLE_ADMIN",
        "ROLE_USER",
    ]


def test_extract_roles_authorities():
    assert extract_roles_from_userinfo({"authorities": ["ROLE_ADMIN"]}) == ["ROLE_ADMIN"]


def test_extract_roles_roles_claim():
    assert extract_roles_from_userinfo({"roles": ["ROLE_USER"]}) == ["ROLE_USER"]


def test_extract_roles_scope():
    assert extract_roles_from_userinfo({"scope": "ROLE_ADMIN ROLE_USER"}) == ["ROLE_ADMIN", "ROLE_USER"]


def test_extract_roles_fallback():
    assert extract_roles_from_userinfo({}) == ["ROLE_USER"]


# ----------------------------- UserPreferences -----------------------------


def test_user_preferences_defaults():
    p = UserPreferences()
    assert p.default_quality == "balanced"
    assert p.autoplay is True
    assert p.subtitle_language == "es"
    assert p.preferred_genres == []


def test_user_preferences_preferred_genres_none():
    p = UserPreferences(preferred_genres=None)
    assert p.preferred_genres == []


# ----------------------------- User -----------------------------


def test_user_is_admin():
    u = User(role=UserRole.ADMIN)
    assert u.is_admin() is True
    u2 = User(role=UserRole.USER)
    assert u2.is_admin() is False


def test_user_display_name_username():
    u = User(username="ana", email="ana@ejemplo.com")
    assert u.display_name() == "ana"


def test_user_display_name_email_fallback():
    u = User(username="", email="ana@ejemplo.com")
    assert u.display_name() == "ana"


def test_user_update_campos():
    u = User()
    u.update_email(" nuevo@x.com ")
    assert u.email == "nuevo@x.com"
    u.update_username(" nuevo ")
    assert u.username == "nuevo"
    u.update_role(UserRole.ADMIN)
    assert u.role == UserRole.ADMIN
    u.update_is_active(False)
    assert u.is_active is False


# ----------------------------- OptimizationJob -----------------------------


def test_optimization_job_start():
    j = OptimizationJob()
    j.start()
    assert j.status == "started"
    assert j.started_at is not None


def test_optimization_job_complete():
    j = OptimizationJob()
    j.complete("/tmp/out.mp4")
    assert j.status == "completed"
    assert j.result_file_path == "/tmp/out.mp4"
    assert j.completed_at is not None


def test_optimization_job_set_error():
    j = OptimizationJob()
    j.set_error("falló")
    assert j.status == "failed"
    assert j.error_message == "falló"
    assert j.completed_at is not None


# ----------------------------- Progress -----------------------------


def test_progress_percentage_cero_duracion():
    p = Progress(duration=0, position=0)
    assert p.percentage() == 0


def test_progress_percentaje_medio():
    p = Progress(duration=100, position=50)
    assert p.percentage() == 50


def test_progress_percentage_sobre_100():
    p = Progress(duration=100, position=150)
    assert p.percentage() == 100


def test_progress_remaining_time():
    p = Progress(duration=100, position=30)
    assert p.remaining_time() == 70


def test_progress_mark_completed():
    p = Progress(duration=100, position=10)
    p.mark_completed()
    assert p.is_completed is True
    assert p.position == 100


def test_progress_update_position_completa():
    p = Progress(duration=100, position=0)
    p.update_position(95)
    assert p.is_completed is True


# ----------------------------- Exceptions -----------------------------


def test_watchlist_item_already_exists_exception():
    e = WatchlistItemAlreadyExistsException("u1", MediaType.MOVIE, "m1")
    assert e.user_id == "u1"
    assert e.media_type == MediaType.MOVIE
    assert e.media_id == "m1"


def test_favorite_already_exists_exception():
    e = FavoriteAlreadyExistsException("u1", MediaType.SERIE, "s1")
    assert e.user_id == "u1"
    assert e.media_type == MediaType.SERIE


# ----------------------------- SubtitleTrack / ISubtitleService -----------------------------


def test_subtitle_track_frozen():
    t = SubtitleTrack(index=0, language="spa", title="Español", codec="subrip")
    assert t.index == 0
    assert t.language == "spa"


def test_isubtitle_service_not_implemented():
    svc = ISubtitleService()
    with pytest.raises(NotImplementedError):
        svc.list_tracks("/tmp/x.mp4")
    with pytest.raises(NotImplementedError):
        svc.extract_to_vtt("/tmp/x.mp4", 0, "/tmp/out.vtt")
    with pytest.raises(NotImplementedError):
        svc.get_or_extract("/tmp/x.mp4", None, "/tmp/cache")
    with pytest.raises(NotImplementedError):
        svc.download_raw_subtitle("/tmp/x.mp4", "spa", "/tmp/out.srt")
    with pytest.raises(NotImplementedError):
        svc.sync_subtitle("/tmp/out.srt", "/tmp/out.vtt")


# ----------------------------- SearchResult -----------------------------


def test_search_result_to_dict():
    r = SearchResult(guid="g1", title="T", indexer="jackett", size=100, seeders=10, leechers=2)
    d = r.to_dict()
    assert d["guid"] == "g1"
    assert d["title"] == "T"
    assert d["indexer"] == "jackett"
    assert d["size"] == 100
    assert d["source"] == "jackett"
