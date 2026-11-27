"""El endpoint «continuar viendo» aplica las reglas de US-011."""

from datetime import datetime, timezone
from types import SimpleNamespace

from src.player.adapters.incoming.player import continue_watching_me
from src.player.domain.models import MediaType, Progress

USER = SimpleNamespace(id="user-1")


def _progress(media_id, day):
    return Progress(
        user_id="user-1",
        media_type=MediaType.MOVIE,
        media_id=media_id,
        position=10,
        duration=100,
        last_watched=datetime(2026, 1, day, tzinfo=timezone.utc),
    )


def test_ordena_por_actividad_mas_reciente():
    items = [_progress("antigua", 1), _progress("reciente", 2)]
    uow = SimpleNamespace(
        progress=SimpleNamespace(find_in_progress=lambda user_id: items)
    )

    result = continue_watching_me(current_user=USER, uow=uow)

    assert [item.media_id for item in result] == ["reciente", "antigua"]
