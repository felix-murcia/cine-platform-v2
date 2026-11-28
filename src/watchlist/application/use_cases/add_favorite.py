"""Caso de uso US-015: Añadir favorito"""

from src.shared.exceptions import ValidationException
from src.shared.kernel.ids import parse_id
from src.watchlist.domain.exceptions import FavoriteAlreadyExistsException
from src.watchlist.domain.models import Favorite, MediaType
from src.watchlist.domain.ports.out.repositories import IFavoriteRepository


class AddFavoriteUseCase:
    """Marca contenido como favorito, evitando duplicados."""

    def __init__(self, favorite_repository: IFavoriteRepository):
        self._favorite_repository = favorite_repository

    def execute(
        self, user_id: str, media_type: MediaType, media_id: str
    ) -> Favorite | None:
        """
        Añade contenido a favoritos.

        Si ya es favorito, no crea duplicados y devuelve None. La
        comprobacion previa cubre el caso normal; si otra peticion gana la
        carrera, el adaptador lanza ``FavoriteAlreadyExistsException`` y
        aqui se traduce tambien a None.

        Args:
            user_id: Usuario autenticado.
            media_type: Tipo de contenido.
            media_id: Identificador del contenido.

        Returns:
            Favorito creado, o None si ya existía.

        Raises:
            ValueError: si algún identificador está vacío.
        """
        user_id = (user_id or "").strip()
        media_id = (media_id or "").strip()
        if not user_id:
            raise ValidationException("user_id no puede estar vacío")
        if not media_id:
            raise ValidationException("media_id no puede estar vacío")
        user_uuid = parse_id(user_id, "user_id")
        media_uuid = parse_id(media_id, "media_id")
        user_id, media_id = str(user_uuid), str(media_uuid)

        if self._favorite_repository.is_favorite(user_id, media_type, media_id):
            return None

        favorite = Favorite(
            user_id=user_uuid,
            media_type=media_type,
            media_id=media_uuid,
        )
        try:
            return self._favorite_repository.save(favorite)
        except FavoriteAlreadyExistsException:
            # Carrera entre el is_favorite anterior y el INSERT: otra
            # peticion creo el favorito primero. Mismo resultado que si
            # is_favorite hubiera devuelto True.
            return None
