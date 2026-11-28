"""Rutas de historial de optimizaciones."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from src.bootstrap.deps import get_uow
from src.optimizer.application.use_cases.add_optimization_history_entry import (
    AddOptimizationHistoryEntryUseCase,
)
from src.optimizer.application.use_cases.delete_optimization_history import (
    DeleteOptimizationHistoryUseCase,
)
from src.optimizer.application.use_cases.get_latest_optimizations import (
    GetLatestOptimizationsUseCase,
)
from src.optimizer.application.use_cases.list_optimization_history import (
    ListOptimizationHistoryUseCase,
)
from src.optimizer.domain.ports.unit_of_work import OptimizationUnitOfWork
from src.shared.adapters.incoming.auth_deps import require_admin, require_csrf
from src.shared.adapters.pagination import OptionalLimit, OptionalOffset


class HistoryEntryRequest(BaseModel):
    """Cuerpo de la petición para POST /optimization-history/add."""

    movie_id: str = Field(..., description="Identificador o nombre de la película")
    status: str = Field("completed", description="Estado de la optimización")
    profile: str = Field("balanced", description="Perfil de optimización")
    result_file_path: str | None = Field(
        None, description="Ruta del archivo resultante"
    )
    error_message: str | None = Field(None, description="Mensaje de error, si aplica")
    progress: float = Field(0.0, description="Progreso 0-100")


router = APIRouter(
    prefix="/optimization-history",
    tags=["optimization-history"],
    dependencies=[Depends(require_admin), Depends(require_csrf)],
)


@router.get("/", response_model=list[dict])
def list_history(
    limit: OptionalLimit = None,
    offset: OptionalOffset = None,
    uow: OptimizationUnitOfWork = Depends(get_uow),
):
    """Devuelve el historial paginado de optimizaciones."""
    return ListOptimizationHistoryUseCase(uow.optimization_history).execute(
        limit=limit, offset=offset
    )


@router.get("/latest", response_model=list[dict])
def latest_history(uow: OptimizationUnitOfWork = Depends(get_uow)):
    """Devuelve las últimas entradas del historial."""
    return GetLatestOptimizationsUseCase(uow.optimization_history).execute()


@router.post("/add", response_model=dict)
def add_history_entry(
    request: HistoryEntryRequest, uow: OptimizationUnitOfWork = Depends(get_uow)
):
    """Añade una entrada al historial (migración de datos legacy o tests)."""
    return AddOptimizationHistoryEntryUseCase(uow.optimization_history).execute(
        movie_id=request.movie_id,
        status=request.status,
        profile=request.profile,
        result_file_path=request.result_file_path,
        error_message=request.error_message,
        progress=request.progress,
    )


@router.delete("/{entry_id}", response_model=dict)
def delete_history(entry_id: str, uow: OptimizationUnitOfWork = Depends(get_uow)):
    """Elimina una entrada del historial por su id."""
    deleted = DeleteOptimizationHistoryUseCase(uow.optimization_history).execute(
        entry_id
    )
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="History entry not found",
        )
    return {"deleted": True}
