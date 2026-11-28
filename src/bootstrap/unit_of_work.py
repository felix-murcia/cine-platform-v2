"""Unit of Work SQLAlchemy - una sesion por request, compartida por todos los repositorios.

Los repositorios reciben la sesion del UoW (no crean su propia sesion).
La politica transaccional esta en src/shared/kernel/unit_of_work.py.
"""

from functools import cached_property

from sqlalchemy.orm import Session

from src.catalog.adapters.persistence.movie_repository import (
    PostgresMovieRepository,
)
from src.catalog.adapters.persistence.serie_repository import (
    PostgresSerieRepository,
)
from src.comments.adapters.persistence.comment_repository import (
    PostgresCommentRepository,
)
from src.comments.adapters.persistence.reference_purger import (
    PostgresCommentPurger,
)
from src.optimizer.adapters.persistence.optimization_history_repository import (
    PostgresOptimizationHistoryRepository,
)
from src.optimizer.adapters.persistence.optimizer_repository import (
    PostgresOptimizationJobRepository,
)
from src.player.adapters.persistence.progress_repository import (
    PostgresProgressRepository,
)
from src.player.adapters.persistence.reference_purger import (
    PostgresProgressPurger,
)
from src.shared.kernel.media_references import IMediaReferencePurger
from src.shared.kernel.unit_of_work import UnitOfWork
from src.user.adapters.persistence.refresh_token_repository import (
    PostgresRefreshTokenRepository,
)
from src.user.adapters.persistence.user_repository import (
    PostgresUserRepository,
)
from src.watchlist.adapters.persistence.reference_purger import (
    PostgresWatchlistPurger,
)
from src.watchlist.adapters.persistence.watchlist_repository import (
    PostgresFavoriteRepository,
    PostgresWatchHistoryRepository,
    PostgresWatchlistRepository,
)


class SqlAlchemyUnitOfWork(UnitOfWork):
    """UoW sobre SQLAlchemy. Una sesion, muchos repositorios, un commit."""

    def __init__(self, session: Session):
        self._session = session

    # --- Repositorios (se crean al usarlos) ---------------------------

    @cached_property
    def users(self) -> PostgresUserRepository:
        return PostgresUserRepository(self._session)

    @cached_property
    def _media_purgers(self) -> tuple[IMediaReferencePurger, ...]:
        # Comparten sesión: el borrado es una sola transacción.
        return (
            PostgresProgressPurger(self._session),
            PostgresWatchlistPurger(self._session),
            PostgresCommentPurger(self._session),
        )

    @cached_property
    def movies(self) -> PostgresMovieRepository:
        return PostgresMovieRepository(self._session, purgers=self._media_purgers)

    @cached_property
    def series(self) -> PostgresSerieRepository:
        return PostgresSerieRepository(self._session, purgers=self._media_purgers)

    @cached_property
    def progress(self) -> PostgresProgressRepository:
        return PostgresProgressRepository(self._session)

    @cached_property
    def watch_history(self) -> PostgresWatchHistoryRepository:
        return PostgresWatchHistoryRepository(self._session)

    @cached_property
    def favorites(self) -> PostgresFavoriteRepository:
        return PostgresFavoriteRepository(self._session)

    @cached_property
    def watchlist(self) -> PostgresWatchlistRepository:
        return PostgresWatchlistRepository(self._session)

    @cached_property
    def comments(self) -> PostgresCommentRepository:
        return PostgresCommentRepository(self._session)

    @cached_property
    def optimization_jobs(self) -> PostgresOptimizationJobRepository:
        return PostgresOptimizationJobRepository(self._session)

    @cached_property
    def optimization_history(self) -> PostgresOptimizationHistoryRepository:
        return PostgresOptimizationHistoryRepository(self._session)

    @cached_property
    def refresh_tokens(self) -> PostgresRefreshTokenRepository:
        return PostgresRefreshTokenRepository(self._session)

    # --- Transaccion ---------------------------------------------------

    def commit(self) -> None:
        self._session.commit()

    def rollback(self) -> None:
        self._session.rollback()

    def flush(self) -> None:
        self._session.flush()
