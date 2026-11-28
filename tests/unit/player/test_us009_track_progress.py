"""Tests TDD para US-009: Guardar progreso automáticamente"""
from src.player.application.use_cases.track_progress import TrackProgressUseCase
from src.player.domain.models import MediaType, Progress


class FakeProgressRepository:
    def __init__(self, existing=None):
        self._existing = existing
        self.saved = []
        self.get_calls = []

    def get_by_user_and_media(self, user_id, media_type, media_id):
        self.get_calls.append((user_id, media_type, media_id))
        return self._existing

    def save(self, progress):
        self.saved.append(progress)
        return progress


class TestUS009TrackProgress:
    """US-009 - Guardar progreso automáticamente"""

    def test_creates_and_persists_new_progress(self):
        """RED: Sin progreso previo debe crearse y persistirse"""
        repo = FakeProgressRepository(existing=None)
        use_case = TrackProgressUseCase(repo)

        result = use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5", 120, 1000)

        assert result.position == 120
        assert result.duration == 1000
        assert len(repo.saved) == 1

    def test_updates_existing_progress(self):
        """RED: Con progreso previo debe actualizarse el mismo registro"""
        existing = Progress(position=10, duration=1000)
        repo = FakeProgressRepository(existing=existing)
        use_case = TrackProgressUseCase(repo)

        result = use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5", 400, 1000)

        assert result is existing
        assert result.position == 400
        assert len(repo.saved) == 1

    def test_marks_completed_at_ninety_percent(self):
        """RED: Regla de negocio legacy: 90% equivale a completado"""
        repo = FakeProgressRepository(existing=None)
        use_case = TrackProgressUseCase(repo)

        result = use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5", 900, 1000)

        assert result.is_completed is True

    def test_not_completed_below_ninety_percent(self):
        """RED: Por debajo del 90% no se marca completado"""
        repo = FakeProgressRepository(existing=None)
        use_case = TrackProgressUseCase(repo)

        result = use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5", 800, 1000)

        assert result.is_completed is False

    def test_rejects_invalid_position(self):
        """RED: Posiciones inconsistentes deben rechazarse"""
        repo = FakeProgressRepository(existing=None)
        use_case = TrackProgressUseCase(repo)

        try:
            use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5", -5, 1000)
            assert False, "Debe rechazar posición negativa"
        except ValueError:
            pass

        try:
            use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5", 1200, 1000)
            assert False, "Debe rechazar posición mayor que duración"
        except ValueError:
            pass

        assert repo.saved == []

    def test_rejects_empty_identifiers(self):
        """RED: Sin usuario o medio no hay progreso"""
        repo = FakeProgressRepository(existing=None)
        use_case = TrackProgressUseCase(repo)

        try:
            use_case.execute("", MediaType.MOVIE, "3d4a9211-b6b7-5762-87fc-5426f3662be5", 10, 100)
            assert False, "Debe rechazar user_id vacío"
        except ValueError:
            pass

        try:
            use_case.execute("b88f5d8f-14e6-5a0a-8f6c-6b720a0f672c", MediaType.MOVIE, "", 10, 100)
            assert False, "Debe rechazar media_id vacío"
        except ValueError:
            pass