"""Persistencia de las propuestas contra PostgreSQL."""

from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import src.bootstrap.models  # noqa: F401  (registra users para la clave ajena)

from src.proposals.adapters.persistence.proposal_model import ProposalModel
from src.proposals.adapters.persistence.proposal_repository import (
    PostgresProposalRepository,
)
from src.proposals.domain.models import Proposal, ProposalStatus
from src.shared.kernel.clock import utcnow

pytestmark = pytest.mark.integration


def _proposal(title, age_minutes=0):
    moment = utcnow() - timedelta(minutes=age_minutes)
    return Proposal(
        str(uuid4()),
        title,
        None,
        "ana",
        ProposalStatus.PENDING,
        None,
        moment,
        moment,
    )


@pytest.fixture
def session(connection):
    with Session(bind=connection, join_transaction_mode="create_savepoint") as s:
        s.query(ProposalModel).delete()
        yield s


def test_guarda_lista_por_fecha_actualiza_y_borra(session):
    repo = PostgresProposalRepository(session)
    old, new = _proposal("Antigua", age_minutes=5), _proposal("Nueva")
    repo.add(old)
    repo.add(new)

    assert repo.list_recent(10) == [new, old]
    assert repo.list_recent(1) == [new]
    assert repo.list_by_user("nadie") == []

    old.status, old.admin_notes = ProposalStatus.ADDED, "Lista"
    repo.save(old)
    session.expire_all()
    assert repo.get(old.id) == old
    assert repo.delete(old.id) is True
    assert repo.delete(old.id) is False
    assert repo.get(old.id) is None


def test_la_base_de_datos_rechaza_un_estado_desconocido(session):
    session.add(ProposalModel(id=str(uuid4()), titulo="X", estado="aprobado"))

    with pytest.raises(IntegrityError):
        session.flush()
