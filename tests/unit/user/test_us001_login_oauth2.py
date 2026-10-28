"""Tests TDD para US-001: Inicio sesión OAuth2"""
from src.user.application.use_cases.login_oauth2 import LoginOAuth2UseCase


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

    def get_authorization_url(self, code_challenge, state=""):
        # El parámetro code_challenge es el valor a enviar al proveedor OAuth2
        return f"http://oauth2/auth?client_id=dev&code_challenge={code_challenge}&state={state}"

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
        assert result["authorization_url"] == "http://oauth2/auth?client_id=dev&code_challenge=test-challenge-abc&state=test-state-xyz"
        assert result["code_verifier"] == "test-verifier-123"
        assert result["state"] == "test-state-xyz"

    def test_login_oauth2_uses_pkce(self):
        """El flujo debe usar PKCE (verifier + challenge)"""
        fake_client = FakeOAuth2Client()
        use_case = LoginOAuth2UseCase(fake_client)

        result = use_case.execute()

        # PKCE debe incluir challenge en la URL de autorización
        assert result is not None
        assert "test-challenge-abc" in result["authorization_url"]
        assert result["code_verifier"] == "test-verifier-123"

    def test_login_oauth2_generates_state(self):
        """Debe generarse state para protección CSRF"""
        fake_client = FakeOAuth2Client()
        use_case = LoginOAuth2UseCase(fake_client)

        result = use_case.execute()

        assert result is not None
        assert "state=" in result["authorization_url"]
        assert result["state"] == "test-state-xyz"