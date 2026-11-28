"""Caso de uso US-009: Guardar progreso automáticamente"""

from src.player.domain.models import MediaType, Progress
from src.player.domain.ports.out.repositories import IProgressRepository
from src.shared.exceptions import ValidationException
from src.shared.kernel.ids import parse_id


class TrackProgressUseCase:
    """Registra el progreso de reproducción de un usuario."""

    def __init__(self, progress_repository: IProgressRepository):
        self._progress_repository = progress_repository

    def execute(
        self,
        user_id: str,
        media_type: MediaType,
        media_id: str,
        position: int,
        duration: int,
        is_completed: bool = False,
        watch_count: int = 0,
    ) -> Progress:
        """
        Guarda la posición de reproducción.

        Crea el registro si no existe y reutiliza el mismo registro en
        actualizaciones sucesivas, de modo que no se generan duplicados.
        El progreso se persiste a través del repositorio, por lo que sobrevive
        al cierre de sesión y al reinicio del navegador.

        Args:
            user_id: Usuario autenticado.
            media_type: Tipo de contenido (película o episodio).
            media_id: Identificador del contenido.
            position: Posición actual en segundos.
            duration: Duración total en segundos.
            is_completed: El cliente da el contenido por terminado.
            watch_count: Visualizaciones; nunca disminuye.

        Returns:
            Progreso persistido.

        Raises:
            ValueError: si los identificadores o las posiciones son inválidos.
        """
        self._validate(user_id, media_id, position, duration)
        user_uuid = parse_id(user_id, "user_id")
        media_uuid = parse_id(media_id, "media_id")

        progress = self._progress_repository.get_by_user_and_media(
            user_id, media_type, media_id
        )
        if progress is None:
            progress = Progress(
                user_id=user_uuid,
                media_type=media_type,
                media_id=media_uuid,
                duration=duration,
            )

        progress.duration = duration
        progress.update_position(position)
        progress.is_completed = progress.is_completed or is_completed
        progress.watch_count = max(progress.watch_count, watch_count)
        return self._progress_repository.save(progress)

    @staticmethod
    def _validate(user_id: str, media_id: str, position: int, duration: int) -> None:
        if not (user_id or "").strip():
            raise ValidationException("user_id no puede estar vacío")
        if not (media_id or "").strip():
            raise ValidationException("media_id no puede estar vacío")
        if position < 0:
            raise ValidationException("position no puede ser negativa")
        if duration < 0:
            raise ValidationException("duration no puede ser negativa")
        if duration > 0 and position > duration:
            raise ValidationException("position no puede superar duration")
