"""Tests TDD para US-001: Inicio sesión OAuth2"""
import hashlib
import base64

from src.user.application.use_cases.login_oauth2 import LoginOAuth2UseCase


def _expected_challenge(code_verifier: str) -> str:
    """Challenge S256 de un code_verifier (mismo algoritmo que el cliente real)."""
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


class FakeOAuth2Client:
    """Fake implementation para tests - simula comportamiento real"""

    def __init__(self):
        self.generated_verifier = "test-verifier-123"
        self.generated_challenge = "test-challenge-abc"
        self.generated_state = "test-state-xyz"

    def generate_pkce_pair(self):
        return (self.generated_verifier, self.generated_challenge)

    def generate_state(self):
        return self.generated_state

    def get_authorization_url(self, code_verifier, state=""):
        # Calcular challenge S256 a partir del verifier, como hace el cliente
        # OAuth2 real (src/user/adapters/outgoing/oauth2_client.py).
        import hashlib
        import base64

        digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
        challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
        return f"http://oauth2/auth?client_id=dev&code_challenge={challenge}&state={state}"

    def exchange_code_for_token(self, code, code_verifier):
        return {"access_token": "fake-token"}

    def get_userinfo(self, access_token):
        return {"sub": "user123", "email": "test@example.com", "roles": ["ROLE_USER"]}

    def revoke_token(self, token):
        return True

    def refresh_access_token(self, refresh_token):
        return {"access_token": "new-fake-token"}


class TestUS001LoginOAuth2:
    """US-001 - Iniciar sessions mediante OAuth2"""

    def test_login_oauth2_initiates_flow(self):
        """El caso de uso debe iniciar el flujo OAuth2"""
        fake_client = FakeOAuth2Client()
        use_case = LoginOAuth2UseCase(fake_client)

        result = use_case.execute()

        assert result is not None
        expected_challenge = _expected_challenge("test-verifier-123")
        assert result["authorization_url"] == (
            f"http://oauth2/auth?client_id=dev&code_challenge={expected_challenge}"
            f"&state=test-state-xyz"
        )
        assert result["code_verifier"] == "test-verifier-123"
        assert result["state"] == "test-state-xyz"

    def test_login_oauth2_uses_pkce(self):
        """El flujo debe usar PKCE (verifier + challenge)"""
        fake_client = FakeOAuth2Client()
        use_case = LoginOAuth2UseCase(fake_client)

        result = use_case.execute()

        # PKCE debe incluir challenge en la URL de autorización
        assert result is not None
        expected_challenge = _expected_challenge("test-verifier-123")
        assert expected_challenge in result["authorization_url"]
        assert result["code_verifier"] == "test-verifier-123"

    def test_login_oauth2_generates_state(self):
        """Debe generarse state para protección CSRF"""
        fake_client = FakeOAuth2Client()
        use_case = LoginOAuth2UseCase(fake_client)

        result = use_case.execute()

        assert result is not None
        assert "state=" in result["authorization_url"]
        assert result["state"] == "test-state-xyz"