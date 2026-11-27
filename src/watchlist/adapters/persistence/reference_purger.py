"""Borrado de favoritos, lista y visionados de un contenido."""

from src.shared.kernel.media_references import IMediaReferencePurger
from src.shared.kernel.media_type import MediaType
from src.shared.persistence.repository_base import PostgresRepository
from src.watchlist.adapters.persistence.watchlist_models import (
    FavoriteModel,
    WatchHistoryModel,
    WatchlistItemModel,
)


class PostgresWatchlistPurger(PostgresRepository, IMediaReferencePurger):
    def purge(self, media_type: MediaType, media_id: str) -> None:
        for model in (FavoriteModel, WatchlistItemModel, WatchHistoryModel):
            self._session.query(model).filter(
                model.media_type == media_type.value, model.media_id == media_id
            ).delete()
