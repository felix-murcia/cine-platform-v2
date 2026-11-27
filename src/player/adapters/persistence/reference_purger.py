"""Borrado del progreso de reproducción de un contenido."""

from src.player.adapters.persistence.progress_model import ProgressModel
from src.shared.kernel.media_references import IMediaReferencePurger
from src.shared.kernel.media_type import MediaType
from src.shared.persistence.repository_base import PostgresRepository


class PostgresProgressPurger(PostgresRepository, IMediaReferencePurger):
    def purge(self, media_type: MediaType, media_id: str) -> None:
        self._session.query(ProgressModel).filter(
            ProgressModel.media_type == media_type.value,
            ProgressModel.media_id == media_id,
        ).delete()
