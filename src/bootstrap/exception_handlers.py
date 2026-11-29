"""HTTP exception handlers for domain exceptions.

Maps domain-level exceptions to consistent HTTP responses at the API boundary.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.download.domain.exceptions import DownloadClientError
from src.player.domain.exceptions import CastFailedError, DeviceNotDiscoveredError
from src.proposals.domain.exceptions import ProposalNotDeletableError
from src.search.domain.errors import IndexerUnavailableError
from src.shared.exceptions import (
    ContentNotPlayableException,
    DomainException,
    NotFoundException,
    StreamTokenError,
    UnauthorizedException,
    ValidationException,
)
from src.user.domain.exceptions import InactiveUserError
from src.watchlist.domain.exceptions import (
    FavoriteAlreadyExistsException,
    WatchlistItemAlreadyExistsException,
)


def _payload(exc: Exception) -> dict[str, str]:
    return {"detail": str(exc), "type": exc.__class__.__name__}


async def _handle_not_found(_: Request, exc: NotFoundException) -> JSONResponse:
    return JSONResponse(status_code=404, content=_payload(exc))


async def _handle_validation(_: Request, exc: ValidationException) -> JSONResponse:
    return JSONResponse(status_code=422, content=_payload(exc))


async def _handle_unauthorized(_: Request, exc: UnauthorizedException) -> JSONResponse:
    return JSONResponse(status_code=401, content=_payload(exc))


async def _handle_inactive_user(_: Request, exc: InactiveUserError) -> JSONResponse:
    return JSONResponse(status_code=403, content=_payload(exc))


async def _handle_unknown_device(
    _: Request, exc: DeviceNotDiscoveredError
) -> JSONResponse:
    return JSONResponse(status_code=403, content=_payload(exc))


async def _handle_cast_failed(_: Request, exc: CastFailedError) -> JSONResponse:
    return JSONResponse(status_code=502, content=_payload(exc))


async def _handle_download_client(_: Request, exc: DownloadClientError) -> JSONResponse:
    detail = f"Transmission no disponible: {exc.message}"
    return JSONResponse(status_code=502, content={"detail": detail})


async def _handle_stream_token(_: Request, exc: StreamTokenError) -> JSONResponse:
    return JSONResponse(status_code=401, content=_payload(exc))


async def _handle_not_playable(
    _: Request, exc: ContentNotPlayableException
) -> JSONResponse:
    return JSONResponse(status_code=422, content=_payload(exc))


async def _handle_indexer_unavailable(
    _: Request, exc: IndexerUnavailableError
) -> JSONResponse:
    return JSONResponse(status_code=503, content=_payload(exc))


async def _handle_forbidden(_: Request, exc: DomainException) -> JSONResponse:
    return JSONResponse(status_code=403, content=_payload(exc))


async def _handle_conflict(_: Request, exc: DomainException) -> JSONResponse:
    return JSONResponse(status_code=409, content=_payload(exc))


async def _handle_domain(_: Request, exc: DomainException) -> JSONResponse:
    return JSONResponse(status_code=400, content=_payload(exc))


def register_domain_exception_handlers(app: FastAPI) -> None:
    """Register domain exception handlers on a FastAPI app."""
    app.exception_handler(NotFoundException)(_handle_not_found)
    app.exception_handler(ValidationException)(_handle_validation)
    app.exception_handler(UnauthorizedException)(_handle_unauthorized)
    app.exception_handler(InactiveUserError)(_handle_inactive_user)
    app.exception_handler(DeviceNotDiscoveredError)(_handle_unknown_device)
    app.exception_handler(CastFailedError)(_handle_cast_failed)
    app.exception_handler(DownloadClientError)(_handle_download_client)
    app.exception_handler(StreamTokenError)(_handle_stream_token)
    app.exception_handler(ContentNotPlayableException)(_handle_not_playable)
    app.exception_handler(IndexerUnavailableError)(_handle_indexer_unavailable)
    app.exception_handler(FavoriteAlreadyExistsException)(_handle_conflict)
    app.exception_handler(WatchlistItemAlreadyExistsException)(_handle_conflict)
    app.exception_handler(ProposalNotDeletableError)(_handle_forbidden)
    app.exception_handler(DomainException)(_handle_domain)
