"""Rutas de API v1 - Descargas de torrents (Transmission)"""

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as http_status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from src.bootstrap.container import category_folders
from src.bootstrap.deps import (
    download_trace_repository,
    downloaded_files_remover,
    get_session,
    torrent_client,
)
from src.download.application.use_cases.add_torrent import AddTorrentUseCase
from src.download.application.use_cases.check_availability import (
    CheckAvailabilityUseCase,
)
from src.download.application.use_cases.list_torrents import ListTorrentsUseCase
from src.download.application.use_cases.purge_download import (
    PurgeDownloadUseCase,
)
from src.download.application.use_cases.start_torrent import StartTorrentUseCase
from src.download.application.use_cases.stop_torrent import StopTorrentUseCase
from src.download.domain.exceptions import DownloadClientError
from src.download.domain.models import Torrent
from src.shared.adapters.incoming.auth_deps import require_admin, require_csrf
from src.shared.config import DOWNLOAD_CATEGORY_DEFAULT, MOVIES_FOLDER

router = APIRouter(
    prefix="/downloads",
    tags=["downloads"],
    dependencies=[Depends(require_admin), Depends(require_csrf)],
)


class CheckAvailabilityRequest(BaseModel):
    """Cuerpo de la peticion para POST /downloads/check-availability."""

    hashes: list[str] = Field(..., description="Lista de hashes de torrent a verificar")


class AddTorrentRequest(BaseModel):
    """Cuerpo de la peticion para POST /downloads/torrents."""

    source: str | None = Field(
        default=None, description="URL magnet, URL .torrent o path local"
    )
    category: str | None = Field(
        default=DOWNLOAD_CATEGORY_DEFAULT, description="Categoria de descarga"
    )
    torrent_content: str | None = Field(
        default=None,
        description="Contenido del .torrent en base64 (bencode), para subida de archivo",
    )


def _torrent_out(t: Torrent) -> dict:
    return t.to_dict()


_STATUS_FILTERS = {"active", "completed", "all"}


@router.get("/torrents", response_model=list[dict])
def list_torrents(
    ids: str | None = Query(None, description="IDs separados por coma"),
    status: str | None = Query(
        "all", description="Filtro: active, completed o all (default all)"
    ),
):
    """Lista los torrents de Transmission, opcionalmente filtrados por status."""
    if status is not None and status not in _STATUS_FILTERS:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="status debe ser active, completed o all",
        )
    id_list: list[int] = []
    if ids:
        try:
            id_list = [int(i.strip()) for i in ids.split(",") if i.strip()]
        except ValueError as exc:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="ids debe ser una lista de enteros separados por coma",
            ) from exc
    use_case = ListTorrentsUseCase(torrent_client())
    torrents = use_case.execute(ids=id_list or None, status=status or "all")
    return [_torrent_out(t) for t in torrents]


@router.post("/torrents", response_model=dict, status_code=http_status.HTTP_201_CREATED)
def add_torrent(request: AddTorrentRequest):
    """Añade un torrent o magnet a Transmission.

    Valida el cuerpo JSON { source, category }. El source no vacío y con
    esquema magnet: o http(s):// es requisito previo; nunca llega a
    Transmission si falla la validacion (422).
    """
    source = request.source.strip() if request.source else ""
    metainfo_b64 = request.torrent_content.strip() if request.torrent_content else None
    if metainfo_b64:
        # Subida de .torrent por contenido: torrent_content es base64 (metainfo).
        source = metainfo_b64
    if not source:
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="source no puede estar vacio y debe ser magnet: o http(s)://",
        )
    if not metainfo_b64 and not (source.startswith(("magnet:", "http"))):
        raise HTTPException(
            status_code=http_status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="source no puede estar vacio y debe ser magnet: o http(s)://",
        )
    use_case = AddTorrentUseCase(torrent_client())
    try:
        result = use_case.execute(
            source=source,
            category=request.category,
            download_dir=None,
            paused=False,
        )
        # Estado optimista inmediato (patrón legacy): el frontend puede mostrar
        # la descarga al instante sin esperar un GET posterior.
        return {
            "id": result.get("id"),
            "name": result.get("name"),
            "hash": result.get("hash"),
            "category": request.category,
            "download_dir": result.get("download_dir"),
            "status": "downloading",
        }
    except ValueError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    except DownloadClientError as exc:
        # Error de infraestructura downstream (Transmission): no es un error
        # del cliente ni de validacion de negocio. Se devuelve 502 para que el
        # frontend lo clasifique como error de servidor/red y no como 500 crudo.
        raise HTTPException(
            status_code=http_status.HTTP_502_BAD_GATEWAY,
            detail=f"Transmission no disponible: {exc.message}",
        ) from exc


@router.delete("/torrents/{torrent_id}", response_model=dict)
def remove_torrent(
    torrent_id: int,
    delete_files: bool = Query(True, description="Eliminar archivos descargados"),
    session: Session = Depends(get_session),
):
    """Purga una descarga: torrent, archivos originales y rastros en BD.

    Nunca toca la copia optimizada de la biblioteca (MOVIES_FOLDER): a partir
    de ese momento es una película del catálogo.
    """
    use_case = PurgeDownloadUseCase(
        client=torrent_client(),
        traces=download_trace_repository(session),
        files_remover=downloaded_files_remover(),
    )
    try:
        return use_case.execute(torrent_id=torrent_id, delete_files=delete_files)
    except DownloadClientError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_502_BAD_GATEWAY,
            detail=f"Transmission no disponible: {exc.message}",
        ) from exc


@router.post("/torrents/{torrent_id}/stop", response_model=dict)
def stop_torrent(torrent_id: int):
    """Detiene un torrent de Transmission."""
    use_case = StopTorrentUseCase(torrent_client())
    ok = use_case.execute(torrent_id=torrent_id)
    return {"ok": ok}


@router.post("/torrents/{torrent_id}/start", response_model=dict)
def start_torrent(torrent_id: int):
    """Reanuda un torrent de Transmission."""
    use_case = StartTorrentUseCase(torrent_client())
    ok = use_case.execute(torrent_id=torrent_id)
    return {"ok": ok}


@router.post("/check-availability", response_model=dict)
def check_availability(request: CheckAvailabilityRequest):
    """Verifica cuales hashes estan disponibles (tienen seeders > 0)."""
    use_case = CheckAvailabilityUseCase(torrent_client())
    return use_case.execute(hashes=request.hashes)


@router.get("/categories", response_model=list[dict])
def list_categories():
    """Lista las carpetas de categoria en MOVIES_FOLDER."""
    names = category_folders(MOVIES_FOLDER).list_categories()
    return [{"name": name} for name in names]
