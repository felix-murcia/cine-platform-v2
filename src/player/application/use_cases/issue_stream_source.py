"""Emisión del acceso firmado a un medio del catálogo (ADR-018)."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from src.player.domain.models import MediaType
from src.player.domain.ports.out.services.stream_token_service import (
    IStreamTokenService,
)
from src.player.domain.ports.out.unit_of_work import CardUnitOfWork

TOKEN_LIFETIME = timedelta(minutes=10)


@dataclass(frozen=True)
class StreamSource:
    title: str
    poster: str | None
    token: str
    expires_at: datetime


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
        title, poster = description
        token = self._tokens.sign(
            user_id=user_id, media_id=media_id, media_type=media_type
        )
        return StreamSource(
            title=title or "",
            poster=poster,
            token=token,
            expires_at=datetime.now(UTC) + TOKEN_LIFETIME,
        )

    def _describe(
        self, media_type: str, media_id: str
    ) -> tuple[str, str | None] | None:
        if media_type == MediaType.MOVIE.value:
            movie = self._uow.movies.get_by_id(media_id)
            return None if movie is None else (movie.title, movie.poster)
        episode = self._uow.series.get_episode_by_id(media_id)
        if episode is None:
            return None
        serie = self._uow.series.get_by_id(episode.serie_id)
        if serie is None:
            return episode.title, None
        return f"{serie.name} · {episode.title}", serie.poster
