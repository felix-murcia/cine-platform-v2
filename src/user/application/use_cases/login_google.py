"""Caso de uso US-001b: Iniciar sesión con Google OAuth"""
from typing import Optional

from src.user.domain.models import User, UserRole
from src.user.domain.ports.out.repositories import IUserRepository
from src.user.domain.ports.out.services import IGoogleAuthProvider, IJWTService
from src.shared.exceptions import NotFoundException


class LoginGoogleUseCase:
    """Autentica un usuario mediante su ID token de Google.

    Verifica el token con Google, busca o crea el usuario en la base de datos
    (rol USER por defecto si es nuevo) y firma un JWT de sesión del backend.
    """

    def __init__(
        self,
        google_provider: IGoogleAuthProvider,
        user_repository: IUserRepository,
        jwt_service: IJWTService,
    ):
        self._google_provider = google_provider
        self._user_repository = user_repository
        self._jwt_service = jwt_service

    def execute(self, id_token: str) -> Optional[dict]:
        """Verifica el ID token de Google y retorna la sesión del usuario.

        Args:
            id_token: ID token emitido por Google.

        Returns:
            Diccionario con access_token y datos del usuario, o None si falla.
        """
        profile = self._google_provider.verify_id_token(id_token)
        if profile is None:
            return None

        email = (profile.get("email") or "").strip()
        google_id = profile.get("sub") or profile.get("id")
        name = profile.get("name") or email
        picture = profile.get("picture")

        if not email or not google_id:
            return None

        # Buscar usuario existente por email o por OAuth Google
        user = self._user_repository.find_by_email(email)
        if user is None:
            user = self._user_repository.find_by_oauth("google", str(google_id))

        if user is None:
            # Registrar nuevo usuario con rol USER por defecto
            user = User(
                email=email,
                username=name,
                role=UserRole.USER,
                is_active=True,
                oauth_provider="google",
                oauth_id=str(google_id),
                avatar_url=picture,
            )
            user = self._user_repository.save(user)

        # Actualizar datos de perfil si cambiaron
        changed = False
        if user.avatar_url != picture:
            user.avatar_url = picture
            changed = True
        if user.oauth_provider != "google":
            user.oauth_provider = "google"
            changed = True
        if user.oauth_id != str(google_id):
            user.oauth_id = str(google_id)
            changed = True
        if changed:
            user = self._user_repository.update(user)

        access_token = self._jwt_service.sign_token(
            {
                "sub": str(user.id),
                "email": user.email,
                "username": user.username,
                "role": user.role.value,
                "roles": [user.role.value],
                "provider": "google",
            }
        )

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "username": user.username,
                "role": user.role.value,
                "avatar_url": user.avatar_url,
            },
        }
