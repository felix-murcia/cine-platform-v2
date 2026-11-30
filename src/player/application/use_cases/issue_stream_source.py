"""Emisión del acceso firmado a un medio del catálogo (ADR-018)."""

from dataclasses import dataclass
from datetime import UTC, datetime

from src.player.domain.models import MediaType, Progress
from src.player.domain.ports.out.services.stream_token_service import (
    STREAM_TOKEN_LIFETIME,
    IStreamTokenService,
)
from src.player.domain.ports.out.unit_of_work import CardUnitOfWork


@dataclass(frozen=True)
class StreamSource:
    title: str
    # "movies/{id}" o "series/{id}" si hay póster que servir.
    poster_owner: str | None
    token: str
    expires_at: datetime
    # Solo películas a medias.
    resume: Progress | None = None


class IssueStreamSourceUseCase:
    def __init__(self, uow: CardUnitOfWork, tokens: IStreamTokenService):
        self._uow = uow
        self._tokens = tokens

    def execute(
        self, user_id: str, media_type: str, media_id: str
    ) -> StreamSource | None:
        """None si el medio no existe: no se firman accesos a la nada."""
        description = self._describe(media_type, media_id)
        if description is None:
            return None
        title, poster_owner = description
        token = self._tokens.sign(
            user_id=user_id, media_id=media_id, media_type=media_type
        )
        return StreamSource(
            title=title or "",
            poster_owner=poster_owner,
            token=token,
            expires_at=datetime.now(UTC) + STREAM_TOKEN_LIFETIME,
            resume=self._resume(user_id, media_type, media_id),
        )

    def _resume(self, user_id: str, media_type: str, media_id: str) -> Progress | None:
        if media_type != MediaType.MOVIE.value:
            return None
        progress = self._uow.progress.get_by_user_and_media(
            user_id, MediaType.MOVIE, media_id
        )
        return progress if progress and progress.is_resumable() else None

    def _describe(
        self, media_type: str, media_id: str
    ) -> tuple[str, str | None] | None:
        if media_type == MediaType.MOVIE.value:
            movie = self._uow.movies.get_by_id(media_id)
            if movie is None:
                return None
            return movie.title, f"movies/{media_id}" if movie.has_poster else None
        episode = self._uow.series.get_episode_by_id(media_id)
        if episode is None:
            return None
        serie = self._uow.series.get_by_id(str(episode.serie_id))
        if serie is None:
            return episode.title, None
        owner = f"series/{episode.serie_id}" if serie.has_poster else None
        return f"{serie.name} · {episode.title}", owner
