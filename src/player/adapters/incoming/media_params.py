"""Validación HTTP de los identificadores de un medio."""

from uuid import UUID

from fastapi import HTTPException, status

from src.player.domain.models import MediaType


def require_media(media_type: str, media_id: str) -> None:
    """400 si el tipo es desconocido o el id no es un UUID (path traversal)."""
    try:
        MediaType(media_type)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"media_type no valido: {media_type}",
        ) from None
    try:
        UUID(media_id)
    except (ValueError, AttributeError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"media_id no valido: {media_id}",
        ) from None
