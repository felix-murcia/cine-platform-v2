"""Tests TDD para US-010: Reanudar reproducción"""
from src.player.application.use_cases.resume_playback import ResumePlaybackUseCase
from src.player.domain.models import MediaType, Progress


class FakeProgressRepository:
    def __init__(self, progress=None):
        self._progress = progress

    def get_by_user_and_media(self, user_id, media_type, media_id):
        return self._progress


class TestUS010ResumePlayback:
    """US-010 - Reanudar reproducción"""

    def test_returns_last_known_position(self):
        """RED: Debe recuperar la última posición conocida"""
        progress = Progress(position=420, duration=1000)
        use_case = ResumePlaybackUseCase(FakeProgressRepository(progress))

        result = use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert result.position == 420
        assert result.can_resume is True
        assert result.is_completed is False

    def test_starts_from_zero_without_progress(self):
        """RED: Sin progreso previo se empieza desde el inicio"""
        use_case = ResumePlaybackUseCase(FakeProgressRepository(None))

        result = use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert result.position == 0
        assert result.can_resume is False

    def test_detects_finished_content(self):
        """RED: El contenido finalizado debe detectarse y reiniciarse"""
        progress = Progress(position=1000, duration=1000, is_completed=True)
        use_case = ResumePlaybackUseCase(FakeProgressRepository(progress))

        result = use_case.execute("user-1", MediaType.MOVIE, "movie-1")

        assert result.is_completed is True
        assert result.position == 0
        assert result.can_resume is False

    def test_rejects_empty_identifiers(self):
        """RED: Sin identificadores no hay reanudación"""
        use_case = ResumePlaybackUseCase(FakeProgressRepository(None))

        try:
            use_case.execute("", MediaType.MOVIE, "movie-1")
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass

        try:
            use_case.execute("user-1", MediaType.MOVIE, "  ")
            assert False, "Debe rechazar media_id vacío"
        except ValueError:
            pass