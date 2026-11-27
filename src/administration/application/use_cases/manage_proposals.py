"""Propuestas de contenido enviadas por usuarios."""

import logging

from src.administration.domain.ports import ProposalRepository
from src.shared.exceptions import NotFoundException

logger = logging.getLogger(__name__)


class ProposalsUseCase:
    def __init__(self, proposals: ProposalRepository):
        self._proposals = proposals

    def list_recent(self, limit: int) -> list[dict]:
        try:
            return self._proposals.list_recent(limit)
        except Exception:
            logger.warning("Error obteniendo propuestas", exc_info=True)
            return []

    def update(
        self, proposal_id: str, status: str | None, admin_notes: str | None
    ) -> dict:
        proposal = self._proposals.update(proposal_id, status, admin_notes)
        if proposal is None:
            raise NotFoundException("Propuesta", proposal_id)
        return proposal

    def delete(self, proposal_id: str) -> None:
        if not self._proposals.delete(proposal_id):
            raise NotFoundException("Propuesta", proposal_id)
