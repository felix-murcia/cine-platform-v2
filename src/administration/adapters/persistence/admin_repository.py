"""Persistencia del panel de administración."""

from sqlalchemy import func, text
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


def _proposal(row) -> dict:
    return {
        "id": str(row[0]),
        "titulo": row[1],
        "username": row[2],
        "estado": row[3],
        "notas_admin": row[4],
        "created_at": row[5].isoformat() if row[5] else None,
    }


class PostgresProposalRepository:
    def __init__(self, session: Session):
        self._session = session

    def list_recent(self, limit: int) -> list[dict]:
        rows = self._session.execute(
            text("""
            SELECT id, titulo, username, estado, notas_admin, created_at
            FROM propuestas
            ORDER BY created_at DESC
            LIMIT :limit
        """),
            {"limit": limit},
        ).fetchall()
        return [_proposal(row) for row in rows]

    def update(
        self, proposal_id: str, status: str | None, admin_notes: str | None
    ) -> dict | None:
        row = self._session.execute(
            text("""
            UPDATE propuestas
            SET estado = COALESCE(:estado, estado),
                notas_admin = COALESCE(:notas_admin, notas_admin),
                updated_at = CURRENT_TIMESTAMP
            WHERE id = :id
            RETURNING id, titulo, username, estado, notas_admin, created_at
        """),
            {"id": proposal_id, "estado": status, "notas_admin": admin_notes},
        ).fetchone()
        return _proposal(row) if row else None

    def delete(self, proposal_id: str) -> bool:
        result = self._session.execute(
            text("DELETE FROM propuestas WHERE id = :id"), {"id": proposal_id}
        )
        return result.rowcount != 0
