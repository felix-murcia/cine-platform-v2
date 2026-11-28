"""Dos pestañas: reutilizar un refresh recién rotado no cierra la sesión."""

from datetime import timedelta
from uuid import uuid4

import pytest
from src.shared.kernel.clock import utcnow
from src.user.adapters.persistence.refresh_token_model import RefreshTokenModel
from src.user.adapters.persistence.refresh_token_repository import (
    PostgresRefreshTokenRepository,
)
from src.user.adapters.persistence.user_model import UserModel


@pytest.mark.parametrize(
    ("segundos_desde_la_rotacion", "sucesor_sigue_valido"), [(0, True), (60, False)]
)
def test_reutilizacion_de_un_refresh_rotado(
    session, segundos_desde_la_rotacion, sucesor_sigue_valido
):
    repo = PostgresRefreshTokenRepository(session, auto_commit=False)
    usuario = UserModel(email=f"{uuid4()}@t.c", username=str(uuid4()))
    session.add(usuario)
    session.flush()
    token = repo.save(usuario.id, str(uuid4()), "familia", utcnow() + timedelta(days=1))
    sucesor, _ = repo.rotate(token, 1)
    usado = (
        session.query(RefreshTokenModel)
        .filter(RefreshTokenModel.revoked_at.isnot(None))
        .one()
    )
    usado.revoked_at -= timedelta(seconds=segundos_desde_la_rotacion)
    session.flush()

    assert repo.rotate(token, 1) is None
    assert (repo.rotate(sucesor, 1) is not None) is sucesor_sigue_valido


def test_la_sesion_empieza_con_el_primer_token_de_la_familia(session):
    repo = PostgresRefreshTokenRepository(session, auto_commit=False)
    usuario = UserModel(email=f"{uuid4()}@t.c", username=str(uuid4()))
    session.add(usuario)
    session.flush()
    token = repo.save(usuario.id, str(uuid4()), "origen", utcnow() + timedelta(days=1))
    primero = (
        session.query(RefreshTokenModel)
        .filter(RefreshTokenModel.family_id == "origen")
        .one()
    )
    primero.created_at -= timedelta(days=3)
    session.flush()
    sucesor, _ = repo.rotate(token, 1)

    inicio = repo.session_started_at(sucesor)

    assert utcnow() - inicio >= timedelta(days=3)
    assert repo.session_started_at("desconocido") is None

