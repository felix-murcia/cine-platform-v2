"""Modelos del dominio de optimización"""

from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID

from src.shared.kernel.clock import utcnow

# Estados que un cliente puede asignar a un trabajo.
JOB_STATUSES = frozenset(
    {
        "queued",
        "started",
        "running",
        "completed",
        "done",
        "failed",
        "error",
        "cancelled",
    }
)

# Solo estos admiten arranque; cancelado o completado exigen reanudar.
STARTABLE_JOB_STATUSES = frozenset({"queued", "failed"})

# Estados de un trabajo que todavía no ha terminado.
ACTIVE_JOB_STATUSES = frozenset({"queued", "started", "running"})


@dataclass
class OptimizationJob:
    """Trabajo de optimización"""

    id: UUID = UUID(int=0)
    movie_id: UUID = UUID(int=0)
    status: str = "queued"
    profile: str = ""
    input_path: str | None = None
    output_path: str | None = None
    torrent_id: str | None = None
    api_process_id: str | None = None
    filename: str | None = None
    category: str | None = None
    created_at: datetime = field(default_factory=utcnow)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    result_file_path: str | None = None
    error_message: str | None = None
    progress: float = 0.0
    eta: int | None = None

    # ---- Métodos de actualización (M-002: sin setattr fuera del dominio) ----

    def update_status(self, value: str) -> None:
        self.status = value or "queued"

    def update_progress(self, value: float) -> None:
        """Actualiza el progreso (0-100), clampeado al rango valido."""
        try:
            v = float(value)
        except (TypeError, ValueError):
            v = 0.0
        self.progress = min(100.0, max(0.0, v))

    def start(self) -> None:
        self.started_at = utcnow()
        self.status = "started"

    def complete(self, result_file_path: str | None) -> None:
        self.completed_at = utcnow()
        self.result_file_path = result_file_path
        self.status = "completed"

    def set_error(self, error_message: str) -> None:
        self.completed_at = utcnow()
        self.error_message = error_message
        self.status = "failed"

    def reset_for_resume(self) -> None:
        """Limpia el estado de una ejecución previa antes de reanudar el trabajo.

        Descarta el api_process_id del intento anterior (puede apuntar a un
        proceso muerto), reinicia progreso/ETA, borra el error y deja el
        trabajo listo para volver a encolarse.
        """
        self.api_process_id = None
        self.progress = 0.0
        self.eta = None
        self.error_message = None
        self.result_file_path = None
        self.completed_at = None
        self.status = "queued"


@dataclass
class OptimizationHistoryEntry:
    """Entrada persistente del historial de optimizaciones."""

    id: str
    job_id: str
    status: str
    created_at: datetime
    torrent_id: str | None = None
    torrent_name: str | None = None
    movie_name: str | None = None
    category: str | None = None
    input_file: str | None = None
    output_file: str | None = None
    output_filename: str | None = None
    profile: str | None = None
    optimization_start: datetime | None = None
    optimization_end: datetime | None = None
    optimization_duration_seconds: int | None = None
    error_message: str | None = None
    file_size_bytes: int | None = None
    original_size_bytes: int | None = None
    compression_ratio: float | None = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "job_id": self.job_id,
            "torrent_id": self.torrent_id,
            "torrent_name": self.torrent_name,
            "movie_name": self.movie_name,
            "category": self.category,
            "input_file": self.input_file,
            "output_file": self.output_file,
            "output_filename": self.output_filename,
            "profile": self.profile,
            "optimization_start": self.optimization_start.isoformat()
            if self.optimization_start
            else None,
            "optimization_end": self.optimization_end.isoformat()
            if self.optimization_end
            else None,
            "optimization_duration_seconds": self.optimization_duration_seconds,
            "status": self.status,
            "error_message": self.error_message,
            "file_size_bytes": self.file_size_bytes,
            "original_size_bytes": self.original_size_bytes,
            "compression_ratio": self.compression_ratio,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            # Campos compatibles con la UI de historial reciente (jobs)
            "movie_id": self.movie_name or self.job_id,
            "progress": 100.0 if self.status == "completed" else 0.0,
            "result_file_path": self.output_file,
            "started_at": self.optimization_start.isoformat()
            if self.optimization_start
            else None,
            "completed_at": self.optimization_end.isoformat()
            if self.optimization_end
            else None,
        }
