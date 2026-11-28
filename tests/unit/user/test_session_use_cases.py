"""Casos de uso de sesión: login OAuth, renovación y cierre (H-01)."""

import base64
import hashlib
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest
from src.shared.exceptions import UnauthorizedException
from src.user.application.use_cases.close_session import CloseSessionUseCase
from src.user.application.use_cases.complete_oauth_login import (
    CompleteOAuthLoginUseCase,
)
from src.user.application.use_cases.refresh_session import RefreshSessionUseCase
from src.user.domain.exceptions import InactiveUserError, OAuthLoginError
from src.user.domain.models import User, UserRole


def _oauth(**userinfo):
    oauth = Mock()
    oauth.exchange_code_for_token.return_value = {"access_token": "h.e30.s"}
    oauth.get_userinfo.return_value = {"sub": "1", "email": "a@b.c", **userinfo}
    return oauth


def _login(oauth, user=None):
    users, refresh, signer = Mock(), Mock(), Mock()
    users.find_by_oauth.return_value = user
    users.save.side_effect = lambda new: new
    users.update.side_effect = lambda changed: changed
    refresh.save.return_value = "refresco"
    signer.sign_token.return_value = "acceso"
    use_case = CompleteOAuthLoginUseCase(oauth, users, users, refresh, signer, 30)
    return use_case, users, refresh, signer


def test_login_crea_el_usuario_y_emite_la_sesion():
    use_case, users, refresh, signer = _login(_oauth())

    tokens = use_case.execute("c", "v")

    assert (tokens.access_token, tokens.refresh_token) == ("acceso", "refresco")
    assert users.save.call_args.args[0].role == UserRole.USER
    assert signer.sign_token.call_args.args[0]["email"] == "a@b.c"
    assert refresh.save.call_args.kwargs["family_id"]


def test_login_toma_el_rol_admin_del_access_token():
    oauth = _oauth()
    claims = base64.urlsafe_b64encode(b'{"authorities": ["ROLE_ADMIN"]}').decode()
    oauth.exchange_code_for_token.return_value = {"access_token": f"h.{claims}.s"}
    use_case, _, _, signer = _login(oauth)

    use_case.execute("c", "v")

    assert signer.sign_token.call_args.args[0]["role"] == "admin"


@pytest.mark.parametrize(
    "metodo,respuesta,detalle",
    [
        ("exchange_code_for_token", None, "Failed to exchange code for token"),
        ("exchange_code_for_token", {"x": 1}, "No access token from OAuth2 server"),
        ("get_userinfo", None, "Failed to get user info from OAuth2 server"),
        ("get_userinfo", {"email": "a@b.c"}, "No user id from OAuth2 server"),
        ("get_userinfo", {"sub": "1"}, "No email from OAuth2 server"),
    ],
)
def test_login_rechazado(metodo, respuesta, detalle):
    oauth = _oauth()
    getattr(oauth, metodo).return_value = respuesta
    use_case, users, refresh, _ = _login(oauth)

    with pytest.raises(OAuthLoginError, match=detalle):
        use_case.execute("c", "v")
    users.save.assert_not_called()
    refresh.save.assert_not_called()


def test_login_de_usuario_inactivo():
    inactivo = User(email="a@b.c", username="a", is_active=False)
    use_case, _, refresh, _ = _login(_oauth(), inactivo)

    with pytest.raises(InactiveUserError, match="Usuario inactivo"):
        use_case.execute("c", "v")
    refresh.save.assert_not_called()


def _refresh(rotation, user, started_at=None, refresh=None):
    users, signer = Mock(), Mock()
    refresh = refresh or Mock()
    refresh.rotate.return_value = rotation
    refresh.session_started_at.return_value = started_at
    users.find_by_id.return_value = user
    signer.sign_token.return_value = "acceso"
    return RefreshSessionUseCase(users, refresh, signer, 30, timedelta(days=1))


def test_renovacion_emite_tokens_nuevos():
    user = User(email="a@b.c", username="a")

    tokens = _refresh(("nuevo", "1"), user).execute("viejo")

    assert (tokens.access_token, tokens.refresh_token) == ("acceso", "nuevo")


@pytest.mark.parametrize("hours,renews", [(23, True), (25, False)])
def test_la_sesion_caduca_al_dia_del_inicio(hours, renews):
    refresh = Mock()
    use_case = _refresh(
        ("nuevo", "1"),
        User(email="a@b.c", username="a"),
        started_at=datetime.now(UTC) - timedelta(hours=hours),
        refresh=refresh,
    )

    assert (use_case.execute("viejo") is not None) is renews
    assert refresh.rotate.called is renews


def test_refresh_no_rotable_no_lanza():
    assert _refresh(None, None).execute("viejo") is None


@pytest.mark.parametrize(
    "user", [None, User(email="a@b.c", username="a", is_active=False)]
)
def test_renovacion_de_usuario_no_valido(user):
    with pytest.raises(UnauthorizedException, match="Usuario no valido o inactivo"):
        _refresh(("nuevo", "1"), user).execute("viejo")


def test_cerrar_sesion_revoca_el_hash_del_token():
    refresh = Mock()

    CloseSessionUseCase(refresh, Mock()).execute("plano", None)

    refresh.mark_revoked.assert_called_once_with(hashlib.sha256(b"plano").hexdigest())
