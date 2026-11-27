"""Rutas de API v1 - Administración del panel de control."""

import asyncio
import logging
import threading
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as http_status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.administration.application.use_cases.check_services import (
    CheckServicesUseCase,
)
from src.administration.application.use_cases.get_admin_stats import (
    GetAdminStatsUseCase,
)
from src.administration.application.use_cases.manage_proposals import (
    ProposalsUseCase,
)
from src.bootstrap.container import (
    optimization_history_repository,
    optimization_job_repository,
    proposal_repository,
    statistics_source,
    subtitle_service,
    subtitle_synchronizer,
    sync_clients,
)
from src.bootstrap.deps import get_session, get_uow, media_storage
from src.bootstrap.health import (
    acquisition_probes,
    library_disk_space,
    service_probes,
)
from src.catalog.application.use_cases.sync_catalog import SyncCatalogUseCase
from src.catalog.domain.services.media_filename_parser import MediaFilenameParser
from src.optimizer.application.use_cases.list_optimization_history import (
    ListOptimizationHistoryUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.player.application.use_cases.auto_sync_subtitles import (
    AutoSyncSubtitlesUseCase,
)
from src.player.domain.models import MediaType
from src.player.domain.ports.out.services import IMediaStorage
from src.shared.adapters.local_file_system import LocalFileSystem
from src.shared.adapters.schemas import PropuestaUpdate
from src.shared.config import SUBTITLE_CACHE_DIR
from src.shared.exceptions import NotFoundException
from src.shared.kernel.unit_of_work import UnitOfWork
from src.user.adapters.incoming.auth_deps import require_admin, require_csrf

logger = logging.getLogger(__name__)

router = APIRouter(tags=["admin"])


class AdminSubtitleAutoSyncRequest(BaseModel):
    """Cuerpo de la peticion para POST /admin/subtitles/auto-sync."""

    movie_id: str


@router.get("/admin/stats")
def admin_stats(session: Session = Depends(get_session), _admin=Depends(require_admin)):
    """Estadísticas reales del sistema — coincide con legacy /api/admin/stats"""
    return GetAdminStatsUseCase(
        statistics_source(session), library_disk_space
    ).execute()


@router.get("/admin/services")
def admin_services(
    session: Session = Depends(get_session), _admin=Depends(require_admin)
):
    """Estado de servicios externos"""
    services = CheckServicesUseCase(service_probes(session)).execute()
    return {"success": True, "services": {n: asdict(s) for n, s in services.items()}}


def _job_out(job: OptimizationJob) -> dict[str, Any]:
    return {
        "id": job.id,
        "name": job.id,
        "category": "movie",
        "status": job.status,
        "progress": 0.0,  # Not stored in model
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "original_size_bytes": None,  # Not stored in model
        "optimized_size_bytes": None,  # Not stored in model
        "compression_ratio": None,  # Not stored in model
        "duration_seconds": None,  # Not stored in model
    }


@router.get("/admin/jobs")
def admin_jobs(
    active: bool = Query(False),
    history: bool = Query(False),
    limit: int = Query(20, ge=1, le=100),
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
):
    """Jobs activos + historial de optimizaciones"""
    active_jobs: list[dict[str, Any]] = []
    history_jobs: list[dict[str, Any]] = []

    if active:
        jobs = optimization_job_repository(session).list_active(limit)
        active_jobs = [_job_out(job) for job in jobs]

    if history:
        # Historial persistente: tabla optimization_history (fuente de verdad post-cierre)
        repo = optimization_history_repository(session)
        entries = ListOptimizationHistoryUseCase(repo).execute(limit=limit)
        for entry in entries:
            history_jobs.append(
                {
                    "id": entry.id,
                    "name": entry.movie_name
                    or entry.torrent_name
                    or entry.output_filename
                    or "Optimización",
                    "category": entry.category or "movie",
                    "status": entry.status,
                    "progress": 0.0,
                    "created_at": entry.created_at.isoformat()
                    if entry.created_at
                    else None,
                    "original_size_bytes": entry.original_size_bytes,
                    "optimized_size_bytes": entry.file_size_bytes,
                    "compression_ratio": entry.compression_ratio,
                    "duration_seconds": entry.optimization_duration_seconds,
                }
            )

    return {
        "success": True,
        "jobs": active_jobs if active else history_jobs,
    }


@router.get("/admin/propuestas")
def admin_propuestas(
    limit: int = Query(50, ge=1, le=200),
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
):
    """Lista de propuestas de usuarios"""
    items = ProposalsUseCase(proposal_repository(session)).list_recent(limit)
    return {"success": True, "items": items}


@router.put("/admin/propuestas/{propuesta_id}")
def admin_update_propuesta(
    propuesta_id: str,
    payload: PropuestaUpdate,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    """Actualizar estado o notas de una propuesta"""
    try:
        return ProposalsUseCase(proposal_repository(session)).update(
            propuesta_id, payload.estado, payload.notas_admin
        )
    except NotFoundException:
        raise HTTPException(status_code=404, detail="Propuesta no encontrada") from None


@router.delete(
    "/admin/propuestas/{propuesta_id}", status_code=http_status.HTTP_204_NO_CONTENT
)
def admin_delete_propuesta(
    propuesta_id: str,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    """Eliminar una propuesta"""
    try:
        ProposalsUseCase(proposal_repository(session)).delete(propuesta_id)
    except NotFoundException:
        raise HTTPException(status_code=404, detail="Propuesta no encontrada") from None


# El endpoint corre en el threadpool: impide sincronizaciones simultáneas.
_sincronizacion_en_curso = threading.Lock()


async def _ejecutar_y_cerrar(use_case, *clientes):
    """Los clientes HTTP asíncronos pertenecen al loop de esta ejecución."""
    try:
        return await use_case.execute()
    finally:
        for cliente in clientes:
            await cliente.close()


@router.post(
    "/admin/sync",
    response_model=dict[str, Any],
    status_code=http_status.HTTP_201_CREATED,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def admin_sync_endpoint(
    uow: UnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
):
    """Ejecuta la sincronización completa del catálogo."""
    from src.bootstrap.container import catalog_cache
    from src.shared.config import MOVIES_FOLDER, SERIES_FOLDER

    if not _sincronizacion_en_curso.acquire(blocking=False):
        raise HTTPException(
            status_code=409, detail="Ya hay una sincronización en curso"
        )
    try:
        movie_repo = uow.movies
        serie_repo = uow.series
        metadata, posters = sync_clients()

        use_case = SyncCatalogUseCase(
            movie_reader=movie_repo,
            movie_writer=movie_repo,
            serie_reader=serie_repo,
            serie_writer=serie_repo,
            metadata_provider=metadata,
            poster_service=posters,
            filename_parser=MediaFilenameParser(),
            movies_folder=MOVIES_FOLDER,
            series_folder=SERIES_FOLDER,
            catalog_cache=catalog_cache(),
            unit_of_work=uow,
            files=LocalFileSystem(),
        )

        result = asyncio.run(_ejecutar_y_cerrar(use_case, metadata, posters))
    finally:
        _sincronizacion_en_curso.release()
    # Invalidar tras confirmar: antes, otra petición repoblaría datos antiguos.
    uow.commit()
    try:
        catalog_cache().invalidate_all()
    except Exception:
        logger.warning("No se pudo invalidar la caché de catálogo", exc_info=True)
    return result.dict()


@router.post("/admin/subtitles/auto-sync", response_model=dict[str, Any])
def admin_subtitles_auto_sync(
    payload: AdminSubtitleAutoSyncRequest,
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
    uow: UnitOfWork = Depends(get_uow, use_cache=True),
    storage: IMediaStorage = Depends(media_storage),
):
    """Fuerza la descarga y sincronizacion de subtitulos (auto-sync) para una pelicula.

    Delega en AutoSyncSubtitlesUseCase (mismo enfoque que legacy): OpenSubtitles
    para subtitulo RAW + alass-cli/ffsubsync para alineacion + cache VTT.
    Requiere rol admin.
    """
    movie_id = payload.movie_id
    movie = uow.movies.get_by_id(movie_id)
    if movie is None:
        raise HTTPException(
            status_code=404, detail="Contenido no encontrado en catalogo"
        )

    media_type = MediaType.MOVIE.value
    use_case = AutoSyncSubtitlesUseCase(
        uow=uow,
        storage=storage,
        subtitle_service=subtitle_service(),
        sync_service=subtitle_synchronizer(),
        cache_dir=SUBTITLE_CACHE_DIR,
        files=LocalFileSystem(),
    )
    try:
        synced_path = use_case.execute(media_type, movie_id, "es")
    except RuntimeError as exc:
        logger.exception("[Admin] Error sincronizando subtitulos")
        raise HTTPException(
            status_code=500, detail="Error al sincronizar subtitulos"
        ) from exc
    if not synced_path:
        raise HTTPException(
            status_code=404,
            detail="No se pudo descargar o sincronizar subtitulos para este contenido",
        )
    return {
        "success": True,
        "movie_id": movie_id,
        "media_type": media_type,
        "language": "es",
    }


@router.get("/admin/downloads/health")
def admin_downloads_health(
    session: Session = Depends(get_session),
    _admin=Depends(require_admin),
):
    """Health check para el stack de adquisición (Prowlarr, Jackett, Transmission)."""
    probes = acquisition_probes(
        "No responde /api/v1/status", "No responde /api/v2/health"
    )
    services = CheckServicesUseCase(probes).execute()
    return {
        "success": all(s.ok for s in services.values()),
        "services": {n: asdict(s) for n, s in services.items()},
    }
