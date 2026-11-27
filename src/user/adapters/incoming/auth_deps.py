"""Dependencias de autenticacion para la API v1 (Fase 1 de Sprint A).

get_current_user es la unica fuente de verdad para identificar al usuario
autenticado en una peticion. Ninguna ruta parsea el JWT a mano.

Prioridad de credenciales:
1. Cookie httpOnly cine_access_token (navegador).
2. Cabecera Authorization: Bearer (Swagger, tests, clientes moviles futuros).

La cookie invalida siempre produce 401; nunca se cae al Bearer, para evitar
dos identidades en la misma peticion.

CSRF (Fase 6 de Sprint A):
- require_csrf exige double-submit cookie solo si hay cookie de sesion
  cine_access_token valida (prioridad de get_current_user).
- Peticiones sin cookie (Bearer puro, rutas publicas, callback inicial)
  quedan exentas de CSRF.
- Cookie + Bearer juntos: NO se salta CSRF; la cookie obliga a CSRF.
"""

import hmac

from fastapi import Depends, Header, HTTPException, Request, status

from src.bootstrap.container import auth_service
from src.bootstrap.deps import get_uow
from src.shared.config import COOKIE_NAME, CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from src.user.domain.models import User
from src.user.domain.ports.out.services import IAuthService

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})


def _extraer_token(request: Request, authorization: str | None) -> str | None:
    """Devuelve el token segun la prioridad cookie > Bearer, o None."""
    token_cookie = request.cookies.get(COOKIE_NAME)
    if token_cookie:
        return token_cookie
    if authorization and authorization.startswith("Bearer "):
        return authorization[len("Bearer ") :]
    return None


def get_current_user(
    request: Request,
    authorization: str | None = Header(None),
    auth_service: IAuthService = Depends(auth_service),
    uow=Depends(get_uow, use_cache=True),
) -> User:
    """Resuelve el usuario autenticado de la peticion actual.

    Retorna la entidad de dominio User (id, email, roles, is_active), nunca
    el payload crudo del JWT.

    La sesion se obtiene del Unit of Work (una sesion por request), de modo
    que el repositorio de usuarios comparte sesion con cualquier caso de uso
    que reciba el mismo UoW en la misma request.
    """
    token = _extraer_token(request, authorization)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = auth_service.verify_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token invalido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = str(payload.get("sub", ""))
    user = uow.users.find_by_id(user_id)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario no encontrado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario inactivo",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return user


def get_current_user_optional(
    request: Request,
    authorization: str | None = Header(None),
    auth_service: IAuthService = Depends(auth_service),
    uow=Depends(get_uow, use_cache=True),
) -> User | None:
    """Resuelve el usuario autenticado si hay token válido; si no, devuelve None.

    No lanza 401: permite endpoints públicos que enriquecen la respuesta
    con datos del usuario si está autenticado.
    """
    token = _extraer_token(request, authorization)
    if token is None:
        return None

    payload = auth_service.verify_token(token)
    if payload is None:
        return None

    user_id = str(payload.get("sub", ""))
    user = uow.users.find_by_id(user_id)
    if user is None or not user.is_active:
        return None

    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    """Exige usuario autenticado con rol ROLE_ADMIN.

    - Sin sesion: 401 (delegado a get_current_user).
    - Sesion pero sin ROLE_ADMIN: 403.
    - Con ROLE_ADMIN: pasa y devuelve el usuario.

    Nunca devuelve 401 si el usuario esta autenticado; el rol insuficiente es
    403, no 401.
    """
    if current_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="No autenticado",
            headers={"WWW-Authenticate": "Bearer"},
        )
    es_admin = current_user.is_admin() or "ROLE_ADMIN" in current_user.roles
    if not es_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se requiere rol de administrador",
        )
    return current_user


def require_csrf(request: Request) -> None:
    """Exige CSRF double-submit en peticiones mutantes con cookie de sesion.

    Regla (Fase 6): CSRF se exige si y solo si la peticion viene autenticada
    por cookie cine_access_token valida.
    - Sin cookie de sesion: no hay CSRF que evaluar (Bearer puro, rutas
      publicas, callback inicial). Pasa.
    - Cookie de sesion presente: get_current_user ya la valido (o lanzo 401).
      Exige cabecera X-CSRF-Token que coincida con la cookie cine_csrf_token
      en tiempo constante (hmac.compare_digest).
    - Cookie valida + Bearer valido juntos: NO se salta CSRF. La cookie obliga.

    Siempre lanza 403 (mismo mensaje) si falta o no coincide el token CSRF,
    sin filtrar si falto la cabecera o el valor no coincide.
    """
    if request.method in _SAFE_METHODS:
        return

    session_cookie = request.cookies.get(COOKIE_NAME)
    if not session_cookie:
        return  # No hay sesion de cookie; no hay CSRF que evaluar

    csrf_cookie = request.cookies.get(CSRF_COOKIE_NAME)
    csrf_header = request.headers.get(CSRF_HEADER_NAME)

    if not csrf_cookie or not csrf_header:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token CSRF requerido",
        )

    if not hmac.compare_digest(csrf_cookie, csrf_header):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token CSRF invalido",
        )
