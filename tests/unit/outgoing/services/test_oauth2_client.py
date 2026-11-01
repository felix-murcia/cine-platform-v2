"""Tests del adaptador OAuth2: URL de autorización frente a URL interna.

El navegador debe recibir una URL alcanzable desde el host, mientras que las
llamadas servidor-servidor (`/token`, `/userinfo`, `/revoke`) usan la URL
interna de la red de contenedores. Antes solo existía una: en Docker el
navegador recibía `http://oauth2-mock:9999/...`, que no resuelve.
"""
from adapters.outgoing.services.oauth2_client import OAuth2Client
from urllib.parse import parse_qs, urlparse

INTERNAL_URL = "http://oauth2-mock:9999/oauth2"
PUBLIC_URL = "http://localhost:9991/oauth2"
REDIRECT_URI = "http://localhost:3003/auth/callback"


def _build_client(public_base_url=PUBLIC_URL) -> OAuth2Client:
    return OAuth2Client(
        base_url=INTERNAL_URL,
        client_id="dev-client-id",
        client_secret="dev-client-secret",
        redirect_uri=REDIRECT_URI,
        public_base_url=public_base_url,
    )


class TestAuthorizationUrl:
    """La URL de autorización se construye con la URL pública."""

    def test_usa_la_url_publica(self):
        url = _build_client().get_authorization_url("verifier", "state-1")

        assert url.startswith(f"{PUBLIC_URL}/authorize?")
        assert INTERNAL_URL not in url

    def test_incluye_redirect_uri_configurado(self):
        url = _build_client().get_authorization_url("verifier", "state-1")

        from urllib.parse import quote
        assert quote(REDIRECT_URI, safe="") in url

    def test_codifica_los_parametros(self):
        url = _build_client().get_authorization_url("verifier", "state-1")

        query = parse_qs(urlparse(url).query)
        assert query["redirect_uri"] == [REDIRECT_URI]
        assert query["scope"] == ["openid profile email"]
        assert query["state"] == ["state-1"]
        assert query["code_challenge_method"] == ["S256"]
        assert " " not in url

    def test_sin_url_publica_usa_la_interna(self):
        client = OAuth2Client(
            base_url=INTERNAL_URL,
            client_id="dev-client-id",
            client_secret="dev-client-secret",
            redirect_uri=REDIRECT_URI,
        )

        url = client.get_authorization_url("verifier", "state-1")

        assert url.startswith(f"{INTERNAL_URL}/authorize?")
