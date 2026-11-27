"""Persistencia del panel de administración."""

from sqlalchemy import func
from sqlalchemy.orm import Query, Session

from src.catalog.adapters.persistence.movie_model import MovieModel
from src.catalog.adapters.persistence.serie_model import SerieModel
from src.optimizer.adapters.persistence.optimization_history_model import (
    OptimizationHistoryModel,
)
from src.user.adapters.persistence.user_model import UserModel


class PostgresStatisticsSource:
    def __init__(self, session: Session):
        self._session = session

    def count_movies(self) -> int:
        return self._count(self._session.query(func.count(MovieModel.id)))

    def count_series(self) -> int:
        return self._count(self._session.query(func.count(SerieModel.id)))

    def count_users(self) -> int:
        return self._count(self._session.query(func.count(UserModel.id)))

    def count_completed_optimizations(self) -> int:
        query = self._session.query(func.count(OptimizationHistoryModel.id))
        return self._count(query.filter(OptimizationHistoryModel.status == "completed"))

    def _count(self, query: Query) -> int:
        try:
            return query.scalar() or 0
        except Exception:
            # Sin rollback, el resto de consultas de la sesión fallarían.
            self._session.rollback()
            raise
