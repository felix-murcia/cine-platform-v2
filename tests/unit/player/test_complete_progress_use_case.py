from unittest.mock import Mock

from src.player.application.use_cases.complete_progress import CompleteProgressUseCase
from src.player.domain.models import MediaType


def test_marca_completado_el_progreso_existente():
    repo = Mock()

    result = CompleteProgressUseCase(repo).execute("u", MediaType.MOVIE, "m")

    repo.get_by_user_and_media.assert_called_once_with("u", MediaType.MOVIE, "m")
    repo.mark_completed.assert_called_once_with(repo.get_by_user_and_media.return_value)
    assert result is repo.mark_completed.return_value


def test_sin_progreso_no_escribe():
    repo = Mock()
    repo.get_by_user_and_media.return_value = None

    assert CompleteProgressUseCase(repo).execute("u", MediaType.MOVIE, "m") is None
    repo.mark_completed.assert_not_called()
