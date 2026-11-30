"""Rutas de API v1 - Usuarios y autenticación OAuth2"""

import logging
from datetime import timedelta
from secrets import token_urlsafe
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import JSONResponse, RedirectResponse

from src.bootstrap.deps import (
    get_uow,
    jwt_service,
    oauth2_client,
)
from src.shared.adapters.incoming.auth_deps import (
    get_current_user,
    require_admin,
    require_csrf,
)
from src.shared.config import (
    COOKIE_DOMAIN,
    COOKIE_NAME,
    COOKIE_SAMESITE,
    COOKIE_SECURE,
    CSRF_COOKIE_NAME,
    PROVIDER_COOKIE_NAME,
    PUBLIC_FRONTEND_URL,
    REFRESH_COOKIE_NAME,
    REFRESH_COOKIE_PATH,
    REFRESH_TOKEN_TTL_DAYS,
    SESSION_MAX_AGE_DAYS,
)
from src.user.adapters.incoming.schemas import (
    AuthURLResponse,
    ProfileOut,
    TokenResponse,
    UserCreate,
    UserOut,
    UserPage,
    UserUpdate,
)
from src.user.application.use_cases.close_session import CloseSessionUseCase
from src.user.application.use_cases.complete_oauth_login import (
    CompleteOAuthLoginUseCase,
)
from src.user.application.use_cases.create_user import (
    CreateUserPayload,
    CreateUserUseCase,
)
from src.user.application.use_cases.login_oauth2 import LoginOAuth2UseCase
from src.user.application.use_cases.refresh_session import RefreshSessionUseCase
from src.user.application.use_cases.update_user import (
    UpdateUserPayload,
    UpdateUserUseCase,
)
from src.user.domain.exceptions import InactiveUserError, OAuthLoginError
from src.user.domain.models import User
from src.user.domain.ports.out.unit_of_work import UserUnitOfWork

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/users", tags=["users"])


def _user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        username=user.username,
        role=user.role.value,
        is_active=user.is_active,
        oauth_provider=user.oauth_provider,
        oauth_id=user.oauth_id,
        avatar_url=user.avatar_url,
        created_at=user.created_at,
        last_login=user.last_login,
    )


def _set_cookie(response: Response, key: str, value: str, **kwargs) -> None:
    """Set cookie with domain if configured."""
    if COOKIE_DOMAIN:
        kwargs.setdefault("domain", COOKIE_DOMAIN)
    response.set_cookie(key=key, value=value, **kwargs)


def _session_cookie(
    response: Response,
    key: str,
    value: str,
    path: str = "/",
    httponly: bool = True,
    **kwargs,
) -> None:
    """Cookie con los atributos de seguridad de la sesión."""
    _set_cookie(
        response,
        key=key,
        value=value,
        httponly=httponly,
        secure=COOKIE_SECURE,
        samesite=COOKIE_SAMESITE,
        path=path,
        **kwargs,
    )


@router.get(
    "", response_model=UserPage, openapi_extra={"security": [{"BearerAuth": []}]}
)
def list_users(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    uow: UserUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
):
    items, total = uow.users.list_paginated(limit=limit, offset=offset)
    return UserPage(items=[_user_out(u) for u in items], total=total)


@router.get(
    "/{user_id}",
    response_model=UserOut,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def get_user(
    user_id: str, uow: UserUnitOfWork = Depends(get_uow), _admin=Depends(require_admin)
):
    user = uow.users.find_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return _user_out(user)


@router.get(
    "/email/{email}",
    response_model=UserOut,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def get_user_by_email(
    email: str, uow: UserUnitOfWork = Depends(get_uow), _admin=Depends(require_admin)
):
    user = uow.users.find_by_email(email)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return _user_out(user)


@router.post(
    "",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def create_user(
    payload: UserCreate,
    uow: UserUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    user = CreateUserUseCase(uow.users).execute(
        CreateUserPayload(**payload.model_dump())
    )
    return _user_out(user)


@router.put(
    "/{user_id}",
    response_model=UserOut,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def update_user(
    user_id: str,
    payload: UserUpdate,
    uow: UserUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    user = UpdateUserUseCase(uow.users, uow.users).execute(
        user_id, UpdateUserPayload(**payload.model_dump(exclude_unset=True))
    )
    return _user_out(user)


# ---------- Auth ----------


@router.post("/auth/login-url", response_model=AuthURLResponse, tags=["auth"])
def login_url(response: Response):
    result = LoginOAuth2UseCase(oauth2_client()).execute()
    if not result:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail="OAuth2 server unavailable"
        )

    # Guardar code_verifier en cookie httpOnly segura (clave por state).
    # Expira en 10 min (tiempo suficiente para completar flujo OAuth2).
    _session_cookie(
        response,
        f"cv_{result['state']}",
        result["code_verifier"],
        path="/api/v1/users/auth",
        max_age=600,
    )

    return AuthURLResponse(
        authorization_url=result["authorization_url"],
        state=result["state"],
    )


def _set_login_cookies(response: Response, tokens) -> None:
    _session_cookie(response, COOKIE_NAME, tokens.access_token)
    # La cookie CSRF es legible por JS para el double-submit.
    _session_cookie(response, CSRF_COOKIE_NAME, token_urlsafe(32), httponly=False)
    _session_cookie(
        response, REFRESH_COOKIE_NAME, tokens.refresh_token, path=REFRESH_COOKIE_PATH
    )
    _session_cookie(
        response,
        PROVIDER_COOKIE_NAME,
        tokens.provider_token or "",
        path=REFRESH_COOKIE_PATH,
    )


def _redirect_to_frontend(response: Response) -> Response:
    """Página que redirige al frontend conservando las cookies de `response`."""
    html_content = (
        f'<html><script>window.location.href="{PUBLIC_FRONTEND_URL}/"</script></html>'
    )
    new_response = Response(
        content=html_content,
        media_type="text/html",
        status_code=200,
    )
    for key, value in response.headers.items():
        if key.lower() == "set-cookie":
            new_response.headers.append(key, value)
    return new_response


def _back_to_login(error: str) -> RedirectResponse:
    """El callback es una navegación del navegador: sus fallos no devuelven JSON."""
    return RedirectResponse(
        f"{PUBLIC_FRONTEND_URL}/login?{urlencode({'error': error})}",
        status_code=status.HTTP_303_SEE_OTHER,
    )


@router.get("/auth/callback", tags=["auth"])
def oauth2_callback(
    request: Request,
    response: Response,
    code: str | None = Query(None),
    state: str = Query(""),
    error: str | None = Query(None),
    uow: UserUnitOfWork = Depends(get_uow),
):
    """Callback BFF: recibe code del servidor OAuth2, canjea por token,
    fija cookies de sesión y redirige al frontend."""
    if error:
        return _back_to_login(error)

    # Recuperar code_verifier de la cookie httpOnly
    cv_cookie_name = f"cv_{state}"
    code_verifier = request.cookies.get(cv_cookie_name)
    if not code or not code_verifier:
        logger.warning("Retorno OAuth2 sin código o con el PKCE caducado")
        return _back_to_login("login_failed")

    try:
        tokens = CompleteOAuthLoginUseCase(
            oauth2_client(),
            uow.users,
            uow.users,
            uow.refresh_tokens,
            jwt_service(),
            REFRESH_TOKEN_TTL_DAYS,
        ).execute(code, code_verifier)
    except InactiveUserError:
        logger.warning("Inicio de sesión de una cuenta inactiva", exc_info=True)
        return _back_to_login("inactive")
    except OAuthLoginError:
        logger.warning("Inicio de sesión OAuth2 fallido", exc_info=True)
        return _back_to_login("login_failed")

    _set_login_cookies(response, tokens)
    # Borrar cookie PKCE
    _session_cookie(response, cv_cookie_name, "", path="/api/v1/users/auth", expires=0)

    return _redirect_to_frontend(response)


@router.get("/auth/me", response_model=ProfileOut, tags=["auth"])
def auth_me(current_user: User = Depends(get_current_user)):
    """Devuelve el perfil del usuario autenticado (cookie o Bearer)."""
    return ProfileOut.model_validate(current_user)


@router.post("/auth/refresh", response_model=TokenResponse, tags=["auth"])
def refresh_token(
    request: Request,
    response: Response,
    uow: UserUnitOfWork = Depends(get_uow),
):
    """Renueva la sesión usando el refresh token opaco (cookie httpOnly).

    - Lee la cookie `cine_refresh_token`.
    - Rota: revoca el usado, emite uno nuevo en la misma familia.
    - Emite un nuevo JWT interno de access (15 min) con iss/aud.
    - Fija nuevas cookies `cine_access_token` y `cine_refresh_token`.
    - Reutilización de refresh revocado -> 401; pasados 10 s, además revoca
      toda la familia.
    - Refresh caducado/revocado/ausente -> 401.
    """
    refresh_plain = request.cookies.get(REFRESH_COOKIE_NAME)
    if not refresh_plain:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No hay refresh token de sesion",
        )

    tokens = RefreshSessionUseCase(
        uow.users,
        uow.refresh_tokens,
        jwt_service(),
        REFRESH_TOKEN_TTL_DAYS,
        timedelta(days=SESSION_MAX_AGE_DAYS),
    ).execute(refresh_plain)
    if tokens is None:
        # Se responde sin lanzar: una excepcion haria rollback en get_uow y se
        # perderia la revocacion de la familia por reutilizacion.
        return JSONResponse(
            status_code=status.HTTP_401_UNAUTHORIZED,
            content={"detail": "Refresh token invalido, expirado o revocado"},
        )

    # Fijar nuevas cookies de access y refresh (rotacion).
    _session_cookie(response, COOKIE_NAME, tokens.access_token)
    _session_cookie(
        response, REFRESH_COOKIE_NAME, tokens.refresh_token, path=REFRESH_COOKIE_PATH
    )

    return TokenResponse(access_token=tokens.access_token)


@router.post("/auth/logout", status_code=status.HTTP_204_NO_CONTENT, tags=["auth"])
def logout(
    request: Request,
    response: Response,
    uow: UserUnitOfWork = Depends(get_uow),
    _csrf=Depends(require_csrf),
):
    """Cierra la sesion del navegador.

    - Borra cookies `cine_access_token`, `cine_csrf_token` y
      `cine_refresh_token` (expiracion pasada, mismos atributos).
    - Revoca el refresh token de la sesion en PostgreSQL.
    - Revoca el token del proveedor OAuth2 (si falla, se registra).
    - Exige CSRF si hay cookie de sesion valida (Fase 6).
    - Devuelve 204.
    """
    CloseSessionUseCase(uow.refresh_tokens, oauth2_client()).execute(
        request.cookies.get(REFRESH_COOKIE_NAME),
        request.cookies.get(PROVIDER_COOKIE_NAME),
    )

    # Borrar cookies con expiracion pasada y mismos atributos.
    _session_cookie(response, COOKIE_NAME, "", expires=0)
    _session_cookie(response, CSRF_COOKIE_NAME, "", httponly=False, expires=0)
    _session_cookie(
        response, REFRESH_COOKIE_NAME, "", path=REFRESH_COOKIE_PATH, expires=0
    )
    _session_cookie(
        response, PROVIDER_COOKIE_NAME, "", path=REFRESH_COOKIE_PATH, expires=0
    )
