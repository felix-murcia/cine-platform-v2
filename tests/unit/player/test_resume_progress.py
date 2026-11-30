"""Qué películas quedan a medias y cuánto llevan (148)."""

from uuid import uuid4

import pytest

from src.player.domain.models import Progress


@pytest.mark.parametrize(
    "position, completed, expected",
    [(29, False, False), (30, False, True), (500, False, True), (500, True, False)],
)
def test_a_medias_desde_30_segundos_y_sin_terminar(position, completed, expected):
    progress = Progress(
        media_id=uuid4(), position=position, duration=1000, is_completed=completed
    )

    assert progress.is_resumable() is expected


def test_sin_duracion_conocida_no_se_considera_a_medias():
    assert Progress(media_id=uuid4(), position=100, duration=0).is_resumable() is False
