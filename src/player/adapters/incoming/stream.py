"""Rutas de API v1 - Consumo de stream con URL firmada (ADR-018).

Endpoint de consumo: GET /api/v1/stream/{media_type}/{media_id}?token=<jwt>
- No valida cookie: el token firmado es la unica autorizacion.
- Orden de validaciones (evita filtraciones):
  1. media_type valido (movie/episode) -> 400
  2. media_id UUID valido -> 400 (path traversal)
  3. Token presente -> 401
  4. Token valido (firma, exp, iss, aud) -> 401
  5. media_id/media_type del token coinciden con el path -> 403
  6. Entidad existe en catalogo -> 404
  7. Fichero existe en almacenamiento -> 404
  8. Servir con Range (reutiliza MediaStreamService)
"""

from fastapi import APIRouter, Depends, Header, HTTPException, Query, status
from fastapi.responses import FileResponse, Response, StreamingResponse

from src.bootstrap.container import (
    stream_token_service,
    subtitle_service,
    subtitle_synchronizer,
)
from src.bootstrap.deps import get_uow, media_storage
from src.player.adapters.incoming.media_params import require_media
from src.player.application.services.media_stream_service import MediaStreamService
from src.player.application.use_cases.auto_sync_subtitles import (
    AutoSyncSubtitlesUseCase,
)
from src.player.application.use_cases.get_subtitles import GetSubtitlesUseCase
from src.player.domain.models import MediaType
from src.player.domain.ports.out.services import IMediaStorage
from src.player.domain.ports.out.unit_of_work import MediaUnitOfWork
from src.shared.adapters.incoming.auth_deps import get_current_user, require_csrf
from src.shared.adapters.local_file_system import LocalFileSystem
from src.shared.config import SUBTITLE_CACHE_DIR
from src.shared.exceptions import StreamTokenError

router = APIRouter(tags=["stream"])

_token_service = stream_token_service()
_stream_service = MediaStreamService(files=LocalFileSystem())


def _to_http_stream_response(prepared):
    """Convierte un PreparedStream de aplicación a respuesta HTTP Starlette."""
    if prepared.body is not None:
        return Response(
            content=prepared.body,
            status_code=prepared.status_code,
            headers=prepared.headers,
        )
    return StreamingResponse(
        _stream_service.iter_file_chunks(
            prepared.file_path, prepared.start, prepared.end
        ),
        status_code=prepared.status_code,
        headers=prepared.headers,
    )


LANG_PATTERN = r"^[A-Za-z]{2,3}(-[A-Za-z]{2})?$"


def _authorize(media_type: str, media_id: str, token: str | None) -> None:
    """El token firmado es la única autorización del consumo (pasos 1 a 5)."""
    require_media(media_type, media_id)
    unauthorized = {"WWW-Authenticate": "Bearer"}
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de stream requerido",
            headers=unauthorized,
        )
    try:
        claims = _token_service.verify(token)
    except StreamTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de stream invalido o caducado",
            headers=unauthorized,
        ) from None
    if claims.media_id != media_id or claims.media_type != media_type:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El token no autoriza este recurso",
        )


def _require_media_file(
    uow: MediaUnitOfWork, storage: IMediaStorage, media_type: str, media_id: str
):
    """404 si el medio no está en el catálogo o su fichero no está en disco."""
    if media_type == MediaType.MOVIE.value:
        entity = uow.movies.get_by_id(media_id)
    else:
        entity = uow.series.get_episode_by_id(media_id)
    if entity is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contenido no encontrado en catálogo",
        )
    media_file = storage.resolve(entity.path)
    if media_file is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Contenido no encontrado en almacenamiento",
        )
    return media_file


@router.get("/stream/{media_type}/{media_id}", tags=["stream"])
def stream_media(
    media_type: str,
    media_id: str,
    token: str = Query(default=None),
    range_header: str | None = Header(default=None, alias="Range"),
    uow: MediaUnitOfWork = Depends(get_uow, use_cache=True),
    storage: IMediaStorage = Depends(media_storage),
):
    """Sirve el fichero de video con Range, autorizado por token firmado."""
    _authorize(media_type, media_id, token)
    media_file = _require_media_file(uow, storage, media_type, media_id)

    prepared = _stream_service.prepare_stream(
        media_file=media_file,
        range_header=range_header,
    )
    return _to_http_stream_response(prepared)


@router.get("/stream/{media_type}/{media_id}/subtitles", tags=["stream"])
def stream_subtitles(
    media_type: str,
    media_id: str,
    token: str = Query(default=None),
    lang: str = Query(default="es", pattern=LANG_PATTERN),
    uow: MediaUnitOfWork = Depends(get_uow, use_cache=True),
    storage: IMediaStorage = Depends(media_storage),
):
    """Sirve el fichero de subtítulos (.vtt) del medio, autorizado por token.

    Usa el servicio encadenado (FFmpeg embebido → OpenSubtitles) para obtener
    subtítulos reales. Si no hay subtítulos disponibles, responde 404 (nunca
    inventa un VTT vacío).
    """
    _authorize(media_type, media_id, token)
    _require_media_file(uow, storage, media_type, media_id)

    use_case = GetSubtitlesUseCase(
        uow=uow,
        storage=storage,
        subtitle_service=subtitle_service(),
        cache_dir=SUBTITLE_CACHE_DIR,
    )
    vtt_path = use_case.execute(media_type, media_id, lang)

    if not vtt_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Sin subtítulos de texto disponibles para este contenido",
        )

    return FileResponse(vtt_path, media_type="text/vtt")


@router.post(
    "/stream/{media_type}/{media_id}/subtitles/auto-sync",
    tags=["stream"],
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(get_current_user), Depends(require_csrf)],
)
def auto_sync_subtitles(
    media_type: str,
    media_id: str,
    token: str = Query(default=None),
    lang: str = Query(default="es", pattern=LANG_PATTERN),
    uow: MediaUnitOfWork = Depends(get_uow, use_cache=True),
    storage: IMediaStorage = Depends(media_storage),
):
    """Descarga y sincroniza automáticamente los subtítulos de un medio.

    Fuerza la descarga/extracción del subtítulo (.vtt) y aplica un ajuste de
    timestamps (auto-sync) para que coincida con el audio del contenido.
    Guarda el resultado en caché para servirlo posteriormente vía
    GET /stream/{media_type}/{media_id}/subtitles.

    Requiere sesión, CSRF y token de stream válido.
    """
    _authorize(media_type, media_id, token)
    _require_media_file(uow, storage, media_type, media_id)

    use_case = AutoSyncSubtitlesUseCase(
        uow=uow,
        storage=storage,
        subtitle_service=subtitle_service(),
        sync_service=subtitle_synchronizer(),
        cache_dir=SUBTITLE_CACHE_DIR,
        files=LocalFileSystem(),
    )
    synced_path = use_case.execute(media_type, media_id, lang)

    if not synced_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No se pudo descargar o sincronizar subtítulos para este contenido",
        )

    return {
        "success": True,
        "media_type": media_type,
        "media_id": media_id,
        "language": lang,
    }
