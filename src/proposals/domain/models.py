"""Propuesta de película o serie enviada por un usuario."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ProposalStatus(StrEnum):
    PENDING = "pendiente"
    REVIEWED = "revisada"
    ADDED = "añadida"
    REJECTED = "rechazada"


_CLOSED = frozenset({ProposalStatus.ADDED, ProposalStatus.REJECTED})


@dataclass
class Proposal:
    id: str
    title: str
    user_id: str | None
    username: str | None
    status: ProposalStatus
    admin_notes: str | None
    created_at: datetime
    updated_at: datetime

    def can_be_deleted_by_author(self) -> bool:
        return self.status in _CLOSED
