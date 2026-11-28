"""Lo que la lista de seguimiento necesita de la unidad de trabajo."""

from typing import Protocol

from src.watchlist.domain.ports.out.repositories import (
    IFavoriteRepository,
    IWatchHistoryRepository,
    IWatchlistRepository,
)


class WatchlistUnitOfWork(Protocol):
    @property
    def favorites(self) -> IFavoriteRepository: ...

    @property
    def watch_history(self) -> IWatchHistoryRepository: ...

    @property
    def watchlist(self) -> IWatchlistRepository: ...
