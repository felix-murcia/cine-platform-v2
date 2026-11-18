"""Modelos del dominio del usuario"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional
from uuid import UUID


class UserRole(str, Enum):
    """Roles de usuario en el sistema"""
    ADMIN = "admin"
    USER = "user"
    GUEST = "guest"


def determine_user_role(roles: List[str]) -> str:
    """Determina el rol basado en JWT"""
    if 'ROLE_ADMIN' in roles:
        return 'admin'
    return 'user'


def extract_roles_from_userinfo(user_info: Dict) -> List[str]:
    """Extrae roles del userinfo de OAuth2/OIDC.

    Soporta múltiples formatos:
    - Keycloak/Spring: {"realm_access": {"roles": ["ROLE_ADMIN", "ROLE_USER"]}}
    - Standard OIDC: {"roles": ["ROLE_ADMIN", "ROLE_USER"]}
    - Spring Security authorities: {"authorities": ["ROLE_ADMIN", "ROLE_USER"]}
    - Legacy: {"roles": ["admin", "user"]} (sin prefijo ROLE_)
    - Scope-based: {"scope": "ROLE_ADMIN ROLE_USER"}
    """
    # 1. Keycloak/Spring: realm_access.roles
    realm_access = user_info.get("realm_access")
    if isinstance(realm_access, dict):
        roles = realm_access.get("roles")
        if isinstance(roles, list):
            return [str(r) for r in roles]

    # 2. Spring Security: authorities claim
    authorities = user_info.get("authorities")
    if isinstance(authorities, list):
        return [str(r) for r in authorities]

    # 3. Standard OIDC: roles claim
    roles = user_info.get("roles")
    if isinstance(roles, list):
        return [str(r) for r in roles]

    # 4. Scope-based: espacio-separado
    scope = user_info.get("scope")
    if isinstance(scope, str) and scope:
        return [r for r in scope.split() if r]

    # 5. Fallback
    return ["ROLE_USER"]


class UserPreferences:
    """Preferencias del usuario"""
    def __init__(
        self,
        default_quality: str = "balanced",
        autoplay: bool = True,
        default_playback_speed: float = 1.0,
        subtitles: bool = True,
        subtitle_language: str = "es",
        language: str = "es",
        preferred_genres: List[str] = None,
        hide_watched: bool = False,
        notification_email: bool = True
    ):
        self.default_quality = default_quality
        self.autoplay = autoplay
        self.default_playback_speed = default_playback_speed
        self.subtitles = subtitles
        self.subtitle_language = subtitle_language
        self.language = language
        self.preferred_genres = preferred_genres if preferred_genres is not None else []
        self.hide_watched = hide_watched
        self.notification_email = notification_email


@dataclass
class User:
    """Entidad que representa un usuario del sistema"""
    id: Optional[UUID] = None
    email: str = ""
    username: str = ""
    role: UserRole = UserRole.USER
    roles: List[str] = field(default_factory=list)
    is_active: bool = True
    preferences: UserPreferences = field(default_factory=UserPreferences)
    oauth_provider: Optional[str] = None
    oauth_id: Optional[str] = None
    avatar_url: Optional[str] = None
    created_at: Optional[datetime] = None
    last_login: Optional[datetime] = None

    def is_admin(self) -> bool:
        return self.role == UserRole.ADMIN

    def display_name(self) -> str:
        return self.username or self.email.split('@')[0]

    # ---- Métodos de actualización (M-002: sin setattr fuera del dominio) ----

    def update_email(self, value: str) -> None:
        self.email = (value or "").strip()

    def update_username(self, value: str) -> None:
        self.username = (value or "").strip()

    def update_role(self, value) -> None:
        self.role = UserRole(value)

    def update_is_active(self, value: bool) -> None:
        self.is_active = bool(value)

    def update_oauth_provider(self, value) -> None:
        self.oauth_provider = value

    def update_oauth_id(self, value) -> None:
        self.oauth_id = value

    def update_avatar_url(self, value) -> None:
        self.avatar_url = value