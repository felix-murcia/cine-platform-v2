"""C-07: reutilizar un refresh token revoca la familia de forma persistente."""

from datetime import UTC, datetime, timedelta

from src.bootstrap.container import new_session
from src.bootstrap.unit_of_work import SqlAlchemyUnitOfWork
from src.shared.config import REFRESH_COOKIE_NAME
from src.user.adapters.persistence.refresh_token_model import RefreshTokenModel
from src.user.domain.models import User

REFRESH = "/api/v1/users/auth/refresh"


def _login() -> str:
    session = new_session()
    uow = SqlAlchemyUnitOfWork(session)
    user = uow.users.save(User(email="r@test.c", username="r"))
    token = uow.refresh_tokens.save(
        str(user.id), "jti-1", "familia-1", datetime.now(UTC) + timedelta(days=1)
    )
    uow.commit()
    session.close()
    return token


def _envejecer_revocaciones() -> None:
    """Sitúa las rotaciones fuera del margen para varias pestañas."""
    session = new_session()
    revocados = session.query(RefreshTokenModel).filter(
        RefreshTokenModel.revoked_at.isnot(None)
    )
    for token in revocados:
        token.revoked_at -= timedelta(minutes=1)
    session.commit()
    session.close()


def _refresh(client, token):
    client.cookies.clear()
    return client.post(REFRESH, headers={"cookie": f"{REFRESH_COOKIE_NAME}={token}"})


def test_tras_la_reutilizacion_el_token_nuevo_tambien_se_rechaza(client):
    original = _login()
    rotado = _refresh(client, original)
    assert rotado.status_code == 200
    nuevo = rotado.cookies[REFRESH_COOKIE_NAME]

    _envejecer_revocaciones()
    assert _refresh(client, original).status_code == 401
    assert _refresh(client, nuevo).status_code == 401
