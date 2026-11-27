"""Rutas de API v1 - Optimizador de video (trabajos FFmpeg)"""

import logging
import os
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi import status as http_status
from pydantic import AfterValidator, BaseModel, Field

from src.bootstrap.deps import (
    downloaded_files_remover,
    encoder_service,
    get_uow,
    optimization_queue,
    optimized_library,
    torrent_client,
    torrent_optimizer_service,
)
from src.optimizer.adapters.incoming.schemas import (
    OptimizationJobCreate,
    OptimizationJobOut,
)
from src.optimizer.application.use_cases.close_optimization_job import (
    CloseOptimizationJobUseCase,
)
from src.optimizer.application.use_cases.create_optimization_job import (
    CreateOptimizationJobUseCase,
)
from src.optimizer.application.use_cases.estimate_optimization import (
    EstimateOptimizationUseCase,
)
from src.optimizer.application.use_cases.get_gpu_status import (
    GetGpuStatusUseCase,
)
from src.optimizer.application.use_cases.get_optimization_job_status import (
    GetOptimizationJobStatusUseCase,
)
from src.optimizer.application.use_cases.get_optimizer_status import (
    GetOptimizerStatusUseCase,
)
from src.optimizer.application.use_cases.list_active_optimization_jobs import (
    ListActiveOptimizationJobsUseCase,
)
from src.optimizer.application.use_cases.list_optimization_profiles import (
    ListOptimizationProfilesUseCase,
)
from src.optimizer.application.use_cases.optimize_file import (
    OptimizeFileUseCase,
)
from src.optimizer.application.use_cases.process_optimization_job import (
    ProcessOptimizationJobUseCase,
)
from src.optimizer.application.use_cases.resume_optimization_job import (
    ResumeOptimizationJobUseCase,
)
from src.optimizer.application.use_cases.start_optimization_torrent import (
    StartOptimizationTorrentUseCase,
)
from src.optimizer.application.use_cases.update_optimization_job_status import (
    UpdateOptimizationJobStatusUseCase,
)
from src.optimizer.domain.models import OptimizationJob
from src.shared import config
from src.shared.adapters.incoming.auth_deps import require_admin, require_csrf
from src.shared.adapters.local_file_system import LocalFileSystem
from src.shared.adapters.pagination import OptionalLimit, OptionalOffset
from src.shared.adapters.path_containment import is_single_segment, is_within
from src.shared.kernel.unit_of_work import UnitOfWork

# Volumen de descargas tal y como lo monta ffmpeg-api.
SHARED_INPUT = "/shared/input"


def _validate_input_path(path: str) -> str:
    """Valida la ruta y devuelve la que ve el backend."""
    if is_within(path, [SHARED_INPUT]):
        relative = os.path.relpath(os.path.normpath(path), SHARED_INPUT)
        path = os.path.join(config.DOWNLOADS_FOLDER, relative)
    bases = [config.DOWNLOADS_FOLDER, config.MOVIES_FOLDER, config.SERIES_FOLDER]
    if not is_within(path, bases):
        raise ValueError("ruta fuera de las carpetas permitidas")
    return path


def _validate_category(category: str) -> str:
    if not is_single_segment(category) or not os.path.isdir(
        os.path.join(config.MOVIES_FOLDER, category)
    ):
        raise ValueError("categoria desconocida")
    return category


def _validate_filename(filename: str) -> str:
    if not is_single_segment(filename):
        raise ValueError("filename no puede contener rutas")
    return filename


InputPath = Annotated[str, AfterValidator(_validate_input_path)]
Category = Annotated[str, AfterValidator(_validate_category)]
Filename = Annotated[str, AfterValidator(_validate_filename)]


class EstimateRequest(BaseModel):
    """Cuerpo de la peticion para POST /optimizer/estimate."""

    file_path: InputPath | None = Field(
        None, description="Ruta del archivo de video a estimar"
    )
    movie_id: str | None = Field(
        None, description="Identificador de la película (alternativa a file_path)"
    )
    profile: str = Field("balanced", description="Perfil de optimización a aplicar")


class StartTorrentRequest(BaseModel):
    """Cuerpo de la peticion para POST /optimizer/optimize-torrent."""

    torrent_id: str | None = Field(
        None, description="Identificador del torrent en Transmission"
    )
    movie_id: str | None = Field(
        None, description="Identificador de la película (alternativa a torrent_id)"
    )
    profile: str = Field("balanced", description="Perfil de optimización a aplicar")
    input_path: InputPath | None = Field(
        None, description="Ruta del archivo de entrada a optimizar"
    )
    output_path: str | None = Field(
        None,
        description="Nombre del archivo de salida (sin ruta); se compone en backend bajo MOVIES_FOLDER/<categoría>/",
    )
    category: Category | None = Field(
        None,
        description="Categoría de destino (películas) bajo MOVIES_FOLDER/<categoría>/",
    )
    filename: Filename | None = Field(
        None,
        description="Nombre del archivo de video (fallback para buscar en /downloads/)",
    )


class OptimizeFileRequest(BaseModel):
    """Cuerpo de la peticion para POST /optimizer/optimize-torrent/file."""

    file_path: InputPath = Field(
        ..., description="Ruta del archivo de video a optimizar"
    )
    profile: str = Field("balanced", description="Perfil de optimización a aplicar")


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/optimizer",
    tags=["optimizer"],
    dependencies=[Depends(require_admin), Depends(require_csrf)],
)


def _job_out(j: OptimizationJob) -> OptimizationJobOut:
    return OptimizationJobOut(
        id=j.id,
        movie_id=str(j.movie_id),
        filename=j.filename,
        status=j.status,
        profile=j.profile,
        progress=j.progress,
        input_path=j.input_path,
        output_path=j.output_path,
        result_file_path=j.result_file_path,
        error_message=j.error_message,
        eta=j.eta,
        created_at=j.created_at,
        started_at=j.started_at,
        completed_at=j.completed_at,
        category=j.category,
        torrent_id=j.torrent_id,
    )


@router.get("/jobs", response_model=list[OptimizationJobOut])
def list_jobs(
    limit: OptionalLimit = None,
    offset: OptionalOffset = None,
    uow: UnitOfWork = Depends(get_uow),
):
    jobs = uow.optimization_jobs.list_jobs(limit=limit, offset=offset)
    return [_job_out(j) for j in jobs]


@router.get("/jobs/{job_id}", response_model=OptimizationJobOut)
def get_job(job_id: str, uow: UnitOfWork = Depends(get_uow)):
    j = uow.optimization_jobs.get_by_id(job_id)
    if j is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND, detail="Job not found"
        )
    return _job_out(j)


@router.post(
    "/jobs",
    response_model=OptimizationJobOut,
    status_code=http_status.HTTP_201_CREATED,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def create_job(
    payload: OptimizationJobCreate,
    uow: UnitOfWork = Depends(get_uow),
):
    job = CreateOptimizationJobUseCase(uow.optimization_jobs).execute(
        payload.movie_id, payload.status, payload.profile
    )
    return _job_out(job)


@router.put(
    "/jobs/{job_id}/status",
    response_model=OptimizationJobOut,
    openapi_extra={"security": [{"BearerAuth": []}]},
)
def update_job_status(
    job_id: str,
    status: str = Query(...),
    uow: UnitOfWork = Depends(get_uow),
):
    j = UpdateOptimizationJobStatusUseCase(
        uow.optimization_jobs, uow.optimization_jobs
    ).execute(job_id, status)
    return _job_out(j)


@router.get("/profiles", response_model=list[dict])
def list_profiles():
    """Devuelve los perfiles de optimización disponibles."""
    return ListOptimizationProfilesUseCase().execute()


@router.post("/estimate", response_model=dict)
def estimate_optimization(request: EstimateRequest, uow: UnitOfWork = Depends(get_uow)):
    """Estima el tamaño resultante (bytes) de optimizar un archivo."""
    if not request.file_path and not request.movie_id:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="Se requiere file_path o movie_id",
        )
    file_path = request.file_path
    if not file_path:
        movie = uow.movies.get_by_id(request.movie_id)
        if movie is None or not movie.path:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Película sin archivo",
            )
        file_path = movie.path
    estimated = EstimateOptimizationUseCase(
        encoder_service(), optimized_library()
    ).execute(file_path=file_path, profile=request.profile)
    return {
        "estimated_size": estimated,
        "profile": request.profile,
        "file_path": file_path,
    }


@router.get("/status", response_model=dict)
def optimizer_status():
    """Devuelve el estado del optimizador (activo/inactivo y jobs en cola)."""
    return GetOptimizerStatusUseCase(optimization_queue(), encoder_service()).execute()


@router.post("/cancel/{job_id}", response_model=dict)
def cancel_optimization(job_id: str):
    """Cancela un trabajo de optimización específico por su id (incluye ffmpeg-api)."""
    optimizer = torrent_optimizer_service()
    canceled = optimizer.cancel_optimization(job_id)
    if not canceled:
        # Verificar si existe pero no se puede cancelar
        queue = optimization_queue()
        job = queue.get_status(job_id)
        if job is None:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Trabajo de optimización no encontrado",
            )
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail=f"No se puede cancelar un trabajo en estado '{job.status}'",
        )
    return {"canceled_job_id": job_id}


@router.post("/retry/{job_id}", response_model=dict)
def retry_optimization_job(job_id: str):
    """Reintenta iniciar el procesamiento de un trabajo en estado 'queued'.

    Útil cuando el trabajo no pudo resolverse vía Transmission en el primer intento
    (ej. download_dir null) y ahora se quiere volver a intentar.
    """
    queue = optimization_queue()
    job = queue.get_status(job_id)
    if job is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail=f"Trabajo de optimización no encontrado: {job_id}",
        )
    if job.status not in ("queued", "failed"):
        return {
            "status": job.status,
            "message": "El trabajo no está en estado reintenable",
        }

    try:
        optimizer = torrent_optimizer_service()
        ProcessOptimizationJobUseCase(queue, optimizer).execute(job_id)
        job = queue.get_status(job_id)
        return {
            "id": str(job.id),
            "status": job.status,
            "message": "Reintento de optimización iniciado.",
        }
    except Exception as exc:
        logger.exception("[API] Error al reintentar el job %s", job_id)
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST,
            detail="No se pudo reintentar la optimización",
        ) from exc


@router.post("/resume/{job_id}", response_model=dict)
def resume_optimization_job(job_id: str):
    """Reanuda un trabajo cancelado o fallido conservando sus datos originales."""
    try:
        return ResumeOptimizationJobUseCase(
            optimization_queue(), torrent_optimizer_service()
        ).execute(job_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@router.post("/optimize-torrent", response_model=OptimizationJobOut)
def start_optimization_torrent(request: StartTorrentRequest):
    """Encola y procesa un trabajo de optimización para un torrent (o película)."""
    queue = optimization_queue()
    logger.info(
        "[API] POST /optimize-torrent: petición recibida torrent_id=%s, movie_id=%s, profile=%s, input_path=%s, output_path=%s",
        request.torrent_id,
        request.movie_id,
        request.profile,
        request.input_path,
        request.output_path,
    )
    try:
        job = StartOptimizationTorrentUseCase(queue).execute(
            torrent_id=request.torrent_id,
            movie_id=request.movie_id,
            profile=request.profile,
            input_path=request.input_path,
            output_path=request.output_path,
            category=request.category,
            filename=request.filename,
        )

        logger.info(
            "[API] POST /optimize-torrent: job creado id=%s, estado=%s, input_path=%s, output_path=%s",
            str(job.id),
            job.status,
            job.input_path,
            job.output_path,
        )

        # Iniciar procesamiento asíncrono (legacy: hilos de monitoreo + ffmpeg-api).
        # TorrentOptimizerService.start_optimization() se encarga de resolver
        # input_path/output_path vía Transmission si no vienen definidos en el request.
        # Si no se pueden resolver, el trabajo queda en 'queued' y no falla la petición.
        try:
            optimizer = torrent_optimizer_service()
            ProcessOptimizationJobUseCase(queue, optimizer).execute(str(job.id))
            # Recuperar el job ya actualizado para devolver su estado
            job = queue.get_status(str(job.id))
            logger.info(
                "[API] POST /optimize-torrent: procesamiento async iniciado para job %s, estado=%s, api_process_id=%s",
                str(job.id),
                job.status,
                job.api_process_id,
            )
        except Exception:
            logger.exception(
                "[API] POST /optimize-torrent: No se pudo iniciar procesamiento async para job %s",
                str(job.id),
            )

    except ValueError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return _job_out(job)


@router.post("/process/{job_id}", response_model=dict)
def process_optimization_job(job_id: str):
    """Ejecuta la optimización de un trabajo contra el servicio FFmpeg."""
    queue = optimization_queue()
    optimizer = torrent_optimizer_service()
    try:
        result = ProcessOptimizationJobUseCase(queue, optimizer).execute(job_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc
    return result


@router.get("/optimize-torrent/status/{job_id}", response_model=dict)
def optimization_job_status(job_id: str):
    """Devuelve el estado y progreso de un trabajo de optimización."""
    result = GetOptimizationJobStatusUseCase(optimization_queue()).execute(job_id)
    if result is None:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND, detail="Job not found"
        )
    return result


@router.get("/optimize-torrent/active", response_model=list[dict])
def optimization_active_jobs():
    """Devuelve los trabajos de optimización activos (queued/started)."""
    return ListActiveOptimizationJobsUseCase(optimization_queue()).execute()


@router.post("/jobs/{job_id}/close", response_model=dict)
def close_optimization_job(
    job_id: str,
    uow: UnitOfWork = Depends(get_uow),
):
    """Cierra una optimización completada: registra historial y purga rastros.

    La película optimizada en la biblioteca no se toca. Se elimina el torrent,
    los originales en /downloads y la fila del job en optimization_jobs tras
    archivar sus datos en optimization_history.

    La transacción PostgreSQL (job_repo + history_repo) es atómica vía UoW.
    Los efectos externos (Transmission, filesystem) se ejecutan tras commit BD.
    """
    use_case = CloseOptimizationJobUseCase(
        uow=uow,
        torrent_client=torrent_client(),
        files_remover=downloaded_files_remover(),
        files=LocalFileSystem(),
    )
    try:
        return use_case.execute(job_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=http_status.HTTP_400_BAD_REQUEST, detail=str(exc)
        ) from exc


@router.get("/optimize-torrent/gpu-status", response_model=dict)
def optimization_gpu_status():
    """Devuelve si el servicio FFmpeg reporta una GPU disponible."""
    return GetGpuStatusUseCase(encoder_service()).execute()


@router.post("/optimize-torrent/file", response_model=dict)
def optimize_file(request: OptimizeFileRequest):
    """Optimiza un archivo arbitrario de video (sin pasar por Transmission)."""
    return OptimizeFileUseCase(
        optimization_queue(), torrent_optimizer_service(), is_file=os.path.isfile
    ).execute(request.file_path, request.profile)
