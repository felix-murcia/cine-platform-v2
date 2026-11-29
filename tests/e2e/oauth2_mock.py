"""OAuth2 mock para tests E2E de Fase 9.

Reproduce el servidor OAuth2 externo de forma determinista, sin depender de
imágenes externas ni de credenciales reales. Implementa los endpoints que
consume `src/user/adapters/outgoing/oauth2_client.py`:

- GET  /oauth2/authorize -> redirect con code y state (PKCE). Acepta `?sub=`
  para elegir el perfil devuelto en /userinfo (default: oauth-user-1 = ana).
- POST /oauth2/token     -> access_token tras validar code + code_verifier.
- GET  /oauth2/userinfo  -> perfil de usuario (requiere Bearer válido).
- POST /oauth2/revoke    -> 200.

El code se genera aleatoriamente y se asocia al code_challenge recibido en
el authorize. El token valida que el code_verifier enviada en /token hace
match con el challenge guardado.

No es código de producción: solo infraestructura de test para E2E reproducible.
"""
from __future__ import annotations

import base64
import hashlib
import secrets
from typing import Dict, Optional

import argparse
import os
from fastapi import Depends, FastAPI, Form, Header, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
import uvicorn

app = FastAPI(title="oauth2-mock-e2e")
security = HTTPBasic()

# Almacenamiento en memoria: code -> {code_challenge, redirect_uri, state, sub}
_codes: Dict[str, dict] = {}

# Credenciales aceptadas (coinciden con .env.example de desarrollo).
# Configurables para reutilizar el mock fuera del entorno E2E (Compose).
EXPECTED_CLIENT_ID = os.getenv("OAUTH2_CLIENT_ID", "dev-client-id")
EXPECTED_CLIENT_SECRET = os.getenv("OAUTH2_CLIENT_SECRET", "dev-client-secret")
EXPECTED_REDIRECT_URI = os.getenv(
    "OAUTH2_REDIRECT_URI", "http://localhost:3001/auth/callback"
)

# Perfiles de usuario disponibles. La clave `sub` debe coincidir con el
# `oauth_id` del usuario en la base de datos E2E (scripts/seed_e2e.py).
PROFILES: Dict[str, dict] = {
    "oauth-user-1": {
        "sub": "oauth-user-1",
        "email": "ana@example.com",
        "username": "ana",
        "roles": ["ROLE_USER"],
    },
    "oauth-user-2": {
        "sub": "oauth-user-2",
        "email": "otro@example.com",
        "username": "otro",
        "roles": ["ROLE_USER"],
    },
    "oauth-admin": {
        "sub": "oauth-admin",
        "email": "admin@example.com",
        "username": "admin",
        "roles": ["ROLE_ADMIN"],
    },
}
DEFAULT_SUB = "oauth-user-1"


def _check_basic_auth(credentials: HTTPBasicCredentials) -> None:
    if credentials.username != EXPECTED_CLIENT_ID or credentials.password != EXPECTED_CLIENT_SECRET:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="credenciales invalidas",
            headers={"WWW-Authenticate": "Basic"},
        )


def _pkce_verify(code_verifier: str, code_challenge: str) -> bool:
    digest = hashlib.sha256(code_verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return challenge == code_challenge


def _sub_from_token(access_token: str) -> str:
    """Extrae el sub del access token opaco: oauth-access-token-e2e-<sub>."""
    prefix = "oauth-access-token-e2e-"
    if access_token.startswith(prefix):
        return access_token[len(prefix):] or DEFAULT_SUB
    return DEFAULT_SUB


@app.get("/oauth2/authorize")
async def authorize(
    response_type: str = Query(...),
    client_id: str = Query(...),
    redirect_uri: str = Query(...),
    scope: str = Query(""),
    code_challenge: str = Query(...),
    code_challenge_method: str = Query("S256"),
    state: str = Query(""),
    sub: str = Query(DEFAULT_SUB),
):
    if client_id != EXPECTED_CLIENT_ID:
        raise HTTPException(status_code=400, detail="client_id invalido")
    if redirect_uri != EXPECTED_REDIRECT_URI:
        raise HTTPException(status_code=400, detail="redirect_uri invalido")
    if response_type != "code":
        raise HTTPException(status_code=400, detail="solo authorization_code")
    if sub not in PROFILES:
        raise HTTPException(status_code=400, detail="sub invalido")

    code = secrets.token_urlsafe(32)
    _codes[code] = {
        "code_challenge": code_challenge,
        "redirect_uri": redirect_uri,
        "state": state,
        "sub": sub,
    }

    params = f"?code={code}&state={state}"
    return RedirectResponse(url=f"{redirect_uri}{params}")


@app.post("/oauth2/token")
async def token(
    grant_type: str = Form(...),
    code: str = Form(...),
    code_verifier: str = Form(...),
    redirect_uri: str = Form(...),
    client_id: str = Form(...),
    credentials: HTTPBasicCredentials = Depends(security),
):
    _check_basic_auth(credentials)

    if grant_type != "authorization_code":
        raise HTTPException(status_code=400, detail="solo authorization_code")
    if client_id != EXPECTED_CLIENT_ID:
        raise HTTPException(status_code=401, detail="client_id invalido")
    if not code or code not in _codes:
        raise HTTPException(status_code=400, detail="code invalido o expirado")

    entry = _codes[code]
    if not _pkce_verify(code_verifier, entry["code_challenge"]):
        raise HTTPException(status_code=400, detail="code_verifier invalido")
    if redirect_uri != entry["redirect_uri"]:
        raise HTTPException(status_code=400, detail="redirect_uri invalido")

    # Consumir el code (un solo uso)
    del _codes[code]

    sub = entry.get("sub", DEFAULT_SUB)
    return {
        "access_token": f"oauth-access-token-e2e-{sub}",
        "token_type": "bearer",
        "expires_in": 3600,
    }


@app.get("/oauth2/userinfo")
async def userinfo(authorization: Optional[str] = Header(None)):
    # En E2E no se valida el token opaco del mock; se devuelve el perfil que
    # corresponda al sub codificado en el access token.
    sub = DEFAULT_SUB
    if authorization and authorization.startswith("Bearer "):
        sub = _sub_from_token(authorization[len("Bearer "):])
    profile = PROFILES.get(sub, PROFILES[DEFAULT_SUB])
    return profile


@app.post("/oauth2/revoke")
async def revoke(
    token: str = Form(...),
    client_id: str = Form(...),
    client_secret: str = Form(...),
):
    if client_id != EXPECTED_CLIENT_ID or client_secret != EXPECTED_CLIENT_SECRET:
        raise HTTPException(status_code=401, detail="credenciales invalidas")
    return {"success": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="OAuth2 mock para E2E")
    parser.add_argument("--port", type=int, default=9999, help="Puerto de escucha")
    args = parser.parse_args()
    uvicorn.run(app, host="0.0.0.0", port=args.port)
