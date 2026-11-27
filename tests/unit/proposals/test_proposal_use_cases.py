"""Reglas de las propuestas de películas y series."""

from datetime import UTC, datetime

import pytest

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
from src.proposals.domain.exceptions import ProposalNotDeletableError
from src.proposals.domain.models import Proposal, ProposalStatus
from src.shared.exceptions import NotFoundException, ValidationException


class Repo:
    def __init__(self, *proposals):
        self.items = {p.id: p for p in proposals}

    def add(self, proposal):
        self.items[proposal.id] = proposal

    def save(self, proposal):
        self.items[proposal.id] = proposal

    def get(self, proposal_id):
        return self.items.get(proposal_id)

    def list_by_user(self, user_id):
        return [p for p in self.items.values() if p.user_id == user_id]

    def list_recent(self, limit):
        return list(self.items.values())[:limit]

    def delete(self, proposal_id):
        return self.items.pop(proposal_id, None) is not None


def _proposal(status=ProposalStatus.PENDING, user_id="u1", notes=None):
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return Proposal("p1", "Dune", user_id, "ana", status, notes, now, now)


def test_enviar_recorta_y_descarta_titulos_vacios():
    repo = Repo()

    created = SubmitProposals(repo).execute("u1", "ana", [" Dune ", "", "  ", "Heat"])

    assert created == 2
    assert sorted(p.title for p in repo.items.values()) == ["Dune", "Heat"]
    assert {(p.user_id, p.username, p.status) for p in repo.items.values()} == {
        ("u1", "ana", ProposalStatus.PENDING)
    }


@pytest.mark.parametrize("titles", [[], ["", "   "]])
def test_enviar_sin_titulos_es_un_error(titles):
    with pytest.raises(ValidationException, match="Al menos un título"):
        SubmitProposals(Repo()).execute("u1", "ana", titles)


def test_el_usuario_solo_ve_las_suyas():
    repo = Repo(_proposal(user_id="otro"))

    assert ListOwnProposals(repo).execute("u1") == []


@pytest.mark.parametrize("status", [ProposalStatus.ADDED, ProposalStatus.REJECTED])
def test_el_autor_borra_las_cerradas(status):
    repo = Repo(_proposal(status))

    DeleteOwnProposal(repo).execute("u1", "p1")

    assert repo.items == {}


@pytest.mark.parametrize("status", [ProposalStatus.PENDING, ProposalStatus.REVIEWED])
def test_el_autor_no_borra_las_abiertas(status):
    repo = Repo(_proposal(status))

    with pytest.raises(ProposalNotDeletableError):
        DeleteOwnProposal(repo).execute("u1", "p1")

    assert "p1" in repo.items


@pytest.mark.parametrize("proposal_id", ["p1", "no-existe"])
def test_borrar_una_ajena_o_inexistente_no_la_encuentra(proposal_id):
    repo = Repo(_proposal(ProposalStatus.ADDED, user_id="otro"))

    with pytest.raises(NotFoundException):
        DeleteOwnProposal(repo).execute("u1", proposal_id)

    assert "p1" in repo.items


def test_actualizar_cambia_solo_lo_indicado():
    repo = Repo(_proposal(notes="vieja"))

    updated = UpdateProposal(repo).execute("p1", "revisada", None)

    assert (updated.status, updated.admin_notes) == (ProposalStatus.REVIEWED, "vieja")
    assert updated.updated_at > updated.created_at
    assert UpdateProposal(repo).execute("p1", None, "").admin_notes == ""
    assert repo.items["p1"].status == ProposalStatus.REVIEWED


def test_actualizar_con_estado_desconocido_es_un_error():
    with pytest.raises(ValidationException):
        UpdateProposal(Repo(_proposal())).execute("p1", "aprobado", None)


def test_administrar_una_inexistente_no_la_encuentra():
    with pytest.raises(NotFoundException):
        UpdateProposal(Repo()).execute("x", "revisada", None)
    with pytest.raises(NotFoundException):
        DeleteProposal(Repo()).execute("x")


def test_el_administrador_lista_y_borra_cualquiera():
    repo = Repo(_proposal())

    assert [p.id for p in ListProposals(repo).execute(10)] == ["p1"]
    DeleteProposal(repo).execute("p1")
    assert repo.items == {}
