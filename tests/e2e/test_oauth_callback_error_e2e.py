"""C-05: el callback OAuth no refleja datos del cliente."""

from urllib.parse import parse_qs, urlsplit

from src.shared.config import PUBLIC_FRONTEND_URL

CALLBACK = "/api/v1/users/auth/callback"
PAYLOAD = '";alert(1)//</script>'


def test_error_redirige_al_login_propio_sin_reflejar_html(client):
    response = client.get(
        CALLBACK,
        params={"code": "c", "state": "s", "error": PAYLOAD},
        headers={"referer": "https://atacante.example/<script>"},
        follow_redirects=False,
    )

    assert response.status_code == 303
    location = urlsplit(response.headers["location"])
    esperado = urlsplit(PUBLIC_FRONTEND_URL)
    assert (location.scheme, location.netloc) == (esperado.scheme, esperado.netloc)
    assert location.path == "/login"
    assert parse_qs(location.query) == {"error": [PAYLOAD]}
    assert "<script>" not in response.text
    assert "<script>" not in response.headers["location"]


def test_error_sin_code_tambien_redirige(client):
    response = client.get(
        CALLBACK,
        params={"state": "s", "error": "access_denied"},
        follow_redirects=False,
    )

    assert response.status_code == 303
