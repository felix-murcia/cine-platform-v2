"""Tests TDD para crear series"""
from dataclasses import dataclass, field
from typing import Optional

from src.catalog.application.use_cases.create_serie import CreateSerieUseCase
from src.catalog.domain.models import Episode, Serie


@dataclass
class SeriePayload:
    """Payload de entrada para crear una serie."""

    name: str = ""
    year_start: Optional[int] = None
    plot: Optional[str] = None
    episodes: list = field(default_factory=list)


class FakeSerieWriter:
    """Fake repository en memoria para ISerieWriter."""

    def __init__(self):
        self.saved = None

    def save(self, serie: Serie) -> Serie:
        self.saved = serie
        return serie

    def update(self, serie: Serie) -> Serie:
        return serie

    def delete(self, serie_id: str) -> bool:
        return False


class TestCreateSerieUseCase:
    """Crear serie"""

    def test_creates_serie_with_episodes(self):
        """RED: Debe construir la serie, sus episodios y delegar el guardado"""
        writer = FakeSerieWriter()
        use_case = CreateSerieUseCase(writer)
        payload = SeriePayload(
            name="Breaking Bad",
            year_start=2008,
            plot="Profesor de química convierte en narco",
            episodes=[
                {"season": 1, "episode_number": 1, "title": "Piloto"},
                {"season": 1, "episode_number": 2, "title": "Gato y ratón"},
            ],
        )

        serie = use_case.execute(payload)

        assert isinstance(serie, Serie)
        assert serie.name == "Breaking Bad"
        assert serie.year_start == 2008
        assert len(serie.episodes) == 2
        assert all(isinstance(ep, Episode) for ep in serie.episodes)
        assert serie.episodes[0].title == "Piloto"
        assert serie.episodes[0].season == 1
        assert serie.episodes[0].episode_number == 1
        assert serie.episodes[1].title == "Gato y ratón"
        assert serie.episodes[0].serie_id is None
        assert writer.saved is serie

    def test_rejects_empty_name(self):
        """RED: Un nombre vacío no puede crear una serie"""
        writer = FakeSerieWriter()
        use_case = CreateSerieUseCase(writer)

        try:
            use_case.execute(SeriePayload(name="   "))
            assert False, "Debe rechazar nombre vacío"
        except ValueError:
            pass

        assert writer.saved is None
