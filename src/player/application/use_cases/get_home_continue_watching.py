"""Caso de uso US-012: Sección Continuar viendo en la página principal"""

from dataclasses import dataclass

from src.catalog.domain.ports.out.repositories import IMovieReader
from src.player.domain.models import MediaType, Progress
from src.player.domain.ports.out.repositories import IProgressRepository
from src.shared.exceptions import ValidationException

STREAM_MOVIE_PATH = "/api/v1/player/stream/movie/{movie_id}"


@dataclass(frozen=True)
class ContinueWatchingCard:
    """Tarjeta de la sección Continuar viendo."""

    media_id: str
    title: str
    poster: str
    position: int
    duration: int
    progress_percentage: float
    stream_path: str


class GetHomeContinueWatchingUseCase:
    """Construye la sección Continuar viendo de la página principal."""

    def __init__(
        self,
        progress_repository: IProgressRepository,
        movie_reader: IMovieReader,
        limit: int = 12,
    ):
        self._progress_repository = progress_repository
        self._movie_reader = movie_reader
        self._limit = limit

    def execute(self, user_id: str) -> list[ContinueWatchingCard]:
        """
        Construye las tarjetas de contenido en curso con metadatos.

        Args:
            user_id: Usuario autenticado.

        Returns:
            Tarjetas ordenadas por actividad reciente. El contenido cuyo
            medio ya no existe se omite para no romper la sección.

        Raises:
            ValueError: si el usuario está vacío.
        """
        user_id = (user_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")

        progresses = self._progress_repository.find_in_progress(user_id)
        cards = []
        for progress in progresses:
            card = self._build_card(progress)
            if card is not None:
                cards.append(card)
        return cards[: self._limit]

    def _build_card(self, progress: Progress) -> ContinueWatchingCard | None:
        if progress.media_type != MediaType.MOVIE:
            return None
        if progress.is_completed or progress.position <= 0:
            return None

        movie = self._movie_reader.get_by_id(str(progress.media_id))
        if movie is None:
            return None

        percentage = (
            min((progress.position / progress.duration) * 100, 100)
            if progress.duration > 0
            else 0.0
        )
        return ContinueWatchingCard(
            media_id=str(progress.media_id),
            title=movie.display_title(),
            poster=movie.poster or movie.thumbnail or "",
            position=progress.position,
            duration=progress.duration,
            progress_percentage=round(percentage, 2),
            stream_path=STREAM_MOVIE_PATH.format(movie_id=progress.media_id),
        )
