"""Acciones del usuario sobre sus propuestas."""

from uuid import uuid4

from src.proposals.domain.exceptions import ProposalNotDeletableError
from src.proposals.domain.models import Proposal, ProposalStatus
from src.proposals.domain.ports import ProposalRepository
from src.shared.exceptions import NotFoundException, ValidationException
from src.shared.kernel.clock import utcnow


class SubmitProposals:
    def __init__(self, proposals: ProposalRepository):
        self._proposals = proposals

    def execute(self, user_id: str, username: str, titles: list[str]) -> int:
        clean = [title.strip() for title in titles if title.strip()]
        if not clean:
            raise ValidationException("Al menos un título es requerido")
        now = utcnow()
        for title in clean:
            self._proposals.add(
                Proposal(
                    str(uuid4()),
                    title,
                    user_id,
                    username,
                    ProposalStatus.PENDING,
                    None,
                    now,
                    now,
                )
            )
        return len(clean)


class ListOwnProposals:
    def __init__(self, proposals: ProposalRepository):
        self._proposals = proposals

    def execute(self, user_id: str) -> list[Proposal]:
        return self._proposals.list_by_user(user_id)


class DeleteOwnProposal:
    def __init__(self, proposals: ProposalRepository):
        self._proposals = proposals

    def execute(self, user_id: str, proposal_id: str) -> None:
        proposal = self._proposals.get(proposal_id)
        if proposal is None or proposal.user_id != user_id:
            raise NotFoundException("Propuesta", proposal_id)
        if not proposal.can_be_deleted_by_author():
            raise ProposalNotDeletableError()
        self._proposals.delete(proposal_id)
