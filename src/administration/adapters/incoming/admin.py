"""Rutas de API v1 - Administración del panel de control."""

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
from src.administration.domain.ports import (
    CatalogSync,
    OptimizationActivity,
    SubtitleAutoSync,
    SyncedSubtitles,
)
from src.administration.domain.ports.unit_of_work import AdminUnitOfWork
from src.bootstrap.administration import (
    catalog_sync,
    optimization_activity,
    subtitle_auto_sync,
    synced_subtitles,
)
from src.bootstrap.container import statistics_source
from src.bootstrap.deps import get_session, get_uow
from src.bootstrap.health import (
    acquisition_probes,
    library_disk_space,
    service_probes,
)
from src.shared.adapters.incoming.auth_deps import require_admin, require_csrf
from src.shared.kernel.media_type import MediaType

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


def _job_out(job: Any) -> dict[str, Any]:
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
    activity: OptimizationActivity = Depends(optimization_activity),
    _admin=Depends(require_admin),
):
    """Jobs activos + historial de optimizaciones"""
    active_jobs: list[dict[str, Any]] = []
    history_jobs: list[dict[str, Any]] = []

    if active:
        active_jobs = [_job_out(job) for job in activity.active_jobs(limit)]

    if history:
        # Historial persistente: tabla optimization_history (fuente de verdad post-cierre)
        for entry in activity.history(limit):
            history_jobs.append(
                {
                    "id": entry["id"],
                    "name": entry["movie_name"]
                    or entry["torrent_name"]
                    or entry["output_filename"]
                    or "Optimización",
                    "category": entry["category"] or "movie",
                    "status": entry["status"],
                    "progress": 0.0,
                    "created_at": entry["created_at"],
                    "original_size_bytes": entry["original_size_bytes"],
                    "optimized_size_bytes": entry["file_size_bytes"],
                    "compression_ratio": entry["compression_ratio"],
                    "duration_seconds": entry["optimization_duration_seconds"],
                }
            )

    return {
        "success": True,
        "jobs": active_jobs if active else history_jobs,
    }


# El endpoint corre en el threadpool: impide sincronizaciones simultáneas.
_sincronizacion_en_curso = threading.Lock()


@router.post(
    "/admin/sync",
    response_model=dict[str, Any],
    status_code=http_status.HTTP_201_CREATED,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def admin_sync_endpoint(
    uow: AdminUnitOfWork = Depends(get_uow),
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
    sync: CatalogSync = Depends(catalog_sync),
):
    """Ejecuta la sincronización completa del catálogo."""
    from src.bootstrap.container import catalog_cache

    if not _sincronizacion_en_curso.acquire(blocking=False):
        raise HTTPException(
            status_code=409, detail="Ya hay una sincronización en curso"
        )
    try:
        result = sync.execute()
    finally:
        _sincronizacion_en_curso.release()
    # Invalidar tras confirmar: antes, otra petición repoblaría datos antiguos.
    uow.commit()
    try:
        catalog_cache().invalidate_all()
    except Exception:
        logger.warning("No se pudo invalidar la caché de catálogo", exc_info=True)
    return result


@router.get("/admin/subtitles/synced", response_model=dict[str, list[str]])
def admin_synced_subtitles(
    _admin=Depends(require_admin),
    synced: SyncedSubtitles = Depends(synced_subtitles),
):
    """Películas que ya tienen subtítulos sincronizados en español."""
    return {"movie_ids": synced.execute()}


@router.post("/admin/subtitles/auto-sync", response_model=dict[str, Any])
def admin_subtitles_auto_sync(
    payload: AdminSubtitleAutoSyncRequest,
    _admin=Depends(require_admin),
    _csrf=Depends(require_csrf),
    uow: AdminUnitOfWork = Depends(get_uow),
    auto_sync: SubtitleAutoSync = Depends(subtitle_auto_sync),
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
    try:
        synced_path = auto_sync.execute(media_type, movie_id, "es", force=True)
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
