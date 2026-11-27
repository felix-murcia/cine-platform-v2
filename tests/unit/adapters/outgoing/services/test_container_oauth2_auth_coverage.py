"""Tests de cobertura para adaptadores de configuración y servicios (Adapters ≥ 80%)."""

from unittest.mock import MagicMock, Mock, patch

import pytest

# ----------------------------- container.py -----------------------------


def test_new_session_creates_engine_once(monkeypatch):
    import src.bootstrap.session as session_module

    # monkeypatch restaura el engine: el sessionmaker falso no debe filtrarse.
    monkeypatch.setattr(session_module, "_engine", None)
    monkeypatch.setattr(session_module, "_Session", None)

    with patch("src.bootstrap.session.create_engine", return_value=Mock()) as mock_create_engine,          patch("src.bootstrap.session.sessionmaker", return_value=lambda: object()) as mock_sessionmaker,          patch("src.bootstrap.session.install_ddl_guard"):
        from src.bootstrap.container import new_session

        s = new_session()
        assert s is not None
        mock_create_engine.assert_called_once()
        mock_sessionmaker.assert_called_once()


def test_container_remaining_factories():
    import src.bootstrap.container as container_mod
    
    # Patch config values directly in the container module (they were imported at module load time)
    config_values = {
        "TRANSMISSION_URL": "http://test",
        "TRANSMISSION_USER": "user",
        "TRANSMISSION_PASS": "pass",
        "PROWLARR_URL": "http://test",
        "PROWLARR_API_KEY": "key",
        "JACKETT_URL": "http://test",
        "JACKETT_API_KEY": "key",
        "FFMPEG_API_URL": "http://test",
        "FFMPEG_API_KEY": "key",
        "OAUTH2_URL": "http://test",
        "OAUTH2_CLIENT_ID": "cid",
        "OAUTH2_CLIENT_SECRET": "secret",
        "OAUTH2_REDIRECT_URI": "http://cb",
        "DOWNLOADS_FOLDER": "/tmp",
        "MOVIES_FOLDER": "/movies",
        "SERIES_FOLDER": "/series",
    }
    
    # Patch the config values in the container module directly
    for key, value in config_values.items():
        setattr(container_mod, key, value)
    
    # Reset cached singletons to pick up new config values
    container_mod._oauth2_client = None
    container_mod._jwt_service = None
    container_mod._auth_service = None
    container_mod._encoder_service = None
    container_mod._ffmpeg_api_client = None
    container_mod._optimization_queue = None
    container_mod._torrent_optimizer_service = None
    container_mod._media_storage = None
    container_mod._prowlarr_indexer = None
    container_mod._jackett_indexer = None
    container_mod._torrent_client = None
    container_mod._metadata_provider = None
    container_mod._poster_service = None
    container_mod._downloaded_files_remover = None
    
    from src.bootstrap.container import (
        auth_service,
        encoder_service,
        jackett_indexer,
        jwt_service,
        media_storage,
        metadata_provider,
        oauth2_client,
        optimization_queue,
        prowlarr_indexer,
        torrent_client,
    )
    instances = [
        oauth2_client(), jwt_service(), auth_service(), encoder_service(),
        optimization_queue(), media_storage(), prowlarr_indexer(),
        jackett_indexer(), torrent_client(), metadata_provider(),
    ]
    assert all(inst is not None for inst in instances)


# ----------------------------- oauth2_client.py -----------------------------


def _make_client():
    from src.user.adapters.outgoing.oauth2_client import OAuth2Client
    return OAuth2Client(
        base_url="http://oauth", client_id="cid", client_secret="csecret",
        redirect_uri="http://cb",
    )


def test_oauth2_generate_pkce_pair():
    client = _make_client()
    verifier, challenge = client.generate_pkce_pair()
    assert isinstance(verifier, str) and len(verifier) > 0
    assert isinstance(challenge, str) and len(challenge) > 0
    assert verifier != challenge


def test_oauth2_generate_state():
    client = _make_client()
    s1 = client.generate_state()
    s2 = client.generate_state()
    assert isinstance(s1, str) and len(s1) > 0
    assert s1 != s2


def test_oauth2_pkce_challenge():
    client = _make_client()
    c1 = client._pkce_challenge("verifier")
    c2 = client._pkce_challenge("verifier")
    assert c1 == c2
    assert c1 != "verifier"


def test_oauth2_authorization_url():
    client = _make_client()
    client._public_base_url = "http://public"
    url = client.get_authorization_url("verifier123", state="st1")
    assert "http://public/authorize" in url
    assert "response_type=code" in url
    assert "client_id=cid" in url
    assert "state=st1" in url


def test_oauth2_authorization_url_default_public():
    client = _make_client()
    url = client.get_authorization_url("verifier123")
    assert "http://oauth/authorize" in url


def test_oauth2_exchange_code_for_token_exito():
    from src.user.adapters.outgoing.oauth2_client import OAuth2Client
    client = _make_client()
    mock_resp = Mock()
    mock_resp.raise_for_status = Mock()
    mock_resp.json = Mock(return_value={"access_token": "tok"})
    client._client = Mock()
    client._client.post.return_value = mock_resp

    result = client.exchange_code_for_token("code123", "verifier123")
    assert result == {"access_token": "tok"}
    client._client.post.assert_called_once()


def test_oauth2_exchange_code_for_token_falla():
    client = _make_client()
    client._client = Mock()
    client._client.post.side_effect = Exception("error de red")
    result = client.exchange_code_for_token("code123", "verifier123")
    assert result is None


def test_oauth2_get_userinfo_exito():
    client = _make_client()
    mock_resp = Mock()
    mock_resp.raise_for_status = Mock()
    mock_resp.json = Mock()
    mock_resp.json.return_value = {"sub": "u1", "email": "a@b.c"}
    client._client = Mock()
    client._client.get.return_value = mock_resp

    result = client.get_userinfo("tok123")
    assert result == {"sub": "u1", "email": "a@b.c"}


def test_oauth2_get_userinfo_falla():
    client = _make_client()
    client._client = Mock()
    client._client.get.side_effect = Exception("error")
    result = client.get_userinfo("tok123")
    assert result is None


def test_oauth2_revoke_token_exito():
    client = _make_client()
    mock_resp = Mock()
    mock_resp.status_code = 200
    client._client = Mock()
    client._client.post.return_value = mock_resp

    assert client.revoke_token("tok123") is True


def test_oauth2_revoke_token_falla():
    client = _make_client()
    mock_resp = Mock()
    mock_resp.status_code = 400
    client._client = Mock()
    client._client.post.return_value = mock_resp

    assert client.revoke_token("tok123") is False


def test_oauth2_refresh_access_token_exito():
    client = _make_client()
    mock_resp = Mock()
    mock_resp.raise_for_status = Mock()
    mock_resp.json = Mock(return_value={"access_token": "nuevo"})
    client._client = Mock()
    client._client.post.return_value = mock_resp

    result = client.refresh_access_token("refresh123")
    assert result == {"access_token": "nuevo"}


def test_oauth2_refresh_access_token_falla():
    client = _make_client()
    client._client = Mock()
    client._client.post.side_effect = Exception("error")
    result = client.refresh_access_token("refresh123")
    assert result is None


# ----------------------------- auth_service.py -----------------------------


def test_auth_service_verify_token():
    from src.user.adapters.outgoing.auth_service import AuthService
    jwt = Mock()
    jwt.decode_token.return_value = {"sub": "u1", "roles": ["admin"]}
    svc = AuthService(jwt_service=jwt)
    result = svc.verify_token("tok")
    assert result == {"sub": "u1", "roles": ["admin"]}
    jwt.decode_token.assert_called_once_with("tok")


def test_auth_service_extract_roles_exito():
    from src.user.adapters.outgoing.auth_service import AuthService
    jwt = Mock()
    jwt.decode_token.return_value = {"sub": "u1", "roles": ["admin", "user"]}
    svc = AuthService(jwt_service=jwt)
    sub, roles = svc.extract_roles_from_token("tok")
    assert sub == "u1"
    assert roles == ["admin", "user"]


def test_auth_service_extract_roles_token_none():
    from src.user.adapters.outgoing.auth_service import AuthService
    jwt = Mock()
    jwt.decode_token.return_value = None
    svc = AuthService(jwt_service=jwt)
    sub, roles = svc.extract_roles_from_token("tok")
    assert sub == ""
    assert roles == []


def test_auth_service_extract_roles_sin_campos():
    from src.user.adapters.outgoing.auth_service import AuthService
    jwt = Mock()
    jwt.decode_token.return_value = {}
    svc = AuthService(jwt_service=jwt)
    sub, roles = svc.extract_roles_from_token("tok")
    assert sub == ""
    assert roles == []


def test_oauth2_revoke_autentica_al_cliente_como_el_resto_de_llamadas():
    client = _make_client()
    client._client = Mock()
    client._client.post.return_value = Mock(status_code=200)

    client.revoke_token("tok123")

    kwargs = client._client.post.call_args.kwargs
    assert kwargs["data"] == {"token": "tok123"}
    assert kwargs["auth"] == (client._client_id, client._client_secret)
