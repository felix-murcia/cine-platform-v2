"""Gestión de las propuestas por el administrador."""

from src.proposals.domain.models import Proposal, ProposalStatus
from src.proposals.domain.ports import ProposalRepository
from src.shared.exceptions import NotFoundException, ValidationException
from src.shared.kernel.clock import utcnow


def _status(value: str) -> ProposalStatus:
    try:
        return ProposalStatus(value)
    except ValueError:
        raise ValidationException(f"Estado desconocido: {value}") from None


class ListProposals:
    def __init__(self, proposals: ProposalRepository):
        self._proposals = proposals

    def execute(self, limit: int) -> list[Proposal]:
        return self._proposals.list_recent(limit)


class UpdateProposal:
    def __init__(self, proposals: ProposalRepository):
        self._proposals = proposals

    def execute(
        self, proposal_id: str, status: str | None, admin_notes: str | None
    ) -> Proposal:
        proposal = self._proposals.get(proposal_id)
        if proposal is None:
            raise NotFoundException("Propuesta", proposal_id)
        if status is not None:
            proposal.status = _status(status)
        if admin_notes is not None:
            proposal.admin_notes = admin_notes
        proposal.updated_at = utcnow()
        self._proposals.save(proposal)
        return proposal


class DeleteProposal:
    def __init__(self, proposals: ProposalRepository):
        self._proposals = proposals

    def execute(self, proposal_id: str) -> None:
        if not self._proposals.delete(proposal_id):
            raise NotFoundException("Propuesta", proposal_id)
