"""Repositorio PostgreSQL de las propuestas."""

from src.proposals.adapters.persistence.proposal_model import ProposalModel
from src.proposals.domain.models import Proposal, ProposalStatus
from src.shared.persistence.repository_base import PostgresRepository


def _to_domain(row: ProposalModel) -> Proposal:
    return Proposal(
        row.id,
        row.titulo,
        row.user_id,
        row.username,
        ProposalStatus(row.estado),
        row.notas_admin,
        row.created_at,
        row.updated_at,
    )


def _to_model(proposal: Proposal) -> ProposalModel:
    return ProposalModel(
        id=proposal.id,
        titulo=proposal.title,
        user_id=proposal.user_id,
        username=proposal.username,
        estado=proposal.status.value,
        notas_admin=proposal.admin_notes,
        created_at=proposal.created_at,
        updated_at=proposal.updated_at,
    )


class PostgresProposalRepository(PostgresRepository[Proposal]):
    def add(self, proposal: Proposal) -> None:
        self._session.add(_to_model(proposal))
        self._persist()

    def save(self, proposal: Proposal) -> None:
        self._session.merge(_to_model(proposal))
        self._persist()

    def get(self, proposal_id: str) -> Proposal | None:
        row = self._session.get(ProposalModel, proposal_id)
        return _to_domain(row) if row else None

    def list_by_user(self, user_id: str) -> list[Proposal]:
        return self._list(self._session.query(ProposalModel).filter_by(user_id=user_id))

    def list_recent(self, limit: int) -> list[Proposal]:
        return self._list(self._session.query(ProposalModel), limit)

    def delete(self, proposal_id: str) -> bool:
        deleted = self._session.query(ProposalModel).filter_by(id=proposal_id).delete()
        self._persist()
        return deleted > 0

    def _list(self, query, limit: int | None = None) -> list[Proposal]:
        newest_first = query.order_by(ProposalModel.created_at.desc())
        return [_to_domain(row) for row in newest_first.limit(limit)]
