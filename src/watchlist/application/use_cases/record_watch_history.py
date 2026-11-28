"""Caso de uso US-014: Registrar actividad de visualización"""

from src.shared.exceptions import ValidationException
from src.shared.kernel.ids import parse_id
from src.watchlist.domain.models import MediaType, WatchHistory
from src.watchlist.domain.ports.out.repositories import IWatchHistoryRepository


class RecordWatchHistoryUseCase:
    """Registra un evento de visualización en el historial."""

    def __init__(self, watch_history_repository: IWatchHistoryRepository):
        self._watch_history_repository = watch_history_repository

    def execute(
        self,
        user_id: str,
        media_type: MediaType,
        media_id: str,
        duration_watched: int = 0,
    ) -> WatchHistory:
        """
        Registra un evento de visualización.

        Ensambla la entidad WatchHistory a partir de los datos de entrada,
        valida consistencia y persiste.

        Args:
            user_id: Usuario autenticado.
            media_type: Tipo de contenido (movie/episode).
            media_id: Identificador del contenido.
            duration_watched: Segundos reproducidos (>= 0).

        Returns:
            Evento persistido.

        Raises:
            ValueError: si user_id o media_id están vacíos, o duration_watched < 0.
        """
        user_id = (user_id or "").strip()
        media_id = (media_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")
        if not media_id:
            raise ValidationException("media_id no puede estar vacío")
        if duration_watched < 0:
            raise ValidationException("duration_watched no puede ser negativo")
        user_uuid = parse_id(user_id, "user_id")
        media_uuid = parse_id(media_id, "media_id")
        user_id, media_id = str(user_uuid), str(media_uuid)

        history = WatchHistory(
            user_id=user_uuid,
            media_type=media_type,
            media_id=media_uuid,
            duration_watched=duration_watched,
        )
        return self._watch_history_repository.save(history)
