"""Adaptador de salida PostgreSQL - Repositorios de watchlist"""

from datetime import UTC

from sqlalchemy.exc import IntegrityError

from src.shared.persistence.repository_base import PostgresRepository, id_value
from src.watchlist.adapters.persistence.watchlist_models import (
    FavoriteModel,
    WatchHistoryModel,
    WatchlistItemModel,
)
from src.watchlist.domain.exceptions import (
    FavoriteAlreadyExistsException,
    WatchlistItemAlreadyExistsException,
)
from src.watchlist.domain.models import Favorite, MediaType, WatchHistory, WatchlistItem
from src.watchlist.domain.ports.out.repositories import (
    IFavoriteRepository,
    IWatchHistoryRepository,
    IWatchlistRepository,
)


def _watch_history_model_to_domain(model: WatchHistoryModel) -> WatchHistory:
    return WatchHistory(
        id=str(model.id) if model.id else None,
        user_id=str(model.user_id),
        media_type=MediaType(model.media_type),
        media_id=str(model.media_id),
        duration_watched=model.duration_watched,
        watch_date=model.watch_date,
    )


def _watch_history_domain_to_model(history: WatchHistory) -> WatchHistoryModel:
    model = WatchHistoryModel()
    history_id = id_value(history.id)
    if history_id:
        model.id = history_id
    model.user_id = str(history.user_id)
    model.media_type = history.media_type.value
    model.media_id = str(history.media_id)
    model.duration_watched = history.duration_watched
    # El dominio no impone zona horaria; el adaptador de salida garantiza que
    # lo que se persiste es consciente de la zona (UTC si llega naive), para
    # que el API devuelva ISO 8601 con zona y el frontend forme en hora local.
    watch_date = history.watch_date
    if watch_date is not None and watch_date.tzinfo is None:
        watch_date = watch_date.replace(tzinfo=UTC)
    model.watch_date = watch_date
    return model


def _favorite_model_to_domain(model: FavoriteModel) -> Favorite:
    return Favorite(
        id=str(model.id) if model.id else None,
        user_id=str(model.user_id),
        media_type=MediaType(model.media_type),
        media_id=str(model.media_id),
    )


def _favorite_domain_to_model(favorite: Favorite) -> FavoriteModel:
    model = FavoriteModel()
    favorite_id = id_value(favorite.id)
    if favorite_id:
        model.id = favorite_id
    model.user_id = str(favorite.user_id)
    model.media_type = favorite.media_type.value
    model.media_id = str(favorite.media_id)
    return model


class PostgresWatchHistoryRepository(PostgresRepository, IWatchHistoryRepository):
    """Implementación PostgreSQL de IWatchHistoryRepository."""

    def save(self, history: WatchHistory) -> WatchHistory:
        model = _watch_history_domain_to_model(history)
        self._session.add(model)
        self._persist()
        return _watch_history_model_to_domain(model)

    def find_by_user(
        self, user_id: str, limit: int | None = None, offset: int | None = None
    ) -> list[WatchHistory]:
        models = (
            self._session.query(WatchHistoryModel)
            .filter(WatchHistoryModel.user_id == user_id)
            .order_by(WatchHistoryModel.watch_date.desc(), WatchHistoryModel.id)
            .offset(offset)
            .limit(limit)
            .all()
        )
        return [_watch_history_model_to_domain(m) for m in models]


class PostgresFavoriteRepository(PostgresRepository, IFavoriteRepository):
    """Implementación PostgreSQL de IFavoriteRepository."""

    def save(self, favorite: Favorite) -> Favorite:
        model = _favorite_domain_to_model(favorite)
        try:
            # Savepoint: la violacion del unique no aborta la transaccion
            # externa. Asi la sesion sigue siendo utilizable y el caso de
            # uso puede devolver 409 en vez de propagar un 500.
            with self._session.begin_nested():
                self._session.add(model)
                self._persist()
        except IntegrityError as exc:
            raise FavoriteAlreadyExistsException(
                str(favorite.user_id),
                favorite.media_type,
                str(favorite.media_id),
            ) from exc
        return _favorite_model_to_domain(model)

    def find_by_user(
        self, user_id: str, limit: int | None = None, offset: int | None = None
    ) -> list[Favorite]:
        models = (
            self._session.query(FavoriteModel)
            .filter(FavoriteModel.user_id == user_id)
            .order_by(FavoriteModel.created_at.desc(), FavoriteModel.id)
            .offset(offset)
            .limit(limit)
            .all()
        )
        return [_favorite_model_to_domain(m) for m in models]

    def is_favorite(self, user_id: str, media_type: MediaType, media_id: str) -> bool:
        model = (
            self._session.query(FavoriteModel)
            .filter(FavoriteModel.user_id == user_id)
            .filter(FavoriteModel.media_type == media_type.value)
            .filter(FavoriteModel.media_id == media_id)
            .first()
        )
        return model is not None

    def delete(self, user_id: str, media_type: MediaType, media_id: str) -> bool:
        model = (
            self._session.query(FavoriteModel)
            .filter(FavoriteModel.user_id == user_id)
            .filter(FavoriteModel.media_type == media_type.value)
            .filter(FavoriteModel.media_id == media_id)
            .first()
        )
        if model is None:
            return False
        self._session.delete(model)
        self._persist()
        return True


def _watchlist_item_model_to_domain(model: WatchlistItemModel) -> WatchlistItem:
    return WatchlistItem(
        id=str(model.id) if model.id else None,
        user_id=str(model.user_id),
        media_type=MediaType(model.media_type),
        media_id=str(model.media_id),
    )


def _watchlist_item_domain_to_model(item: WatchlistItem) -> WatchlistItemModel:
    model = WatchlistItemModel()
    item_id = id_value(item.id)
    if item_id:
        model.id = item_id
    model.user_id = str(item.user_id)
    model.media_type = item.media_type.value
    model.media_id = str(item.media_id)
    return model


class PostgresWatchlistRepository(PostgresRepository, IWatchlistRepository):
    """Implementación PostgreSQL de IWatchlistRepository."""

    def save(self, item: WatchlistItem) -> WatchlistItem:
        model = _watchlist_item_domain_to_model(item)
        try:
            with self._session.begin_nested():
                self._session.add(model)
                self._persist()
        except IntegrityError as exc:
            raise WatchlistItemAlreadyExistsException(
                str(item.user_id),
                item.media_type,
                str(item.media_id),
            ) from exc
        return _watchlist_item_model_to_domain(model)

    def find_by_user(self, user_id: str) -> list[WatchlistItem]:
        models = (
            self._session.query(WatchlistItemModel)
            .filter(WatchlistItemModel.user_id == user_id)
            .all()
        )
        return [_watchlist_item_model_to_domain(m) for m in models]

    def is_in_watchlist(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> bool:
        model = (
            self._session.query(WatchlistItemModel)
            .filter(WatchlistItemModel.user_id == user_id)
            .filter(WatchlistItemModel.media_type == media_type.value)
            .filter(WatchlistItemModel.media_id == media_id)
            .first()
        )
        return model is not None

    def delete(self, user_id: str, media_type: MediaType, media_id: str) -> bool:
        model = (
            self._session.query(WatchlistItemModel)
            .filter(WatchlistItemModel.user_id == user_id)
            .filter(WatchlistItemModel.media_type == media_type.value)
            .filter(WatchlistItemModel.media_id == media_id)
            .first()
        )
        if model is None:
            return False
        self._session.delete(model)
        self._persist()
        return True
