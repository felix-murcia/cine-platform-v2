"""C-07: reutilizar un refresh token revoca la familia de forma persistente."""

from datetime import UTC, datetime, timedelta

from adapters.config.container import new_session
from adapters.outgoing.repositories.postgresql.unit_of_work import SqlAlchemyUnitOfWork
from src.shared.config import REFRESH_COOKIE_NAME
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


def _refresh(client, token):
    client.cookies.clear()
    return client.post(REFRESH, headers={"cookie": f"{REFRESH_COOKIE_NAME}={token}"})


def test_tras_la_reutilizacion_el_token_nuevo_tambien_se_rechaza(client):
    original = _login()
    rotado = _refresh(client, original)
    assert rotado.status_code == 200
    nuevo = rotado.cookies[REFRESH_COOKIE_NAME]

    assert _refresh(client, original).status_code == 401
    assert _refresh(client, nuevo).status_code == 401
