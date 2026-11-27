"""Rutas de las propuestas de películas y series."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.bootstrap.container import proposal_repository
from src.bootstrap.deps import get_session
from src.proposals.adapters.incoming.schemas import PropuestaCreate, PropuestaUpdate
from src.proposals.application.use_cases.admin_proposals import (
    DeleteProposal,
    ListProposals,
    UpdateProposal,
)
from src.proposals.application.use_cases.user_proposals import (
    DeleteOwnProposal,
    ListOwnProposals,
    SubmitProposals,
)
from src.proposals.domain.models import Proposal
from src.shared.adapters.incoming.auth_deps import (
    get_current_user,
    require_admin,
    require_csrf,
)

router = APIRouter(tags=["proposals"])


def _out(proposal: Proposal) -> dict:
    return {
        "id": proposal.id,
        "titulo": proposal.title,
        "username": proposal.username,
        "estado": proposal.status.value,
        "notas_admin": proposal.admin_notes,
        "created_at": proposal.created_at.isoformat(),
    }


def _listing(proposals: list[Proposal]) -> dict:
    return {"success": True, "items": [_out(p) for p in proposals]}


@router.get("/proposals")
def list_own_proposals(
    session: Session = Depends(get_session), user=Depends(get_current_user)
):
    """Propuestas del usuario autenticado."""
    use_case = ListOwnProposals(proposal_repository(session))
    return _listing(use_case.execute(str(user.id)))


@router.post("/proposals")
def submit_proposals(
    payload: PropuestaCreate,
    session: Session = Depends(get_session),
    user=Depends(get_current_user),
    _csrf=Depends(require_csrf),
):
    """Proponer uno o varios títulos."""
    created = SubmitProposals(proposal_repository(session)).execute(
        str(user.id), user.username, payload.titulos
    )
    return {"success": True, "created": created}


@router.delete("/proposals/{proposal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_own_proposal(
    proposal_id: str,
    session: Session = Depends(get_session),
    user=Depends(get_current_user),
    _csrf=Depends(require_csrf),
):
    """Eliminar una propuesta propia ya cerrada."""
    DeleteOwnProposal(proposal_repository(session)).execute(str(user.id), proposal_id)


@router.get("/admin/propuestas")
def admin_list_proposals(
    limit: int = Query(50, ge=1, le=200),
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
):
    """Lista de propuestas de usuarios."""
    return _listing(ListProposals(proposal_repository(session)).execute(limit))


@router.put("/admin/propuestas/{propuesta_id}")
def admin_update_proposal(
    propuesta_id: str,
    payload: PropuestaUpdate,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    """Actualizar estado o notas de una propuesta."""
    use_case = UpdateProposal(proposal_repository(session))
    return _out(use_case.execute(propuesta_id, payload.estado, payload.notas_admin))


@router.delete(
    "/admin/propuestas/{propuesta_id}", status_code=status.HTTP_204_NO_CONTENT
)
def admin_delete_proposal(
    propuesta_id: str,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    """Eliminar una propuesta."""
    DeleteProposal(proposal_repository(session)).execute(propuesta_id)
