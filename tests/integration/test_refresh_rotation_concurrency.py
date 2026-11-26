"""A-20: dos rotaciones simultaneas del mismo token no emiten dos sucesores."""

import threading
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from adapters.outgoing.repositories.postgresql.refresh_token_repository import (
    PostgresRefreshTokenRepository,
)
from infrastructure.database.models.user import UserModel
from sqlalchemy.orm import Session


def test_la_segunda_rotacion_espera_y_se_rechaza(session_with_commit):
    engine = session_with_commit.get_bind().engine
    setup = PostgresRefreshTokenRepository(session_with_commit, auto_commit=False)
    usuario = UserModel(email=f"{uuid4()}@t.c", username=str(uuid4()))
    session_with_commit.add(usuario)
    session_with_commit.flush()
    token = setup.save(
        usuario.id, str(uuid4()), str(uuid4()), datetime.now(UTC) + timedelta(days=1)
    )
    session_with_commit.commit()
    first, second = Session(bind=engine), Session(bind=engine)
    results = []
    try:
        winner = PostgresRefreshTokenRepository(first, auto_commit=False)
        assert winner.rotate(token, 1) is not None

        loser = PostgresRefreshTokenRepository(second, auto_commit=False)
        thread = threading.Thread(target=lambda: results.append(loser.rotate(token, 1)))
        thread.start()
        thread.join(timeout=1)
        first.commit()
        thread.join(timeout=10)

        assert results == [None]
    finally:
        first.close()
        second.rollback()
        second.close()
